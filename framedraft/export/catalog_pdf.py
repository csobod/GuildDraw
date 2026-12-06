"""PDF-for-Catalog export.

Lays the frame front and both temples out on one printable sheet with the
design's file name, for a catalog page that shows a frame and its name. The
front sits at the top, the two temples stacked beneath it, everything centered
horizontally and drawn at a uniform line weight. True size (1 mm = 1 mm on
paper) when it fits; scaled down uniformly only if the content is taller than
the page.

The frame is drawn in one of three styles (2.3.2; ``frame_style``): *filled*,
the design's own Frame Fill where it shows and the catalog's fill color where
it does not, so every page is filled; *hatched*, fine diagonal lines clipped
to the frame's shape under its outline; or *outline*, the line work alone,
which is the cutting-room sheet and was the only default before. The app
resolves the style into the ``fills`` it passes (``MainWindow.
_gather_catalog_fills``); the painter draws what it is given.

The painting is device-agnostic (``paint_catalog`` takes any QPainter), so the
same layout drives the PDF writer and the on-screen preview.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QLineF, QRectF, QMarginsF, QSizeF
from PySide6.QtGui import (QPainter, QPainterPath, QPen, QColor, QFont, QFontInfo,
                           QPageSize, QPageLayout)

from ..canvas.items import build_path
from ..document import Layer

# Paper sizes, portrait (width, height) mm; always rendered LANDSCAPE.
PAPER_MM = {
    "a5":          (148.0, 210.0),
    "half_letter": (139.7, 215.9),
}
_MARGIN_MM = 12.0
_GAP_MM    = 8.0            # vertical gap between stacked components
_CAP_GAP_MM = 6.0          # gap above the caption
_SCALE_NOTE_MM = 4.0       # the scale note's box: an 8 pt line, with room
_INK        = "#1a1a1a"
_PAPER      = "#ffffff"
# The frame's own edges: they bound the fill, half on it and half off, and
# read in ink on any fill. Every other layer's line work (a hinge pocket, a
# sculpt line, an inlay seat, a drill hole, an engraving) can lie wholly
# inside the frame (contrast_stroke).
_EDGE_LAYERS = {Layer.OUTLINE, Layer.LENS}

# How the frame's shape is drawn (``catalog_pdf.frame_style``).
FRAME_STYLES = ("filled", "hatched", "outline")
DEFAULT_FRAME_STYLE = "filled"
# The fill a design with its own Frame Fill off prints in (``fill_color``).
DEFAULT_FILL_COLOR = _INK
# The hatch: lines rising to the right at 45 degrees, this far apart and this
# heavy on paper, whatever the page's scale.
HATCH_SPACING_MM = 0.9
HATCH_WEIGHT_MM  = 0.16
# The caption's face when the setting names none, or names one this computer
# lacks: the faces the program ships, so the page reads the same everywhere.
CAPTION_FALLBACK = ("Noto Sans", "DejaVu Sans")
CAPTION_PT = 12.0


def frame_style(settings: dict) -> str:
    """The style the settings ask for; anything else is the default."""
    style = (settings or {}).get("frame_style")
    return style if style in FRAME_STYLES else DEFAULT_FRAME_STYLE


def caption_font(settings: dict, point_size: float, px_per_mm: float) -> QFont:
    """The caption's font: the family the settings name, then the shipped
    faces, so a glyph the family lacks (the boxing square of 52□18) is drawn
    from a face that is always there.

    A family this computer lacks is stood in for as it always was, by a
    typewriter face (the default was Courier New until 2.3.2, and a maker who
    kept it on a computer without it has had a monospace caption all along);
    the shipped faces follow that stand-in for its missing glyphs.

    Sized in the device's own pixels from *px_per_mm*, not in points: a
    point size goes by the device's stated resolution, which an image used
    for a preview does not state, and the caption there came out half size."""
    family = str((settings or {}).get("caption_font") or CAPTION_FALLBACK[0])
    asked = QFont(family)
    asked.setStyleHint(QFont.StyleHint.TypeWriter)
    shown = QFontInfo(asked).family() or family       # itself, or its stand-in
    font = QFont()
    font.setFamilies([shown] + [f for f in CAPTION_FALLBACK if f != shown])
    font.setPixelSize(max(1, round(point_size * 25.4 / 72.0 * px_per_mm)))
    return font

# The order components stack down the page.
_ORDER = ("front", "temple_r", "temple_l")


def _content_bbox(curves):
    """(min_x, min_y, max_x, max_y) over the DRAWN extent of *curves*, or None.

    Exact path bounds, not the Bézier control polygon: a hand-tuned lens with
    long handles measured up to a third taller than it draws, which centered
    the front several mm off and could shrink a page that would have fit."""
    rect = QRectF()
    for c in curves:
        if c.nodes:
            rect = rect.united(build_path(c).boundingRect())
    if rect.isNull():
        return None
    return (rect.left(), rect.top(), rect.right(), rect.bottom())


def _draw_hatch(painter, shape, hatch_pen: QPen, spacing: float):
    """Diagonal lines across *shape*, clipped to it. *spacing* is in the
    painter's units (scene mm), already divided by the page's scale."""
    box = shape.boundingRect()
    if box.isEmpty() or spacing <= 0:
        return
    painter.save()
    painter.setClipPath(shape, Qt.ClipOperation.IntersectClip)
    painter.setPen(hatch_pen)
    # A line x + y = c for each c across the box: rising to the right on a
    # page whose y runs down. Anchored to multiples of the spacing, not to
    # the box, so the front's and the temples' lines share one lattice.
    lo = box.left() + box.top()
    hi = box.right() + box.bottom()
    step = spacing * 2 ** 0.5
    c = (lo // step) * step
    lines = []
    while c <= hi:
        lines.append(QLineF(c - box.bottom(), box.bottom(), c - box.top(), box.top()))
        c += step
    painter.drawLines(lines)
    painter.restore()


def _draw_fill(painter, fill, clip: QRectF, hatch_pen: QPen | None = None,
               hatch_spacing: float = HATCH_SPACING_MM):
    """Lay one component's display-only fills down under its line work.

    *fill* is the {"frame": …, "hatch": …, "inlay": [...], "lens": [...]}
    record the app collects from the workspace's scene (see
    FrameScene.fill_paint_spec; the inlays paint over the frame, as on the
    canvas) — already in the same scene-mm space as the curves, so it rides
    the component transform the strokes ride. Nothing here changes the
    geometry; it is the color the maker set on canvas, printed. "hatch" is
    the frame's shape to hatch in place of a fill (the hatched style).

    The fill comes from the OUTLINE, INLAY and LENS layers whether or not
    those are among the layers this sheet prints, so it is clipped to *clip*
    (the component's own bbox, which is what the layout reserved space for).
    With the usual layer choices that clips nothing; with an odd one it keeps
    a tint from washing across the page instead of sitting on its frame."""
    if not fill:
        return
    painter.save()
    painter.setClipRect(clip)
    painter.setPen(Qt.PenStyle.NoPen)
    frame = fill.get("frame")
    if frame is not None:
        painter.setOpacity(float(frame.get("opacity", 1.0)))
        painter.setBrush(frame["brush"])
        painter.drawPath(frame["path"])
        painter.setOpacity(1.0)
    hatch = fill.get("hatch")
    if hatch is not None and hatch_pen is not None:
        _draw_hatch(painter, hatch, hatch_pen, hatch_spacing)
        painter.setPen(Qt.PenStyle.NoPen)
    for path, brush, opacity in (fill.get("inlay") or ()):
        painter.setOpacity(float(opacity))
        painter.setBrush(brush)
        painter.drawPath(path)
        painter.setOpacity(1.0)
    for path, brush in (fill.get("lens") or ()):
        painter.setBrush(brush)
        painter.drawPath(path)
    painter.restore()


def _luminance(c: QColor) -> float:
    """Relative luminance (sRGB, as WCAG measures it), 0 black to 1 white."""
    def lin(v: float) -> float:
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return (0.2126 * lin(c.redF()) + 0.7152 * lin(c.greenF())
            + 0.0722 * lin(c.blueF()))


def contrast_stroke(tone: QColor) -> QColor:
    """The stroke that reads on a fill of *tone*: the paper's color or the
    ink, whichever contrasts with it more (by the ratio of their
    luminances), so line work is paper-white over a dark fill and ink over a
    light one."""
    paper, ink = QColor(_PAPER), QColor(_INK)
    lt = _luminance(tone)

    def ratio(other: QColor) -> float:
        lo, hi = sorted((lt, _luminance(other)))
        return (hi + 0.05) / (lo + 0.05)
    return paper if ratio(paper) > ratio(ink) else ink


def fill_tone(brush, opacity: float, under: QColor) -> QColor:
    """The one color a fill reads as, laid at *opacity* over *under*: a flat
    color as it is, with its own alpha; a material swatch by the mean of its
    picture; a gradient by the mean of its stops."""
    from PySide6.QtGui import QImage
    style = brush.style()
    if style == Qt.BrushStyle.TexturePattern:
        img = brush.textureImage()
        if img.isNull():
            img = brush.texture().toImage()
        if img.isNull():
            color = brush.color()
        else:
            small = img.convertToFormat(QImage.Format.Format_ARGB32).scaled(
                16, 16, Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
            px = [small.pixelColor(x, y) for x in range(small.width())
                  for y in range(small.height())]
            color = QColor.fromRgbF(sum(c.redF() for c in px) / len(px),
                                    sum(c.greenF() for c in px) / len(px),
                                    sum(c.blueF() for c in px) / len(px),
                                    sum(c.alphaF() for c in px) / len(px))
    elif brush.gradient() is not None and brush.gradient().stops():
        stops = [c for _t, c in brush.gradient().stops()]
        color = QColor.fromRgbF(sum(c.redF() for c in stops) / len(stops),
                                sum(c.greenF() for c in stops) / len(stops),
                                sum(c.blueF() for c in stops) / len(stops),
                                sum(c.alphaF() for c in stops) / len(stops))
    else:
        color = brush.color()
    a = max(0.0, min(1.0, color.alphaF() * float(opacity)))
    return QColor.fromRgbF(a * color.redF() + (1 - a) * under.redF(),
                           a * color.greenF() + (1 - a) * under.greenF(),
                           a * color.blueF() + (1 - a) * under.blueF())


def _contrast_regions(fill) -> list:
    """``[(QPainterPath, stroke QColor)]``: where a filled frame lies under
    the line work, and the stroke that reads there. The frame (less its
    inlays) by the frame fill's tone; each inlay by its own, laid over the
    frame's. Only regions whose stroke is not the ink are listed. A hatched
    or a bare page has none."""
    frame = (fill or {}).get("frame")
    if frame is None:
        return []
    paper = QColor(_PAPER)
    frame_tone = fill_tone(frame["brush"], frame.get("opacity", 1.0), paper)
    region = QPainterPath(frame["path"])
    out = []
    for path, brush, opacity in (fill.get("inlay") or ()):
        region = region.subtracted(path)
        out.append((path, contrast_stroke(fill_tone(brush, opacity, frame_tone))))
    out.insert(0, (region, contrast_stroke(frame_tone)))
    ink = QColor(_INK)
    return [(r, c) for r, c in out if c != ink and not r.isEmpty()]


def _draw_component(painter, curves, place_x, place_y, s, bb, pen, fill=None,
                    hatch_pen=None):
    """Draw *curves* so their bbox top-left lands at (place_x, place_y) mm,
    scaled by *s*. Painter is already in mm; the pen is cosmetic so the line
    weight stays constant regardless of *s*.

    Over a filled frame the line work inside it (every layer but the frame's
    own edges) is drawn again, clipped to the fill, in the stroke that reads
    on it (``contrast_stroke``): under the default Filled page a hinge pocket
    or a drill hole was drawn in the fill's own ink, and vanished. The part
    of a line out on the paper stays ink."""
    painter.save()
    painter.translate(place_x, place_y)
    painter.scale(s, s)
    painter.translate(-bb[0], -bb[1])
    _draw_fill(painter, fill, QRectF(bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]),
               hatch_pen, HATCH_SPACING_MM / s)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for c in curves:
        painter.drawPath(build_path(c))
    inner = [c for c in curves if c.layer not in _EDGE_LAYERS]
    for region, color in (_contrast_regions(fill) if inner else ()):
        painter.save()
        painter.setClipPath(region, Qt.ClipOperation.IntersectClip)
        stroke = QPen(pen)
        stroke.setColor(color)
        painter.setPen(stroke)
        for c in inner:
            painter.drawPath(build_path(c))
        painter.restore()
    painter.restore()


def paint_catalog(painter: QPainter, page_w_mm: float, page_h_mm: float,
                  px_per_mm: float, components: dict, caption: str,
                  settings: dict, fills: dict | None = None) -> None:
    """Paint the catalog layout onto *painter* (device space, top-left origin).

    components: {"front"|"temple_r"|"temple_l": [Curve, ...]} in scene mm.
    caption:    file-name string (already stripped of extension); "" = none.
    fills:      optional {component key: {"frame": …, "hatch": …,
                "inlay": [...], "lens": [...]}} of the display-only overlays
                to print beneath the line work, in the same scene mm (see
                _draw_fill). None/{} = line work only.
    """
    lw   = float(settings.get("line_weight_mm", 0.6))
    show_caption = bool(settings.get("caption", True)) and bool(caption)
    show_scale   = bool(settings.get("show_scale", False))
    ink = QColor(_INK)

    pen = QPen(ink)
    pen.setCosmetic(True)                       # constant weight under any scale
    pen.setWidthF(lw * px_per_mm)               # device px == lw mm on paper
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)

    hatch_pen = QPen(ink)
    hatch_pen.setCosmetic(True)
    hatch_pen.setWidthF(HATCH_WEIGHT_MM * px_per_mm)
    hatch_pen.setCapStyle(Qt.PenCapStyle.FlatCap)

    rows = []
    for key in _ORDER:
        curves = components.get(key) or []
        bb = _content_bbox(curves)
        if bb is None:
            continue
        rows.append((key, curves, bb, bb[2] - bb[0], bb[3] - bb[1]))
    if not rows:
        return

    avail_w = page_w_mm - 2 * _MARGIN_MM
    avail_h = page_h_mm - 2 * _MARGIN_MM

    max_w   = max(r[3] for r in rows)
    stack_h = sum(r[4] for r in rows) + _GAP_MM * (len(rows) - 1)
    cap_h   = 6.0 if show_caption else 0.0
    # The caption is pinned to the lower-right corner; the content block gets
    # the space above it and is centered there.
    cap_reserve   = (cap_h + _CAP_GAP_MM) if show_caption else 0.0
    content_avail = avail_h - cap_reserve

    s = 1.0
    if max_w > avail_w:
        s = min(s, avail_w / max_w)
    if stack_h > content_avail:
        s = min(s, content_avail / stack_h)

    painter.save()
    painter.scale(px_per_mm, px_per_mm)         # work in mm
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Center the content block vertically in the area above the caption, then
    # apply the maker's vertical offset (for a binding/spine margin). The
    # caption is unaffected — it stays pinned to the corner below.
    offset = float(settings.get("content_offset_mm", 0.0))
    y = _MARGIN_MM + max(0.0, (content_avail - stack_h * s) / 2.0) + offset
    for _key, curves, bb, w, h in rows:
        place_x = _MARGIN_MM + (avail_w - w * s) / 2.0   # center horizontally
        _draw_component(painter, curves, place_x, y, s, bb, pen,
                        (fills or {}).get(_key), hatch_pen)
        y += h * s + _GAP_MM * s
    painter.restore()

    # ── caption: file name, pinned to the lower-right corner ──
    if show_caption:
        font = caption_font(settings, CAPTION_PT, px_per_mm)
        painter.setFont(font)
        painter.setPen(QPen(ink))
        right_px  = (page_w_mm - _MARGIN_MM) * px_per_mm
        top_px    = (page_h_mm - _MARGIN_MM - cap_h) * px_per_mm
        h_px      = cap_h * px_per_mm
        painter.drawText(QRectF(0, top_px, right_px, h_px),
                         int(Qt.AlignmentFlag.AlignRight
                             | Qt.AlignmentFlag.AlignVCenter), caption)

    # ── optional scale note, lower-left ──
    if show_scale:
        font = caption_font(settings, 8.0, px_per_mm)
        painter.setFont(font)
        painter.setPen(QPen(ink))
        ratio = "1:1" if abs(s - 1.0) < 1e-3 else f"1:{1.0 / s:.2f}"
        left_px   = _MARGIN_MM * px_per_mm
        bottom_px = (page_h_mm - _MARGIN_MM) * px_per_mm
        # The note's box in millimeters. It was 20 device pixels high: enough
        # on a 150 dpi preview, 0.42 mm at a PDF's 1200 dpi, where the
        # lettering was clipped away and the note never printed.
        h_px      = _SCALE_NOTE_MM * px_per_mm
        painter.drawText(QRectF(left_px, bottom_px - h_px,
                                page_w_mm * px_per_mm, h_px),
                         int(Qt.AlignmentFlag.AlignLeft
                             | Qt.AlignmentFlag.AlignBottom),
                         f"Scale {ratio}")


def _make_printer(path: str, paper: str):
    from PySide6.QtPrintSupport import QPrinter
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(path)
    if paper == "half_letter":
        w, h = PAPER_MM["half_letter"]
        size = QPageSize(QSizeF(w, h), QPageSize.Unit.Millimeter, "Half Letter")
    else:
        size = QPageSize(QPageSize.PageSizeId.A5)
    printer.setPageSize(size)
    printer.setPageOrientation(QPageLayout.Orientation.Landscape)
    printer.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
    return printer


def export_catalog_pdf(path: str, components: dict, settings: dict,
                       caption: str, fills: dict | None = None) -> None:
    """Write the catalog layout to *path* as a landscape PDF."""
    from PySide6.QtPrintSupport import QPrinter

    printer = _make_printer(path, settings.get("paper", "a5"))
    page_mm = printer.pageRect(QPrinter.Unit.Millimeter)
    px_per_mm = printer.logicalDpiX() / 25.4
    # begin() fails when the PDF cannot be opened (a read-only folder, a
    # vanished drive); painting on regardless wrote nothing and the export
    # still reported success.
    painter = QPainter()
    if not painter.begin(printer):
        raise OSError(f"could not write {path}")
    try:
        paint_catalog(painter, page_mm.width(), page_mm.height(), px_per_mm,
                      components, caption, settings, fills)
    finally:
        painter.end()
