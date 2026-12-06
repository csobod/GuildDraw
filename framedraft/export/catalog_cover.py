"""The catalog's cover and back, drawn by GuildDraw (2.3.2).

A catalog folder may hold the maker's own ``cover.pdf`` and ``back.pdf``.
When it does not, *File ▸ Catalog…* draws them: the Guild seal, a title and a
subtitle on the cover; the seal, small, and one line on the back. The sheet
is the catalog page's own paper, so the three sit in one booklet.

The colors are the interface's two schemes, at their shipped values and not
the maker's overrides, so a cover is the same on every computer: *dark* is
the dark scheme's gray ground with the Guild yellow for the lettering;
*light* is the reverse, the yellow ground with the gray lettering. The seal
is the vector artwork the splash screen shows, redrawn in the lettering's
color; nothing on the page is a raster.

The seal's paths are read from its SVG here and painted directly, not handed
to Qt's SVG renderer. Through that renderer, Qt's PDF writer followed each of
the seal's filled shapes with its own outline stroked a unit wide in the
fill's color, though the artwork gives those shapes no stroke: on paper the
lettering came out bold and the ruler lost its graduations. (It looks as if
the renderer gives such a shape a pen with an empty brush, which the PDF
writer strokes all the same; that was not traced into Qt.) An image is not
affected, which is why the splash screen never showed it.

``paint_cover`` and ``paint_back`` take any QPainter (a PDF writer, or an
image for a preview) and lay out in millimeters; ``export_cover_pdf`` and
``export_back_pdf`` write the files.
"""
from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QPainter,
                           QPainterPath, QPen, QTransform)

from .. import theme, ui_font
from .catalog_pdf import _make_printer

SCHEMES = ("dark", "light")
DEFAULT_SCHEME = "dark"

_SEAL_PATH = Path(__file__).resolve().parents[1] / "resources" / "gasm_seal.svg"

_RULE_INSET_MM = 7.0             # the frame rule, in from the paper's edge
_RULE_WEIGHT_MM = 0.3
_SIDE_MM = 22.0                  # the least margin beside the lettering


def scheme_colors(scheme: str) -> tuple[str, str]:
    """(ground, lettering) for a scheme: the dark scheme's gray and the
    light scheme's yellow, one way round or the other."""
    gray = theme.default_color("chrome.panel", True)
    yellow = theme.default_color("chrome.bg", False)
    return (yellow, gray) if scheme == "light" else (gray, yellow)


# ── the seal, as paths ─────────────────────────────────────────────────────

_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_TOKEN = re.compile(r"[MmLlHhVvCcZz]|" + _NUMBER.pattern)
_ARGS = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "z": 0}


def _path_from_d(d: str) -> QPainterPath:
    """An SVG path's ``d`` as a QPainterPath: the move, line, horizontal,
    vertical, cubic and close commands, absolute and relative, which are all
    the seal uses. Anything else is an error, so a seal redrawn with arcs
    fails its test and not its print."""
    if re.sub(_TOKEN, "", d).strip(" ,\t\r\n"):
        raise ValueError("a path command the seal reader does not know")
    tokens = _TOKEN.findall(d)
    path = QPainterPath()
    x = y = sx = sy = 0.0
    i, cmd = 0, ""
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
        elif not cmd:
            raise ValueError("a path that starts with a number")
        low, rel = cmd.lower(), cmd.islower()
        n = _ARGS[low]
        if low == "z":
            path.closeSubpath()
            x, y = sx, sy
            continue
        a = [float(t) for t in tokens[i:i + n]]
        if len(a) < n:
            raise ValueError("a path cut short")
        i += n
        if low == "m":
            x, y = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            sx, sy = x, y
            path.moveTo(x, y)
            cmd = "l" if rel else "L"            # further pairs are lines
        elif low == "l":
            x, y = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            path.lineTo(x, y)
        elif low == "h":
            x = x + a[0] if rel else a[0]
            path.lineTo(x, y)
        elif low == "v":
            y = y + a[0] if rel else a[0]
            path.lineTo(x, y)
        else:                                    # c
            ox, oy = (x, y) if rel else (0.0, 0.0)
            path.cubicTo(ox + a[0], oy + a[1], ox + a[2], oy + a[3],
                         ox + a[4], oy + a[5])
            x, y = ox + a[4], oy + a[5]
    return path


def _transform(text: str | None) -> QTransform:
    """An SVG ``transform`` of translate(...) or matrix(...), the two the
    seal uses."""
    t = QTransform()
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = [float(n) for n in _NUMBER.findall(args)]
        if name == "translate":
            t = QTransform.fromTranslate(v[0], v[1] if len(v) > 1 else 0.0) * t
        elif name == "matrix" and len(v) == 6:
            t = QTransform(v[0], v[1], v[2], v[3], v[4], v[5]) * t
        else:
            raise ValueError(f"a transform the seal reader does not know: {name}")
    return t


