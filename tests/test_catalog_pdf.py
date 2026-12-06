"""PDF-for-Catalog export: component gathering, layout render, PDF write."""
import os

from PySide6.QtGui import QImage, QPainter, QColor

from framedraft.document import Curve, SplineNode, Layer
from framedraft.geometry import compute_catmull_handles
from framedraft.export.catalog_pdf import (
    paint_catalog, export_catalog_pdf, _content_bbox, PAPER_MM,
)


def _spline(pts, layer, closed=True):
    ns = [SplineNode(x=x, y=y) for x, y in pts]
    compute_catmull_handles(ns, closed)
    return Curve(kind="spline", layer=layer, nodes=ns, closed=closed)


def _sample_components():
    front = [_spline([(8, 0), (24, -16), (42, 0), (24, 17)], Layer.OUTLINE),
             _spline([(10, 0), (24, -13), (39, 0), (24, 14)], Layer.LENS)]
    temple = [_spline([(0, 0), (60, -3), (145, 2), (145, 10), (60, 9), (0, 8)],
                      Layer.OUTLINE)]
    return {"front": front, "temple_r": temple, "temple_l": list(temple)}


_SETTINGS = {
    "paper": "a5", "line_weight_mm": 0.6, "caption": True,
    "caption_font": "Courier New", "show_scale": False,
    "front_layers": ["OUTLINE", "LENS"], "temple_layers": ["OUTLINE"],
}


def _render(components, settings, caption, fills=None):
    pw, ph = PAPER_MM["a5"][1], PAPER_MM["a5"][0]   # landscape
    ppm = 150 / 25.4
    img = QImage(round(pw * ppm), round(ph * ppm), QImage.Format.Format_ARGB32)
    img.fill(QColor("#ffffff"))
    p = QPainter(img)
    paint_catalog(p, pw, ph, ppm, components, caption, settings, fills)
    p.end()
    return img


def _ink_count(img):
    return sum(1 for x in range(0, img.width(), 6) for y in range(0, img.height(), 6)
               if img.pixelColor(x, y) != QColor("#ffffff"))


def test_content_bbox_covers_geometry():
    c = _spline([(0, 0), (10, -5), (20, 0), (10, 8)], Layer.OUTLINE)
    bb = _content_bbox([c])
    assert bb is not None
    assert bb[0] <= 0 and bb[2] >= 20 and bb[1] <= -5 and bb[3] >= 8


def test_content_bbox_none_when_empty():
    assert _content_bbox([]) is None


