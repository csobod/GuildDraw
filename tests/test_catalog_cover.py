"""The catalog's cover and back as GuildDraw draws them (2.3.2,
`framedraft/export/catalog_cover.py`): the two schemes, the seal as vector
paths, the lettering fitted to the page, and the PDFs."""
import re
import zlib

import pytest
from PySide6.QtGui import QColor, QImage, QPainter

from framedraft.export import catalog_cover as cover
from framedraft.export.catalog_pdf import PAPER_MM

GRAY, YELLOW = "#2a2a2a", "#ffd580"
PPM = 100 / 25.4


def _render(kind, paper="a5", scheme="dark", **words) -> QImage:
    pw, ph = PAPER_MM[paper][1], PAPER_MM[paper][0]
    img = QImage(round(pw * PPM), round(ph * PPM), QImage.Format.Format_ARGB32)
    img.fill(QColor("#ff00ff"))
    p = QPainter(img)
    if kind == "cover":
        cover.paint_cover(p, pw, ph, PPM, words.get("title", ""),
                          words.get("subtitle", ""), scheme)
    else:
        cover.paint_back(p, pw, ph, PPM, words.get("line", ""), scheme)
    p.end()
    return img


def _ink_box(img, ink, y0=0, y1=None) -> tuple[int, int, int, int]:
    """The box round every pixel nearer the lettering's color than the ground's."""
    target = QColor(ink)
    xs, ys = [], []
    for y in range(y0, y1 if y1 is not None else img.height(), 2):
        for x in range(0, img.width(), 2):
            c = img.pixelColor(x, y)
            if (abs(c.red() - target.red()) + abs(c.green() - target.green())
                    + abs(c.blue() - target.blue())) < 60:
                xs.append(x)
                ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


# ── the schemes ────────────────────────────────────────────────────────────

def test_the_schemes_are_the_interfaces_own_colors():
    """Dark: the dark scheme's gray ground and the Guild yellow lettering.
    Light: the reverse. The shipped values, whatever the maker's overrides."""
    from framedraft import theme
    assert cover.scheme_colors("dark") == (GRAY, YELLOW)
    assert cover.scheme_colors("light") == (YELLOW, GRAY)
    assert cover.scheme_colors("nonsense") == (GRAY, YELLOW)
    theme.set_override("chrome.panel", "#123456", dark=True)
    try:
        assert cover.scheme_colors("dark") == (GRAY, YELLOW)
    finally:
        theme.set_override("chrome.panel", None, dark=True)


@pytest.mark.parametrize("scheme,ground,ink", [("dark", GRAY, YELLOW),
                                               ("light", YELLOW, GRAY)])