_seal_cache: tuple | None = None


def seal_shapes() -> tuple[list, float]:
    """The seal as ``([(path, stroke width or None for a fill), ...], size)``:
    every path in the artwork's own square of *size* units, a fill or a
    round-capped stroke of that width. Read once. ``([], 1.0)`` when the
    file cannot be read: a cover without its seal is still a cover."""
    global _seal_cache
    if _seal_cache is None:
        try:
            _seal_cache = _read_seal()
        except Exception:                           # noqa: BLE001
            _seal_cache = ([], 1.0)
    return _seal_cache


def _read_seal() -> tuple[list, float]:
    import xml.etree.ElementTree as ET

    root = ET.parse(_SEAL_PATH).getroot()
    box = [float(n) for n in _NUMBER.findall(root.get("viewBox", ""))]
    if len(box) != 4 or box[2] <= 0:
        raise ValueError("the seal has no viewBox")
    shapes: list = []

    def walk(node, above: QTransform):
        here = _transform(node.get("transform")) * above
        if node.tag.rsplit("}", 1)[-1] == "path":
            style = dict(part.split(":", 1) for part in
                         (node.get("style") or "").split(";") if ":" in part)
            path = here.map(_path_from_d(node.get("d", "")))
            if style.get("fill", "none") != "none":
                path.setFillRule(Qt.FillRule.OddEvenFill
                                 if style.get("fill-rule") == "evenodd"
                                 else Qt.FillRule.WindingFill)
                shapes.append((path, None))
            if style.get("stroke", "none") != "none":
                # the artwork's scale is the same along both axes
                scale = (abs(here.m11() * here.m22() - here.m12() * here.m21())) ** 0.5
                shapes.append((path, float(style.get("stroke-width", 1.0)) * scale))
        for child in node:
            walk(child, here)

    walk(root, QTransform.fromTranslate(-box[0], -box[1]))
    return shapes, box[2]


def draw_seal(painter: QPainter, rect: QRectF, color: str) -> None:
    """The seal in *color*, filling *rect* (a square)."""
    shapes, size = seal_shapes()
    if not shapes:
        return
    ink = QColor(color)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.translate(rect.x(), rect.y())
    painter.scale(rect.width() / size, rect.height() / size)
    for path, width in shapes:
        if width is None:
            painter.fillPath(path, ink)
        else:
            painter.strokePath(path, QPen(ink, width, Qt.PenStyle.SolidLine,
                                          Qt.PenCapStyle.RoundCap,
                                          Qt.PenJoinStyle.RoundJoin))
    painter.restore()


def _font(mm: float, px_per_mm: float, *, medium: bool = False,
          tracking: float = 100.0) -> QFont:
    """The shipped face at a cap-to-descender height of about *mm* on paper,
    in device pixels (see catalog_pdf.caption_font for why not points)."""
    ui_font.load(theme._FONTS)
    font = QFont()
    font.setFamilies([ui_font.FAMILY, ui_font.SYMBOLS])
    font.setPixelSize(max(1, round(mm * px_per_mm)))
    if medium:
        font.setWeight(QFont.Weight.Medium)
    if tracking != 100.0:
        font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, tracking)
    return font


def _fitted(text: str, mm: float, px_per_mm: float, max_w_px: float,
            **kw) -> QFont:
    """The font for *text* at *mm*, made smaller until the line fits."""
    font = _font(mm, px_per_mm, **kw)
    width = QFontMetricsF(font).horizontalAdvance(text)
    if width > max_w_px > 0:
        font.setPixelSize(max(1, int(font.pixelSize() * max_w_px / width)))
    return font


def _line(painter, text, font, color, cx_px, top_px) -> float:
    """Draw *text* centered on *cx_px* with its line's top at *top_px*;
    returns the line's height in pixels."""
    fm = QFontMetricsF(font)
    painter.setFont(font)
    painter.setPen(QPen(QColor(color)))
    w = fm.horizontalAdvance(text) + 4
    painter.drawText(QRectF(cx_px - w / 2.0, top_px, w, fm.height()),
                     int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop),
                     text)
    return fm.height()


def _ground(painter, w_px, h_px, ground, ink, px_per_mm):
    """The page's ground, edge to edge, and the fine frame rule on it."""
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    # A pixel past every edge: a preview image is a whole number of pixels
    # and the page is not, and the last column came out half ground.
    painter.fillRect(QRectF(-1, -1, w_px + 2, h_px + 2), QColor(ground))
    pen = QPen(QColor(ink))
    pen.setWidthF(_RULE_WEIGHT_MM * px_per_mm)
    pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    d = _RULE_INSET_MM * px_per_mm
    painter.drawRect(QRectF(d, d, w_px - 2 * d, h_px - 2 * d))