def test_paint_draws_all_components_and_caption():
    img = _render(_sample_components(), _SETTINGS, "ACETATE-52-18-145")
    # a good amount of ink (three components + caption)
    assert _ink_count(img) > 200
    # caption is in the lower-right quadrant → that region has ink
    w, h = img.width(), img.height()
    lower_right = sum(
        1 for x in range(w * 3 // 4, w, 4) for y in range(h * 4 // 5, h, 4)
        if img.pixelColor(x, y) != QColor("#ffffff"))
    assert lower_right > 0, "no caption ink in the lower-right corner"


def test_paint_empty_components_is_noop():
    img = _render({"front": [], "temple_r": [], "temple_l": []}, _SETTINGS, "x")
    assert _ink_count(img) == 0


def test_caption_off_removes_lower_right_ink():
    s = {**_SETTINGS, "caption": False}
    img = _render(_sample_components(), s, "SHOULD-NOT-APPEAR")
    w, h = img.width(), img.height()
    lower_right = sum(
        1 for x in range(w * 3 // 4, w, 4) for y in range(h * 9 // 10, h, 4)
        if img.pixelColor(x, y) != QColor("#ffffff"))
    assert lower_right == 0


def test_export_writes_a_pdf(tmp_path):
    out = tmp_path / "catalog.pdf"
    export_catalog_pdf(str(out), _sample_components(), _SETTINGS, "MODEL-A")
    assert out.exists() and os.path.getsize(out) > 1000
    assert out.read_bytes()[:5] == b"%PDF-"


def test_export_half_letter(tmp_path):
    out = tmp_path / "hl.pdf"
    export_catalog_pdf(str(out), _sample_components(),
                       {**_SETTINGS, "paper": "half_letter"}, "MODEL-B")
    assert out.exists() and out.read_bytes()[:5] == b"%PDF-"


def _scale_note_ink(ppm, settings):
    """The lower-left corner of the page (60 by 16 mm) painted at *ppm*
    pixels a millimeter with the caption off: the ink rows there, top to
    bottom, as millimeters above the page's bottom edge."""
    pw, ph = PAPER_MM["a5"][1], PAPER_MM["a5"][0]
    img = QImage(round(60 * ppm), round(16 * ppm), QImage.Format.Format_ARGB32)
    img.fill(QColor("#ffffff"))
    p = QPainter(img)
    p.translate(0, -(ph - 16) * ppm)                # the page's last 16 mm
    paint_catalog(p, pw, ph, ppm, _sample_components(),
                  "", {**_SETTINGS, **settings}, None)
    p.end()
    step = max(1, round(ppm / 12))
    rows = [y for y in range(0, img.height(), step)
            if any(img.pixelColor(x, y) != QColor("#ffffff")
                   for x in range(0, img.width(), step))]
    return [(img.height() - y) / ppm for y in rows]


def test_the_scale_note_prints_at_a_pdfs_resolution():
    """*Print the scale* printed nothing in a real PDF: the note's box was 20
    device pixels high, which is 3.4 mm on a 150 dpi preview and 0.42 mm at a
    PDF's 1200 dpi, and the lettering was clipped away. The box is sized in
    millimeters, so the note is the same on every device."""
    for dpi in (150, 1200):
        ppm = dpi / 25.4
        assert _scale_note_ink(ppm, {"show_scale": False}) == [], dpi
        ink = _scale_note_ink(ppm, {"show_scale": True})
        assert ink, f"no scale note at {dpi} dpi"
        # whole letters (8 pt capitals stand about 2 mm), above the margin
        assert max(ink) - min(ink) >= 1.5, (dpi, max(ink) - min(ink))
        assert 11.5 <= min(ink) and max(ink) <= 16.0, (dpi, min(ink), max(ink))


def test_the_scale_note_is_in_the_exported_pdf(tmp_path):
    """The same, read back from a real file as a picture."""
    import pytest
    pytest.importorskip("PySide6.QtPdf")
    from PySide6.QtCore import QSize
    from PySide6.QtPdf import QPdfDocument

    def lower_left_ink(show):
        out = tmp_path / f"scale-{show}.pdf"
        export_catalog_pdf(str(out), _sample_components(),
                           {**_SETTINGS, "caption": False, "show_scale": show}, "")
        doc = QPdfDocument()
        doc.load(str(out))
        size = doc.pagePointSize(0)
        img = doc.render(0, QSize(round(size.width() * 4), round(size.height() * 4)))
        w, h = img.width(), img.height()
        return sum(1 for x in range(0, w // 3, 2) for y in range(h * 8 // 10, h, 2)
                   if img.pixelColor(x, y).alpha() > 40
                   and img.pixelColor(x, y).lightness() < 160)
    assert lower_left_ink(False) == 0
    assert lower_left_ink(True) > 40


def _ink_centroid_y(img):
    total = wsum = 0
    for y in range(0, img.height(), 3):
        for x in range(0, img.width(), 3):
            if img.pixelColor(x, y) != QColor("#ffffff"):
                total += 1
                wsum += y
    return (wsum / total) if total else 0.0


def test_content_offset_shifts_drawing_down_not_caption():
    """The vertical offset moves the drawing (front + temples) down the page;
    the caption stays pinned to the corner."""
    comps = _sample_components()
    centered = _render(comps, {**_SETTINGS, "content_offset_mm": 0.0}, "NAME")
    shifted = _render(comps, {**_SETTINGS, "content_offset_mm": 20.0}, "NAME")
    # ink overall moves down; a +20 mm shift at 150 dpi ≈ +118 px
    assert _ink_centroid_y(shifted) > _ink_centroid_y(centered) + 30
    # caption still present in the lower-right corner in both
    for img in (centered, shifted):
        w, h = img.width(), img.height()
        lr = sum(1 for x in range(w * 3 // 4, w, 4) for y in range(h * 4 // 5, h, 4)
                 if img.pixelColor(x, y) != QColor("#ffffff"))
        assert lr > 0


# ═══════════════════════════════════════════════════════════════════════
# Frame Fill / Lens Fill on the catalog sheet (v1.2)
#
# The overlays are display-only — they never become geometry — but a catalog
# page is the one export where the maker wants the color, so Settings ▸ PDF
# can print them under the line work. The specs come straight off each
# workspace's live scene, so the sheet shows the tint the canvas shows.
# ═══════════════════════════════════════════════════════════════════════

from framedraft.canvas.scene import FrameScene                       # noqa: E402

_FILL_HEX = "#2a6099"


def _front_scene(fill=True, lens_fill=False):
    """A scene holding the sample front with the overlays switched on, and the
    same curve objects handed to the catalog as its "front" component."""
    scene = FrameScene()
    front = _sample_components()["front"]
    for c in front:
        scene.add_curve(c)
    if fill:
        scene.set_fill_color(_FILL_HEX)
        scene.set_fill_opacity(1.0)      # opaque, so a pixel probe reads it back
        assert scene.set_fill_visible(True) == "ok"
    if lens_fill:
        scene.set_lens_fill_colors("#101060", "#d0d0ff")
        scene.set_lens_fill_opacity(1.0)
        scene.set_lens_fill_intensity(1.0)
        assert scene.set_lens_fill_visible(True) == "ok"
    return scene, front


def _fills_for(scene):
    return {"front": {"frame": scene.fill_paint_spec(),
                      "lens":  scene.lens_fill_paint_spec()}}


def _color_tally(img):
    """{hex: count} over a coarse grid of the sheet, whites dropped."""
    counts = {}
    for x in range(0, img.width(), 3):
        for y in range(0, img.height(), 3):
            c = img.pixelColor(x, y)
            if c != QColor("#ffffff"):
                counts[c.name()] = counts.get(c.name(), 0) + 1
    return counts


# ---------------------------------------------------------------- scene side

def test_scene_reports_no_fill_while_the_overlays_are_hidden():
    scene, _ = _front_scene(fill=False)
    assert scene.fill_paint_spec() is None
    assert scene.lens_fill_paint_spec() == []


def test_scene_reports_the_frame_fill_it_is_showing():
    scene, _ = _front_scene(fill=True)
    spec = scene.fill_paint_spec()
    assert spec is not None
    assert not spec["path"].isEmpty()
    assert spec["brush"].color().name() == _FILL_HEX
    # A color brush carries its own alpha, so the painter must not fade it a
    # second time — that is the swatch's job, not the color's.
    assert spec["opacity"] == 1.0


def test_scene_reports_one_spec_per_lens():
    scene, _ = _front_scene(fill=False, lens_fill=True)
    specs = scene.lens_fill_paint_spec()
    assert len(specs) == 1                       # the sample front has one lens
    path, brush = specs[0]
    assert not path.isEmpty()
    assert brush.gradient() is not None


def test_a_broken_outline_reports_no_frame_fill():
    """A perimeter that no longer closes can't be filled honestly on paper any
    more than it can on screen."""
    scene, front = _front_scene(fill=True)
    scene.remove_curve(front[0])                 # take the OUTLINE away
    assert scene.fill_paint_spec() is None


# ---------------------------------------------------------------- paint side

def test_the_frame_fill_floods_the_profile_on_the_sheet():
    scene, front = _front_scene(fill=True)
    # The front alone, so the temples' long strokes don't out-vote the flood.
    comps = {"front": front, "temple_r": [], "temple_l": []}

    plain  = _render(comps, _SETTINGS, "NAME")
    filled = _render(comps, _SETTINGS, "NAME", _fills_for(scene))

    assert _FILL_HEX not in _color_tally(plain)
    # A flooded profile, not a tinted edge: the fill is the page's main color.
    tally = _color_tally(filled)
    assert max(tally, key=tally.get) == _FILL_HEX

    # …and every pixel it covers was bare paper before, so it went under the
    # line work rather than over it.
    flooded = [(x, y) for y in range(0, filled.height(), 2)
               for x in range(0, filled.width(), 2)
               if filled.pixelColor(x, y).name() == _FILL_HEX]
    assert len(flooded) > 200
    assert all(plain.pixelColor(x, y) == QColor("#ffffff") for x, y in flooded)


def test_the_lens_aperture_stays_out_of_the_frame_fill():
    """The fill is the OUTLINE minus the LENS apertures — printing it must not
    paint the lens shut."""
    scene, front = _front_scene(fill=True)
    comps = {**_sample_components(), "front": front}
    filled = _render(comps, _SETTINGS, "NAME", _fills_for(scene))
    # The lens center (24, ~0 in scene mm) is the middle of the front row.
    w = filled.width()
    row_top = min(y for y in range(0, filled.height(), 2)
                  for x in range(0, w, 2)
                  if filled.pixelColor(x, y) != QColor("#ffffff"))
    # Sample a horizontal band a third of the way down the front and confirm
    # white (the open aperture) still survives inside the colored profile.
    band = row_top + 40
    row = [filled.pixelColor(x, band).name() for x in range(0, w, 2)]
    assert _FILL_HEX in row
    first, last = row.index(_FILL_HEX), len(row) - 1 - row[::-1].index(_FILL_HEX)
    assert "#ffffff" in row[first:last], "the aperture was painted over"


def test_the_lens_fill_runs_dark_to_light_down_the_aperture():
    scene, front = _front_scene(fill=False, lens_fill=True)
    comps = {**_sample_components(), "front": front}
    img = _render(comps, _SETTINGS, "NAME", _fills_for(scene))
    tinted = [(x, y) for y in range(0, img.height(), 2)
              for x in range(0, img.width(), 2)
              if img.pixelColor(x, y).blue() > img.pixelColor(x, y).red() + 20]
    assert tinted, "no lens tint reached the sheet"
    ys = [y for _x, y in tinted]
    top_row, bottom_row = min(ys), max(ys)
    top    = [img.pixelColor(x, y) for x, y in tinted if y <= top_row + 2]
    bottom = [img.pixelColor(x, y) for x, y in tinted if y >= bottom_row - 2]
    # #101060 at the top, #d0d0ff at the bottom: the run gets lighter.
    assert (sum(c.lightness() for c in bottom) / len(bottom)
            > sum(c.lightness() for c in top) / len(top) + 20)


def test_no_fill_spec_paints_exactly_the_old_sheet():
    """fills=None and fills={} must both leave the pre-1.2 sheet untouched."""
    comps = _sample_components()
    a = _render(comps, _SETTINGS, "NAME", None)
    b = _render(comps, _SETTINGS, "NAME", {})
    assert _color_tally(a) == _color_tally(b)
    assert _ink_count(a) > 0


def test_a_fill_cannot_escape_its_own_component():
    """The fill comes off the OUTLINE/LENS layers whether or not the sheet is
    printing those, so an odd layer choice must not let a tint wash over the
    temples below it."""
    scene, front = _front_scene(fill=True)
    # Print the front's ENGRAVING layer — i.e. nothing of the profile the fill
    # was computed from — and give the row a tiny bbox to place against.
    tiny = [_spline([(24, -1), (25, -1), (25, 0), (24, 0)], Layer.ENGRAVING)]
    comps = {**_sample_components(), "front": tiny}
    img = _render(comps, _SETTINGS, "NAME", _fills_for(scene))
    # A hair of color inside the 1 mm box is fine; a flooded page is not.
    assert _color_tally(img).get(_FILL_HEX, 0) < 20


def test_export_writes_a_pdf_with_the_fills(tmp_path):
    scene, front = _front_scene(fill=True, lens_fill=True)
    comps = {**_sample_components(), "front": front}
    out = tmp_path / "filled.pdf"
    export_catalog_pdf(str(out), comps, _SETTINGS, "MODEL-C", _fills_for(scene))
    assert out.exists() and out.read_bytes()[:5] == b"%PDF-"
    plain = tmp_path / "plain.pdf"
    export_catalog_pdf(str(plain), comps, _SETTINGS, "MODEL-C")
    assert os.path.getsize(out) > os.path.getsize(plain)


# ------------------------------------------------------------- app wiring

import pytest                                                       # noqa: E402


@pytest.fixture()
def win(tmp_path, monkeypatch):
    import framedraft.prefs as prefs_mod
    monkeypatch.setattr(prefs_mod, "_DIR", tmp_path)
    monkeypatch.setattr(prefs_mod, "_FILE", tmp_path / "prefs.json")
    from framedraft.app import MainWindow
    w = MainWindow()
    yield w
    w._dirty = False
    w.close()
    w.deleteLater()


def _show_the_front_fill(win):
    from helpers import circle, closed_diamond
    from framedraft.document import Layer
    ws = win._workspaces[0]
    ws.add_curve(closed_diamond(0, 0, 40, layer=Layer.OUTLINE))
    ws.add_curve(circle(-15, 0, 8))
    ws.add_curve(circle(15, 0, 8))
    win._fill_show_chk.setChecked(True)
    win._lens_fill_show_chk.setChecked(True)
    assert ws.scene.fill_paint_spec() is not None
    return ws


def test_settings_dialog_round_trips_the_frame_style():
    from framedraft.app import SettingsDialog
    from framedraft.prefs import DEFAULTS
    dlg = SettingsDialog(dict(DEFAULTS), None)
    cat = dlg.to_prefs()["catalog_pdf"]
    assert cat["frame_style"] == "filled"            # not a page of bare lines
    assert cat["fill_color"] == "#1a1a1a"
    assert "include_fill" not in cat                 # the switch it replaced
    assert dlg._cat_fill_btn.isEnabled()
    dlg._cat_style.setCurrentIndex(dlg._cat_style.findData("hatched"))
    assert not dlg._cat_fill_btn.isEnabled()         # a hatch has no fill color
    assert dlg.to_prefs()["catalog_pdf"]["frame_style"] == "hatched"


def test_the_sheet_is_filled_by_default_whether_the_canvas_shows_a_fill(win):
    """2.3.2: "we do not want a default of just a line". A design with its
    Frame Fill off prints in the catalog's fill color; one with it on prints
    its own."""
    ws = _show_the_front_fill(win)
    assert win._prefs["catalog_pdf"]["frame_style"] == "filled"
    own = win._gather_catalog_fills()["front"]
    assert own["frame"]["brush"].color().name() == ws.scene.fill_state()["color"]
    assert own["hatch"] is None and len(own["lens"]) == 2

    win._fill_show_chk.setChecked(False)             # the canvas shows no fill
    win._lens_fill_show_chk.setChecked(False)
    fills = win._gather_catalog_fills()
    assert set(fills) == {"front"}                   # the temples have no geometry
    frame = fills["front"]["frame"]
    assert frame["brush"].color().name() == "#1a1a1a" and frame["opacity"] == 1.0
    assert not frame["path"].isEmpty()
    assert fills["front"]["lens"] == []              # the tint as the canvas shows it

    win._prefs["catalog_pdf"]["fill_color"] = "#335577"
    assert (win._gather_catalog_fills()["front"]["frame"]["brush"].color().name()
            == "#335577")


def test_hatched_hands_the_shape_over_and_no_frame_fill(win):
    _show_the_front_fill(win)                        # its own fill is on
    win._prefs["catalog_pdf"]["frame_style"] = "hatched"
    fills = win._gather_catalog_fills()
    assert fills["front"]["frame"] is None           # a hatch, not the fill
    assert not fills["front"]["hatch"].isEmpty()
    assert len(fills["front"]["lens"]) == 2          # the tints still print


def test_line_only_is_the_old_sheet(win):
    _show_the_front_fill(win)
    win._prefs["catalog_pdf"]["frame_style"] = "outline"
    assert win._gather_catalog_fills() == {}


def test_an_outline_that_does_not_close_prints_its_line_work(win):
    from helpers import line
    from framedraft.document import Layer
    ws = win._workspaces[0]
    ws.add_curve(line([(0, 0), (40, 0), (40, 20)], layer=Layer.OUTLINE))
    assert ws.scene.frame_shape_path() is None
    for style in ("filled", "hatched"):
        win._prefs["catalog_pdf"]["frame_style"] = style
        assert win._gather_catalog_fills() == {}


def test_an_unknown_style_is_the_default():
    from framedraft.export.catalog_pdf import frame_style
    assert frame_style({"frame_style": "sparkly"}) == "filled"
    assert frame_style({}) == "filled" and frame_style(None) == "filled"


# ----------------------------------------------------------- the hatch

def _dark(img, x, y):
    return img.pixelColor(x, y).lightness() < 200


def test_the_hatch_stays_inside_the_shape_and_leaves_the_lens_open():
    from PySide6.QtGui import QPainterPath
    scene, front = _front_scene(fill=False)
    shape = scene.frame_shape_path()
    assert shape is not None                          # the fill need not be on
    comps = {**_sample_components(), "front": front}
    plain = _render(comps, _SETTINGS, "NAME")
    hatched = _render(comps, _SETTINGS, "NAME", {"front": {"hatch": shape}})
    added = [(x, y) for y in range(0, hatched.height(), 2)
             for x in range(0, hatched.width(), 2)
             if _dark(hatched, x, y) and not _dark(plain, x, y)]
    assert len(added) > 150                           # there is a hatch
    # The hatch is lines, not a flood: most of the frame is still paper.
    xs, ys = [x for x, _ in added], [y for _, y in added]
    box = (max(xs) - min(xs)) * (max(ys) - min(ys)) / 4.0
    assert len(added) < 0.5 * box
    # ...and it keeps to the front: nothing new over the temples below.
    front_bottom = max(ys)
    temple_top = min(y for y in range(front_bottom + 6, hatched.height(), 2)
                     for x in range(0, hatched.width(), 6) if _dark(plain, x, y))
    assert front_bottom < temple_top
    assert isinstance(shape, QPainterPath)


def test_the_hatch_keeps_its_spacing_when_the_page_scales():
    """The lines are a paper measure: a design shrunk to fit is hatched as
    closely as one at true size."""
    from framedraft.export.catalog_pdf import HATCH_SPACING_MM
    scene, front = _front_scene(fill=False)
    shape = scene.frame_shape_path()
    ppm = 150 / 25.4

    def run_lengths(scale):
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QPen
        from framedraft.export.catalog_pdf import _draw_fill
        img = QImage(500, 400, QImage.Format.Format_ARGB32)
        img.fill(QColor("#ffffff"))
        p = QPainter(img)
        p.scale(ppm * scale, ppm * scale)
        p.translate(-shape.boundingRect().left() + 2, -shape.boundingRect().top() + 2)
        pen = QPen(QColor("#000000"))
        pen.setCosmetic(True)
        pen.setWidthF(1.0)
        _draw_fill(p, {"hatch": shape}, QRectF(shape.boundingRect()), pen,
                   HATCH_SPACING_MM / scale)
        p.end()
        # along one row: the gaps between successive lines, in pixels
        best = []
        for y in range(10, 390, 7):
            hits = [x for x in range(img.width()) if _dark(img, x, y)]
            starts = [x for i, x in enumerate(hits) if i == 0 or x - hits[i - 1] > 1]
            if len(starts) > len(best):
                best = starts
        gaps = [b - a for a, b in zip(best, best[1:], strict=False) if b - a < 20]
        return sum(gaps) / len(gaps)

    full, half = run_lengths(1.0), run_lengths(0.5)
    want = HATCH_SPACING_MM * 2 ** 0.5 * ppm          # a 45° line, cut level
    assert abs(full - want) < 1.0 and abs(half - want) < 1.0


def test_export_writes_a_hatched_pdf(tmp_path):
    scene, front = _front_scene(fill=False)
    comps = {**_sample_components(), "front": front}
    plain = tmp_path / "plain.pdf"
    export_catalog_pdf(str(plain), comps, _SETTINGS, "MODEL-H")
    out = tmp_path / "hatched.pdf"
    export_catalog_pdf(str(out), comps, _SETTINGS, "MODEL-H",
                       {"front": {"hatch": scene.frame_shape_path()}})
    assert out.read_bytes()[:5] == b"%PDF-"
    assert os.path.getsize(out) > os.path.getsize(plain)


# ----------------------------------------------------------- the caption

def test_the_caption_falls_to_the_shipped_face():
    """No face has every glyph, and Courier New is not on every computer: the
    shipped faces follow the face on show, which is the one the setting names
    or, where this computer lacks it, the typewriter face that always stood
    in for it."""
    from PySide6.QtGui import QFont, QFontInfo
    from framedraft import theme, ui_font
    from framedraft.export.catalog_pdf import caption_font
    ui_font.load(theme._FONTS)
    assert caption_font({}, 12.0, 10.0).families() == ["Noto Sans", "DejaVu Sans"]
    assert caption_font({"caption_font": "DejaVu Sans"}, 12.0, 10.0).families() == [
        "DejaVu Sans", "Noto Sans"]
    font = caption_font({"caption_font": "No Such Face"}, 12.0, 10.0)
    asked = QFont("No Such Face")
    asked.setStyleHint(QFont.StyleHint.TypeWriter)
    stand_in = QFontInfo(asked).family()
    assert font.families()[0] == stand_in != "No Such Face"
    assert font.families()[1:] == [f for f in ("Noto Sans", "DejaVu Sans")
                                   if f != stand_in]
    # sized by the device's own pixels: 12 pt is 4.23 mm, here at 10 px/mm
    assert font.pixelSize() == 42


def test_the_caption_is_the_same_size_on_an_image_as_on_paper():
    """A point size goes by the device's stated resolution, which a preview
    image does not state: the caption there was half its printed size."""
    img = _render(_sample_components(), _SETTINGS, "MODEL-A")
    ppm = 150 / 25.4
    # the caption's band: the 6 mm above the bottom margin, the right half
    band = range(round((148.0 - 12.0 - 6.5) * ppm), round((148.0 - 11.5) * ppm))
    rows = [y for y in band for x in range(img.width() // 2, img.width(), 2)
            if img.pixelColor(x, y) != QColor("#ffffff")]
    cap_height_px = max(rows) - min(rows)
    # Capitals of a 12 pt line, by the face drawn: 2.4 mm in Windows's own
    # Courier New (14 px, 2026-12-06), 2.8 in Liberation Mono, Linux's stand-in
    # for it, 3.0 in Noto Sans. At half size, the fault this holds, under 1.6.
    assert 2.0 * ppm < cap_height_px < 4.5 * ppm


# ----------------------------------------------------- preferences from before

@pytest.mark.parametrize("old", [False, True])
def test_a_preferences_file_from_before_takes_the_filled_style(tmp_path, monkeypatch, old):
    """`include_fill` gave way to `frame_style` in 2.3.2. Off was its shipped
    value, written into every preferences file at the first OK, so it cannot
    be read as a wish for bare lines: either way the page is filled, and the
    old key is gone at the next save."""
    import json
    import framedraft.prefs as prefs_mod
    monkeypatch.setattr(prefs_mod, "_DIR", tmp_path)
    monkeypatch.setattr(prefs_mod, "_FILE", tmp_path / "prefs.json")
    (tmp_path / "prefs.json").write_text(json.dumps({"catalog_pdf": {
        "paper": "half_letter", "line_weight_mm": 0.4, "caption": True,
        "caption_font": "Courier New", "show_scale": False, "include_fill": old,
        "content_offset_mm": 3.0, "front_layers": ["OUTLINE"],
        "temple_layers": ["OUTLINE"]}}), encoding="utf-8")
    cat = prefs_mod.load()["catalog_pdf"]
    assert cat["frame_style"] == "filled" and cat["fill_color"] == "#1a1a1a"
    assert "include_fill" not in cat
    # everything the maker had set is kept; Courier New, the old shipped face
    # written into every file the same way, is the old default and takes the
    # new one (test_the_old_caption_face_is_the_old_default)
    assert (cat["paper"], cat["line_weight_mm"], cat["caption_font"],
            cat["content_offset_mm"]) == ("half_letter", 0.4, "Noto Sans", 3.0)


@pytest.mark.parametrize("raw, face", [
    # a file from before 2.3.2 (no frame style): the old shipped face
    ({"caption_font": "Courier New", "include_fill": False}, "Noto Sans"),
    ({"caption_font": "Courier New"}, "Noto Sans"),
    # a face the maker chose before is kept
    ({"caption_font": "DejaVu Sans Mono", "include_fill": False}, "DejaVu Sans Mono"),
    # from 2.3.2 on the file has a style: Courier New is a choice, and kept
    ({"caption_font": "Courier New", "frame_style": "filled"}, "Courier New"),
])
def test_the_old_caption_face_is_the_old_default(tmp_path, monkeypatch, raw, face):
    """The notes say the caption is Noto Sans now; every upgrader kept
    Courier New, the face shipped until 2.3.2, because it was written into
    their file at the first OK. In a file from before 2.3.2 it is the old
    default, as include_fill's off was, and takes the new one."""
    import json
    import framedraft.prefs as prefs_mod
    monkeypatch.setattr(prefs_mod, "_DIR", tmp_path)
    monkeypatch.setattr(prefs_mod, "_FILE", tmp_path / "prefs.json")
    (tmp_path / "prefs.json").write_text(json.dumps({"catalog_pdf": raw}),
                                         encoding="utf-8")
    assert prefs_mod.load()["catalog_pdf"]["caption_font"] == face


def test_a_style_the_maker_chose_is_kept(tmp_path, monkeypatch):
    import json
    import framedraft.prefs as prefs_mod
    monkeypatch.setattr(prefs_mod, "_DIR", tmp_path)
    monkeypatch.setattr(prefs_mod, "_FILE", tmp_path / "prefs.json")
    (tmp_path / "prefs.json").write_text(json.dumps(
        {"catalog_pdf": {"frame_style": "outline"}}), encoding="utf-8")
    assert prefs_mod.load()["catalog_pdf"]["frame_style"] == "outline"


def test_the_shipped_catalog_page_is_not_a_page_of_bare_lines():
    from framedraft.prefs import DEFAULTS
    cat = DEFAULTS["catalog_pdf"]
    assert cat["frame_style"] in ("filled", "hatched")
    assert cat["caption_font"] == "Noto Sans"        # a face the program ships


# ------------------------------------- the page's layers, and the line work on it

def test_filled_and_hatched_follow_the_pages_own_layers(win):
    """Line only prints the layers the page is set to print; Filled and
    Hatched printed the frame's shape all the same, OUTLINE unticked, cropped
    to whatever the page did print."""
    _show_the_front_fill(win)
    win._prefs["catalog_pdf"]["front_layers"] = ["LENS"]          # no OUTLINE
    for style in ("filled", "hatched"):
        win._prefs["catalog_pdf"]["frame_style"] = style
        front = win._gather_catalog_fills()["front"]
        assert front["frame"] is None and front["hatch"] is None, style
        assert len(front["lens"]) == 2                    # the tints still print
    win._prefs["catalog_pdf"]["front_layers"] = ["OUTLINE", "LENS"]
    assert win._gather_catalog_fills()["front"]["hatch"] is not None


def test_an_outline_hidden_on_the_canvas_is_filled_as_it_is_printed(win):
    """Line only prints the OUTLINE whether the canvas shows it or not; under
    Filled and Hatched a hidden OUTLINE printed its line work and no fill."""
    ws = _show_the_front_fill(win)
    ws.scene.set_layer_visible(Layer.OUTLINE, False)
    outline = [c for c in win._gather_catalog_components()["front"]
               if c.layer == Layer.OUTLINE]
    assert outline                                        # Line only prints it
    win._prefs["catalog_pdf"]["frame_style"] = "filled"
    frame = win._gather_catalog_fills()["front"]["frame"]
    assert frame is not None and not frame["path"].isEmpty()
    # the design's own Frame Fill is on: its own color, not the catalog's
    assert frame["brush"].color().name() == ws.scene.fill_state()["color"]
    win._prefs["catalog_pdf"]["frame_style"] = "hatched"
    assert win._gather_catalog_fills()["front"]["hatch"] is not None
    win._fill_show_chk.setChecked(False)
    win._prefs["catalog_pdf"]["frame_style"] = "filled"
    frame = win._gather_catalog_fills()["front"]["frame"]
    assert frame["brush"].color().name() == "#1a1a1a"


def _body_front():
    """A front whose body is broad enough to hold a hinge pocket and a drill
    hole beside its lens; a pocket line runs out past the outline, onto the
    paper, inside the outline's box (so the page's layout is the same with
    the line work and without)."""
    outline = _spline([(0, 0), (30, -14), (60, 0), (30, 14)], Layer.OUTLINE)
    lens = _spline([(36, 0), (45, -6), (54, 0), (45, 6)], Layer.LENS)
    pocket = Curve(kind="line", layer=Layer.COMPONENT, closed=False,
                   nodes=[SplineNode(x=14, y=0), SplineNode(x=4, y=11)])
    drill = _spline([(16, -2), (18, -4), (20, -2), (18, 0)], Layer.DRILL)
    return [outline, lens], [pocket, drill]


def _render_body(fill_hex, inner=True, style="filled"):
    scene = FrameScene()
    edges, inside = _body_front()
    for c in edges:
        scene.add_curve(c)
    scene.set_fill_color(fill_hex)
    scene.set_fill_opacity(1.0)
    assert scene.set_fill_visible(True) == "ok"
    fills = ({"front": {"frame": scene.fill_paint_spec()}} if style == "filled"
             else {"front": {"hatch": scene.frame_shape_path()}})
    comps = {"front": edges + (inside if inner else []), "temple_r": [], "temple_l": []}
    return _render(comps, _SETTINGS, "", fills)


def _changed(a, b):
    return [(x, y) for y in range(0, a.height()) for x in range(0, a.width())
            if a.pixelColor(x, y) != b.pixelColor(x, y)]


def test_line_work_inside_a_dark_fill_is_drawn_in_the_paper_color():
    """Under the default Filled page a hinge pocket, a drill hole, an inlay
    seat or an engraving inside the frame was drawn in the fill's own ink and
    could not be seen. Over a dark fill it is drawn in the paper's color; the
    part of a line out on the paper stays ink."""
    bare = _render_body("#1a1a1a", inner=False)
    drawn = _render_body("#1a1a1a")
    moved = _changed(bare, drawn)
    on_fill = [drawn.pixelColor(x, y) for x, y in moved
               if bare.pixelColor(x, y).name() == "#1a1a1a"]
    on_paper = [drawn.pixelColor(x, y) for x, y in moved
                if bare.pixelColor(x, y).name() == "#ffffff"]
    assert len(on_fill) > 100, "the line work inside the fill cannot be seen"
    assert sum(c.lightness() > 200 for c in on_fill) > 0.6 * len(on_fill)
    assert on_paper and sum(c.lightness() < 80 for c in on_paper) > 0.6 * len(on_paper)


def test_line_work_inside_a_light_fill_stays_ink():
    bare = _render_body("#e8e0c8", inner=False)
    drawn = _render_body("#e8e0c8")
    on_fill = [drawn.pixelColor(x, y) for x, y in _changed(bare, drawn)
               if bare.pixelColor(x, y).name() == "#e8e0c8"]
    assert len(on_fill) > 100
    assert sum(c.lightness() < 80 for c in on_fill) > 0.6 * len(on_fill)


def test_hatched_and_line_only_keep_their_ink():
    """Hatched and Line only are as they were: every line in ink."""
    bare = _render_body("#1a1a1a", inner=False, style="hatched")
    drawn = _render_body("#1a1a1a", style="hatched")
    changed = [drawn.pixelColor(x, y) for x, y in _changed(bare, drawn)]
    assert len(changed) > 100
    assert sum(c.lightness() < 120 for c in changed) > 0.6 * len(changed)


def test_the_stroke_is_the_one_that_reads_on_the_fill():
    from PySide6.QtGui import QBrush
    from framedraft.export.catalog_pdf import contrast_stroke, fill_tone
    paper, ink = QColor("#ffffff"), QColor("#1a1a1a")
    assert contrast_stroke(QColor("#1a1a1a")) == paper
    assert contrast_stroke(QColor("#5a3a22")) == paper            # a tortoise brown
    assert contrast_stroke(QColor("#e8e0c8")) == ink              # a horn
    assert contrast_stroke(QColor("#ffd580")) == ink
    # a color at half opacity over paper reads lighter than the color
    tone = fill_tone(QBrush(QColor("#000000")), 0.5, paper)
    assert 120 < tone.lightness() < 135