def test_the_ground_runs_edge_to_edge_under_a_frame_rule(scheme, ground, ink):
    img = _render("cover", scheme=scheme, title="Spring Collection")
    w, h = img.width(), img.height()
    for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 8, h // 2)):
        assert img.pixelColor(x, y).name() == ground
    # the fine rule, 7 mm in from each edge
    d = round(7.0 * PPM)
    assert any(img.pixelColor(x, h // 2).name() != ground for x in range(d - 2, d + 3))
    assert any(img.pixelColor(w // 2, y).name() != ground for y in range(d - 2, d + 3))
    assert any(img.pixelColor(x, h // 2).name() != ground
               for x in range(w - d - 3, w - d + 3))
    # and nothing between the rule and the paper's edge
    assert all(img.pixelColor(x, h // 2).name() == ground for x in range(0, d - 3))
    assert ink != ground


# ── the layout ─────────────────────────────────────────────────────────────

def _inside_the_rule(img, ink):
    """The lettering and seal: the ink box with the frame rule's band cut off."""
    d = round(9.0 * PPM)
    box = img.copy(d, d, img.width() - 2 * d, img.height() - 2 * d)
    left, top, right, bottom = _ink_box(box, ink)
    return left + d, top + d, right + d, bottom + d


@pytest.mark.parametrize("paper", ["a5", "half_letter"])
def test_the_cover_is_one_block_centered_on_the_page(paper):
    img = _render("cover", paper, title="Spring Collection",
                  subtitle="Handmade Spectacles · 2027")
    left, top, right, bottom = _inside_the_rule(img, YELLOW)
    assert (left + right) / 2 == pytest.approx(img.width() / 2, abs=4)
    assert (top + bottom) / 2 == pytest.approx(img.height() / 2, abs=6)


def test_without_a_title_the_seal_stands_alone_and_larger():
    lone = _inside_the_rule(_render("cover"), YELLOW)
    titled = _inside_the_rule(_render("cover", title="Spring"), YELLOW)
    lone_h, lone_w = lone[3] - lone[1], lone[2] - lone[0]
    assert lone_w == pytest.approx(lone_h, abs=4)             # the seal, a circle
    assert lone_h > 0.55 * _render("cover").height()
    seal_w = 0.46 * _render("cover").height()
    assert titled[3] - titled[1] > seal_w                    # the seal and a line


def test_a_long_title_is_made_to_fit_the_page():
    long = "The Collected Spectacle Frames of a Very Long-Winded Workshop, Volume Two"
    img = _render("cover", title=long)
    left, _top, right, _bottom = _inside_the_rule(img, YELLOW)
    side = 22.0 * PPM
    assert left >= side - 3 and right <= img.width() - side + 3


def test_the_back_is_the_seal_small_and_one_line():
    bare = _inside_the_rule(_render("back"), YELLOW)
    lined = _inside_the_rule(_render("back", line="guild.vision"), YELLOW)
    h = _render("back").height()
    assert bare[3] - bare[1] == pytest.approx(0.24 * h, abs=4)
    assert lined[3] - lined[1] > bare[3] - bare[1]            # the line beneath
    for box in (bare, lined):
        assert (box[1] + box[3]) / 2 == pytest.approx(h / 2, abs=5)


# ── the seal ───────────────────────────────────────────────────────────────

def test_the_seal_is_read_whole():
    shapes, size = cover.seal_shapes()
    assert size == pytest.approx(221.4, abs=0.1)
    fills = [p for p, w in shapes if w is None]
    strokes = [w for _p, w in shapes if w is not None]
    assert (len(fills), len(strokes)) == (20, 163)
    assert min(strokes) > 0.5 and max(strokes) < 2.0          # in the seal's units
    # every path lies in the seal's own square
    for path, _w in shapes:
        box = path.boundingRect()
        assert box.left() > -1 and box.top() > -1
        assert box.right() < size + 1 and box.bottom() < size + 1


def test_a_path_is_read_command_by_command():
    path = cover._path_from_d("m 10,20 h 5 v 5 H 10 z M 0,0 L 1,1 c 1,0 2,1 2,2 C 5,5 6,6 7,7")
    pts = [(path.elementAt(i).x, path.elementAt(i).y) for i in range(path.elementCount())]
    assert pts[:5] == [(10, 20), (15, 20), (15, 25), (10, 25), (10, 20)]
    assert pts[5:7] == [(0, 0), (1, 1)]
    assert pts[7:10] == [(2, 1), (3, 2), (3, 3)]              # relative cubic
    assert pts[-1] == (7, 7)                                  # absolute cubic
    # further pairs after a move are lines; exponents are numbers
    path = cover._path_from_d("m 1,1 2,0 0,2e0")
    assert [(path.elementAt(i).x, path.elementAt(i).y) for i in range(3)] == [
        (1, 1), (3, 1), (3, 3)]


def test_a_command_the_reader_does_not_know_is_an_error_not_a_wrong_seal():
    with pytest.raises(ValueError):
        cover._path_from_d("M 0,0 A 5,5 0 0 1 10,10")
    with pytest.raises(ValueError):
        cover._path_from_d("10,10 L 5,5")
    with pytest.raises(ValueError):
        cover._transform("skewX(30)")


def test_a_seal_that_cannot_be_read_leaves_a_cover_without_one(monkeypatch, tmp_path):
    monkeypatch.setattr(cover, "_SEAL_PATH", tmp_path / "gone.svg")
    monkeypatch.setattr(cover, "_seal_cache", None)
    img = _render("cover", title="Spring")
    assert img.pixelColor(0, 0).name() == GRAY                # still a cover
    monkeypatch.setattr(cover, "_seal_cache", None)           # read afresh after


# ── the PDFs ───────────────────────────────────────────────────────────────

def _content(path) -> bytes:
    data = open(path, "rb").read()
    out = b""
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.S):
        try:
            out += zlib.decompress(m.group(1))
        except zlib.error:
            pass
    return out


@pytest.mark.parametrize("paper,size", [("a5", (595, 420)), ("half_letter", (612, 396))])
def test_the_cover_and_back_are_written_on_the_catalogs_paper(tmp_path, paper, size):
    from pypdf import PdfReader
    c, b = tmp_path / "cover.pdf", tmp_path / "back.pdf"
    cover.export_cover_pdf(str(c), paper, "Spring Collection", "2027", "light")
    cover.export_back_pdf(str(b), paper, "guild.vision", "dark")
    for path in (c, b):
        page = PdfReader(str(path)).pages[0]
        assert (round(float(page.mediabox.width)), round(float(page.mediabox.height))) \
            == pytest.approx(size, abs=1)


def test_the_seal_goes_into_the_pdf_as_paths_and_none_is_stroked_unasked(tmp_path):
    """Through Qt's SVG renderer, the PDF writer followed each of the seal's
    filled shapes with its outline stroked a unit wide: the lettering printed
    bold and the ruler lost its graduations. The paths are painted directly;
    no fill is followed by a stroke turned into a fill."""
    out = tmp_path / "cover.pdf"
    cover.export_cover_pdf(str(out), "a5", "", "", "dark")
    text = _content(out)
    assert len(re.findall(rb"(?m)^f\*?$", text)) >= 20          # the seal's fills
    assert len(re.findall(rb"(?m)^S$", text)) >= 163            # and its strokes
    assert b"\nh f\n" not in text                               # no stray outline
    assert b"/Subtype /Image" not in open(out, "rb").read()     # nothing is a raster


def test_a_cover_that_cannot_be_written_says_so(tmp_path):
    with pytest.raises(OSError):
        cover.export_cover_pdf(str(tmp_path / "no such folder" / "cover.pdf"))