def paint_cover(painter: QPainter, page_w_mm: float, page_h_mm: float,
                px_per_mm: float, title: str = "", subtitle: str = "",
                scheme: str = DEFAULT_SCHEME) -> None:
    """The cover: the seal, the title beneath it, a short rule and the
    subtitle, as one block centered on the page. Without a title the seal
    stands alone, larger."""
    ground, ink = scheme_colors(scheme)
    ppm = px_per_mm
    w_px, h_px = page_w_mm * ppm, page_h_mm * ppm
    title, subtitle = (title or "").strip(), (subtitle or "").strip()
    painter.save()
    _ground(painter, w_px, h_px, ground, ink, ppm)

    max_w = (page_w_mm - 2 * _SIDE_MM) * ppm
    lettered = bool(title or subtitle)
    seal_mm = page_h_mm * (0.46 if lettered else 0.60)
    title_font = _fitted(title, 9.0, ppm, max_w, medium=True, tracking=106.0)
    sub_font = _fitted(subtitle, 4.4, ppm, max_w, tracking=112.0)
    title_h = QFontMetricsF(title_font).height() if title else 0.0
    sub_h = QFontMetricsF(sub_font).height() if subtitle else 0.0
    gap_seal = 6.0 * ppm if lettered else 0.0        # seal to the lettering
    rule_gap = 3.2 * ppm if (title and subtitle) else 0.0
    block = (seal_mm * ppm + gap_seal + title_h
             + (2 * rule_gap if rule_gap else 0.0) + sub_h)
    y = (h_px - block) / 2.0
    cx = w_px / 2.0

    draw_seal(painter, QRectF(cx - seal_mm * ppm / 2.0, y,
                              seal_mm * ppm, seal_mm * ppm), ink)
    y += seal_mm * ppm + gap_seal
    if title:
        y += _line(painter, title, title_font, ink, cx, y)
    if rule_gap:
        y += rule_gap
        pen = QPen(QColor(ink))
        pen.setWidthF(_RULE_WEIGHT_MM * ppm)
        painter.setPen(pen)
        half = 14.0 * ppm
        painter.drawLine(int(cx - half), int(y), int(cx + half), int(y))
        y += rule_gap
    if subtitle:
        _line(painter, subtitle, sub_font, ink, cx, y)
    painter.restore()


def paint_back(painter: QPainter, page_w_mm: float, page_h_mm: float,
               px_per_mm: float, line: str = "",
               scheme: str = DEFAULT_SCHEME) -> None:
    """The back: the seal, small, in the middle of the page, and one line
    beneath it when there is one."""
    ground, ink = scheme_colors(scheme)
    ppm = px_per_mm
    w_px, h_px = page_w_mm * ppm, page_h_mm * ppm
    line = (line or "").strip()
    painter.save()
    _ground(painter, w_px, h_px, ground, ink, ppm)

    seal_mm = page_h_mm * 0.24
    font = _fitted(line, 3.6, ppm, (page_w_mm - 2 * _SIDE_MM) * ppm,
                   tracking=110.0)
    line_h = QFontMetricsF(font).height() if line else 0.0
    gap = 5.0 * ppm if line else 0.0
    block = seal_mm * ppm + gap + line_h
    y = (h_px - block) / 2.0
    cx = w_px / 2.0
    draw_seal(painter, QRectF(cx - seal_mm * ppm / 2.0, y,
                              seal_mm * ppm, seal_mm * ppm), ink)
    if line:
        _line(painter, line, font, ink, cx, y + seal_mm * ppm + gap)
    painter.restore()


def _export(path: str, paper: str, paint) -> None:
    from PySide6.QtPrintSupport import QPrinter

    printer = _make_printer(path, paper)
    page_mm = printer.pageRect(QPrinter.Unit.Millimeter)
    px_per_mm = printer.logicalDpiX() / 25.4
    painter = QPainter()
    if not painter.begin(printer):
        raise OSError(f"could not write {path}")
    try:
        paint(painter, page_mm.width(), page_mm.height(), px_per_mm)
    finally:
        painter.end()


def export_cover_pdf(path: str, paper: str = "a5", title: str = "",
                     subtitle: str = "", scheme: str = DEFAULT_SCHEME) -> None:
    """Write the cover to *path* on the catalog's *paper*, landscape."""
    _export(path, paper, lambda p, w, h, ppm: paint_cover(
        p, w, h, ppm, title, subtitle, scheme))


def export_back_pdf(path: str, paper: str = "a5", line: str = "",
                    scheme: str = DEFAULT_SCHEME) -> None:
    """Write the back to *path* on the catalog's *paper*, landscape."""
    _export(path, paper, lambda p, w, h, ppm: paint_back(p, w, h, ppm, line, scheme))
