"""The catalog as a folder of PDFs and the one PDF made of it (2.3.2,
`framedraft/export/catalog_book.py`): what the folder holds, the order the
pages go in, and the combining. No window here; Qt only where one test
draws a real page and reads the fitted one back as a picture."""
import re
import subprocess
import sys
from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from framedraft.export import catalog_book as book

A5 = (595.0, 420.0)                 # landscape, as Qt writes the catalog page
A5_MM = (210.0, 148.0)
LETTER = (792.0, 612.0)


def _pdf(path, size=A5, pages=1, rotate=0, info=None, password=None):
    """A PDF of blank pages; the page width marks which file a page came from."""
    w = PdfWriter()
    for _ in range(pages):
        page = w.add_blank_page(width=size[0], height=size[1])
        if rotate:
            page.rotate(rotate)
    if info:
        w.add_metadata(info)
    if password:
        w.encrypt(password, algorithm="RC4-128")
    with open(path, "wb") as f:
        w.write(f)
    return Path(path)


def _widths(path) -> list[int]:
    return [round(float(p.mediabox.width)) for p in PdfReader(str(path)).pages]


@pytest.fixture()
def folder(tmp_path):
    """Three pages, each a width of its own, a cover and a back."""
    d = tmp_path / "catalog"
    d.mkdir()
    _pdf(d / "cover.pdf", (501, 400))
    _pdf(d / "back.pdf", (509, 400))
    for name, w in (("10 Aaron.pdf", 510), ("2 Brigid.pdf", 502), ("Peter.pdf", 520)):
        _pdf(d / name, (w, 400))
    return d


# ── what the folder holds ──────────────────────────────────────────────────

def test_the_pages_come_in_natural_order_and_the_covers_are_not_pages(folder):
    cat = book.scan(folder)
    assert [p.name for p in cat.pages] == ["2 Brigid.pdf", "10 Aaron.pdf", "Peter.pdf"]
    assert cat.cover.name == "cover.pdf" and cat.back.name == "back.pdf"
    assert all(p.ok and p.pages == 1 for p in cat.pages)
    assert cat.page("Peter.pdf").size_mm == pytest.approx((520 / 72 * 25.4, 400 / 72 * 25.4))
    assert cat.page("nobody.pdf") is None


def test_the_covers_are_matched_whatever_their_case(tmp_path):
    _pdf(tmp_path / "Cover.PDF")
    _pdf(tmp_path / "BACK.pdf")
    _pdf(tmp_path / "a.pdf")
    cat = book.scan(tmp_path)
    assert cat.cover.name == "Cover.PDF" and cat.back.name == "BACK.pdf"
    assert [p.name for p in cat.pages] == ["a.pdf"]


def test_only_the_folders_own_pdfs_are_read(folder):
    (folder / "notes.txt").write_text("not a page")
    (folder / ".hidden.pdf").write_bytes(b"%PDF-1.4")
    (folder / "old").mkdir()
    _pdf(folder / "old" / "Zeno.pdf")
    assert len(book.scan(folder).pages) == 3


def test_a_folder_that_is_not_there_holds_nothing(tmp_path):
    cat = book.scan(tmp_path / "gone")
    assert cat.pages == [] and cat.cover is None and cat.back is None
    assert book.catalog_files(cat) == []


def test_a_pdf_that_cannot_be_read_is_listed_with_its_reason(folder):
    (folder / "torn.pdf").write_bytes(b"%PDF-1.4\nthis is not a pdf at all")
    (folder / "empty.pdf").write_bytes(b"")
    _pdf(folder / "locked.pdf", password="secret")
    cat = book.scan(folder)
    bad = {p.name: p for p in cat.pages if not p.ok}
    assert set(bad) == {"torn.pdf", "empty.pdf", "locked.pdf"}
    assert "could not be read" in bad["torn.pdf"].problem
    assert bad["locked.pdf"].problem == "it is locked with a password"
    assert len([p for p in cat.pages if p.ok]) == 3


def test_a_turned_page_is_measured_as_it_is_shown(tmp_path):
    _pdf(tmp_path / "turned.pdf", (420, 595), rotate=90)     # portrait, turned
    pdf = book.read_pdf(tmp_path / "turned.pdf")
    assert pdf.size_mm[0] > pdf.size_mm[1]
    assert book.size_label(pdf.size_mm) == "A5"


def test_sizes_are_named():
    assert book.size_label((210.0, 148.0)) == "A5"
    assert book.size_label((209.9, 148.2)) == "A5"             # Qt's whole points
    assert book.size_label((215.9, 139.7)) == "Half Letter"
    assert book.size_label((148.0, 210.0)) == "A5, portrait"
    assert book.size_label((279.4, 215.9)) == "Letter"
    assert book.size_label((120.0, 80.0)) == "120 × 80 mm"
    assert book.size_label(None) == ""


def test_natural_order_reads_numbers_and_ignores_case():
    names = ["peter 9.pdf", "Peter 10.pdf", "aaron.pdf", "Brigid.pdf", "2.pdf", "10.pdf"]
    assert sorted(names, key=book.natural_key) == [
        "2.pdf", "10.pdf", "aaron.pdf", "Brigid.pdf", "peter 9.pdf", "Peter 10.pdf"]


# ── the order ──────────────────────────────────────────────────────────────

def test_with_no_order_remembered_the_pages_go_by_name():
    assert book.arrange(["b.pdf", "a.pdf", "c.pdf"]) == ["a.pdf", "b.pdf", "c.pdf"]


def test_a_new_file_slots_in_by_name_while_the_order_is_the_natural_one():
    order = ["a.pdf", "c.pdf"]                    # remembered, never dragged
    assert book.arrange(["a.pdf", "b.pdf", "c.pdf"], order) == ["a.pdf", "b.pdf", "c.pdf"]


def test_a_dragged_order_is_kept_and_new_files_join_at_the_end():
    order = ["c.pdf", "a.pdf", "gone.pdf"]        # the maker's own sequence
    got = book.arrange(["a.pdf", "c.pdf", "z.pdf", "b.pdf"], order)
    assert got == ["c.pdf", "a.pdf", "b.pdf", "z.pdf"]


# ── the combining ──────────────────────────────────────────────────────────

def test_the_cover_goes_first_and_the_back_last(folder, tmp_path):
    cat = book.scan(folder)
    out = tmp_path / "book.pdf"
    report = book.combine(out, book.catalog_files(cat), fit=False)
    assert report.ok and (report.pages, report.files) == (5, 5)
    assert _widths(out) == [501, 502, 510, 520, 509]
    assert report.summary() == f"5 pages from 5 files written to {out}."


def test_the_order_and_the_pages_left_out_are_the_makers(folder, tmp_path):
    cat = book.scan(folder)
    files = book.catalog_files(cat, order=["Peter.pdf", "2 Brigid.pdf", "10 Aaron.pdf"],
                               left_out=["2 Brigid.pdf"])
    out = tmp_path / "book.pdf"
    book.combine(out, files, fit=False)
    assert _widths(out) == [501, 520, 510, 509]


def test_a_catalog_without_covers_is_its_pages(tmp_path):
    for name, w in (("a.pdf", 300), ("b.pdf", 310)):
        _pdf(tmp_path / name, (w, 200), pages=2)
    out = tmp_path / "out" / "book.pdf"
    out.parent.mkdir()
    report = book.combine(out, book.catalog_files(book.scan(tmp_path)), fit=False)
    assert (report.pages, report.files) == (4, 2)
    assert _widths(out) == [300, 300, 310, 310]


def test_a_page_of_another_size_is_fitted_onto_the_catalogs_paper(tmp_path):
    _pdf(tmp_path / "cover.pdf", LETTER)
    _pdf(tmp_path / "a.pdf", A5)
    _pdf(tmp_path / "b.pdf", (420, 595))          # A5 upright
    out = tmp_path / "book.pdf"
    report = book.combine(out, [tmp_path / n for n in ("cover.pdf", "a.pdf", "b.pdf")],
                          paper_mm=A5_MM, fit=True)
    assert report.fitted == ["cover.pdf", "b.pdf"]
    pages = PdfReader(str(out)).pages
    for page in pages:
        assert float(page.mediabox.width) == pytest.approx(595.3, abs=1.0)
        assert float(page.mediabox.height) == pytest.approx(419.5, abs=1.0)
    assert "Fitted to the catalog's paper: cover.pdf, b.pdf." in report.summary()
    # off: every page keeps its own size
    book.combine(out, [tmp_path / n for n in ("cover.pdf", "a.pdf")],
                 paper_mm=A5_MM, fit=False)
    assert _widths(out) == [792, 595]


def test_the_fit_is_centered_whole_and_in_proportion(tmp_path):
    """A letter page on A5: the content's corner marks land inside the sheet,
    the same distance from both sides."""
    from pypdf.generic import DecodedStreamObject, NameObject
    w = PdfWriter()
    page = w.add_blank_page(width=LETTER[0], height=LETTER[1])
    stream = DecodedStreamObject()
    stream.set_data(b"0 0 792 612 re S")           # a rule round the whole page
    page[NameObject("/Contents")] = w._add_object(stream)
    with open(tmp_path / "wide.pdf", "wb") as f:
        w.write(f)
    out = tmp_path / "book.pdf"
    book.combine(out, [tmp_path / "wide.pdf"], paper_mm=A5_MM, fit=True)
    sheet = PdfReader(str(out)).pages[0]
    text = sheet.get_contents().get_data().decode("latin-1")
    m = re.search(r"([\d.e-]+) ([\d.e-]+) ([\d.e-]+) ([\d.e-]+) ([\d.e-]+) "
                  r"([\d.e-]+) cm", text)
    sx, shy, shx, sy, tx, ty = (float(g) for g in m.groups())
    assert abs(shx) < 1e-9 and abs(shy) < 1e-9                 # not turned
    assert sx == pytest.approx(sy)                              # in proportion
    assert sx == pytest.approx(min(595.28 / 792, 419.53 / 612), abs=1e-3)
    assert tx == pytest.approx((595.28 - 792 * sx) / 2, abs=0.5)   # centered
    assert ty == pytest.approx((419.53 - 612 * sy) / 2, abs=0.5)


def test_a_bad_file_is_named_and_left_out_and_the_rest_are_written(folder, tmp_path):
    (folder / "torn.pdf").write_bytes(b"%PDF-1.4\nnot a pdf")
    _pdf(folder / "locked.pdf", password="secret")
    out = tmp_path / "book.pdf"
    report = book.combine(out, book.catalog_files(book.scan(folder)), fit=False)
    assert not report.ok and report.pages == 5
    assert [p.split(":")[0] for p in report.problems] == ["locked.pdf", "torn.pdf"]
    assert "locked.pdf: it is locked with a password" in report.problems
    assert _widths(out) == [501, 502, 510, 520, 509]
    assert "2 files were left out:" in report.summary()


def test_nothing_readable_writes_nothing(tmp_path):
    (tmp_path / "torn.pdf").write_bytes(b"junk")
    out = tmp_path / "book.pdf"
    report = book.combine(out, [tmp_path / "torn.pdf"])
    assert report.pages == 0 and report.path is None and not out.exists()
    assert report.summary().startswith("Nothing was written")
    assert not list(tmp_path.glob("*.tmp"))


def test_a_failed_write_leaves_no_half_catalog(folder, tmp_path, monkeypatch):
    out = tmp_path / "book.pdf"
    out.write_bytes(b"the catalog as it was")
    monkeypatch.setattr(book.os, "replace",
                        lambda *_a: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(OSError):
        book.combine(out, book.catalog_files(book.scan(folder)))
    assert out.read_bytes() == b"the catalog as it was"
    assert not list(tmp_path.glob("*.tmp"))


def test_an_exported_catalog_is_marked_and_never_a_page_of_itself(folder):
    cat = book.scan(folder)
    out = folder / "Spring Collection.pdf"          # saved into its own folder
    book.combine(out, book.catalog_files(cat), fit=False, title="Spring Collection",
                 producer="GuildDraw 2.3.2")
    info = PdfReader(str(out)).metadata
    assert info[book.MARKER_KEY] == book.MARKER_VALUE
    assert info["/Title"] == "Spring Collection" and info["/Producer"] == "GuildDraw 2.3.2"
    again = book.scan(folder)
    assert [p.name for p in again.skipped] == ["Spring Collection.pdf"]
    assert [p.name for p in again.pages] == [p.name for p in cat.pages]
    # and exporting again does not grow
    book.combine(out, book.catalog_files(again), fit=False)
    assert _widths(out) == [501, 502, 510, 520, 509]


# ── a fitted page is placed whole, its patterns with it ────────────────────

def _fitted_form(sheet):
    """The one form a fitted sheet places: the page that was fitted."""
    forms = [x.get_object() for x in sheet["/Resources"]["/XObject"].values()]
    assert len(forms) == 1 and forms[0]["/Subtype"] == "/Form"
    return forms[0]


def _shaded_page(path, size=LETTER):
    """A page filled with a red-to-blue gradient as a PDF pattern, the way a
    Lens Fill gradient is written: a fill that is anchored to its page."""
    from pypdf.generic import (ArrayObject, BooleanObject, DecodedStreamObject,
                               DictionaryObject, FloatObject, NameObject,
                               NumberObject)

    def arr(*values):
        return ArrayObject(FloatObject(v) for v in values)

    def d(**items):
        return DictionaryObject({NameObject("/" + k): v for k, v in items.items()})

    w = PdfWriter()
    page = w.add_blank_page(width=size[0], height=size[1])
    blend = d(FunctionType=NumberObject(2), Domain=arr(0, 1), C0=arr(1, 0, 0),
              C1=arr(0, 0, 1), N=NumberObject(1))
    shading = d(ShadingType=NumberObject(2), ColorSpace=NameObject("/DeviceRGB"),
                Coords=arr(0, 0, size[0], 0), Function=blend,
                Extend=ArrayObject([BooleanObject(True), BooleanObject(True)]))
    pattern = d(Type=NameObject("/Pattern"), PatternType=NumberObject(2),
                Shading=shading)
    page[NameObject("/Resources")] = d(Pattern=d(P0=w._add_object(pattern)))
    stream = DecodedStreamObject()
    stream.set_data(b"/Pattern cs /P0 scn 0 0 %d %d re f" % (size[0], size[1]))
    page[NameObject("/Contents")] = w._add_object(stream)
    with open(path, "wb") as f:
        w.write(f)
    return Path(path)


def test_a_fitted_page_keeps_its_patterns_in_a_form_of_its_own(tmp_path):
    """A PDF pattern (a gradient, a tiled texture) is anchored to the page
    that owns it, not to the drawing's own scale and place. A fitted page
    is therefore placed whole, as a form: the pattern stays the form's and
    is scaled and moved with it. Merged into the sheet's own drawing it
    stayed where the sheet's corner is, and a gradient went flat or
    shifted."""
    src = _shaded_page(tmp_path / "shaded.pdf")
    out = tmp_path / "book.pdf"
    report = book.combine(out, [src], paper_mm=A5_MM, fit=True)
    assert report.ok and report.fitted == ["shaded.pdf"]
    sheet = PdfReader(str(out)).pages[0]
    assert "/Pattern" not in sheet["/Resources"]          # not the sheet's own
    form = _fitted_form(sheet)
    assert [float(v) for v in form["/BBox"]] == [0, 0, 792, 612]
    assert "/P0" in form["/Resources"]["/Pattern"]        # the page's, with the page
    assert b"/P0 scn" in form.get_data()
    drawn = sheet.get_contents().get_data().decode("ascii")
    assert re.fullmatch(r"q [\d. -]+ cm /\w+ Do Q\s*", drawn), drawn


def test_a_fitted_gradient_and_a_fitted_texture_print_as_the_page_showed_them(tmp_path):
    """A real page, drawn by Qt as a design's page is: a gradient across its
    upper half and a tiled texture across its lower. Fitted onto A5 and read
    back as a picture, every point shows the color the page showed there."""
    pytest.importorskip("PySide6.QtPdf")
    from PySide6.QtCore import QMarginsF, QRectF, QSize
    from PySide6.QtGui import (QBrush, QColor, QImage, QLinearGradient,
                               QPageLayout, QPageSize, QPainter, QPdfWriter)
    from PySide6.QtPdf import QPdfDocument

    src = tmp_path / "letter.pdf"
    wr = QPdfWriter(str(src))
    wr.setPageSize(QPageSize(QPageSize.PageSizeId.Letter))
    wr.setPageOrientation(QPageLayout.Orientation.Landscape)
    wr.setPageMargins(QMarginsF(0, 0, 0, 0))
    wr.setResolution(600)
    p = QPainter(wr)
    w, h = wr.width(), wr.height()
    blend = QLinearGradient(0, 0, w, 0)
    blend.setColorAt(0, QColor("#ff0000"))
    blend.setColorAt(1, QColor("#0000ff"))
    p.fillRect(QRectF(0, 0, w, h / 2), QBrush(blend))
    tile = QImage(2, 1, QImage.Format.Format_RGB32)        # green beside black
    tile.setPixelColor(0, 0, QColor("#00ff00"))
    tile.setPixelColor(1, 0, QColor("#000000"))
    p.fillRect(QRectF(0, h / 2, w, h / 2), QBrush(tile.scaled(w // 4, 8)))
    p.end()

    out = tmp_path / "book.pdf"
    assert book.combine(out, [src], paper_mm=A5_MM, fit=True).fitted == ["letter.pdf"]

    def picture(path):
        doc = QPdfDocument()
        doc.load(str(path))
        size = doc.pagePointSize(0)
        return doc.render(0, QSize(round(size.width()), round(size.height())))

    page, sheet = picture(src), picture(out)
    assert (page.width(), sheet.width()) == (792, 595)
    scale = min(sheet.width() / page.width(), sheet.height() / page.height())
    left = (sheet.width() - page.width() * scale) / 2.0
    top = (sheet.height() - page.height() * scale) / 2.0
    # the middle of each half tile across, and of each band down
    for fx in (0.0625 + 0.125 * k for k in range(8)):
        for fy in (0.25, 0.75):
            was = page.pixelColor(int(fx * page.width()), int(fy * page.height()))
            now = sheet.pixelColor(int(left + fx * page.width() * scale),
                                   int(top + fy * page.height() * scale))
            assert (abs(was.red() - now.red()) <= 12
                    and abs(was.green() - now.green()) <= 12
                    and abs(was.blue() - now.blue()) <= 12), (
                fx, fy, was.name(), now.name())


def _linked_page(path, size=LETTER, in_line=False):
    """A page with a web link over a rectangle, and a reader's comment: each
    an object of its own, as most programs write them, or written *in_line*
    in the page's list."""
    from pypdf.generic import (ArrayObject, DictionaryObject, FloatObject,
                               NameObject, TextStringObject)

    def d(**items):
        return DictionaryObject({NameObject("/" + k): v for k, v in items.items()})

    w = PdfWriter()
    page = w.add_blank_page(width=size[0], height=size[1])
    link = d(Type=NameObject("/Annot"), Subtype=NameObject("/Link"),
             Rect=ArrayObject(FloatObject(v) for v in (100, 50, 300, 80)),
             A=d(S=NameObject("/URI"), URI=TextStringObject("https://example.com/")))
    note = d(Type=NameObject("/Annot"), Subtype=NameObject("/Text"),
             Rect=ArrayObject(FloatObject(v) for v in (10, 10, 30, 30)),
             Contents=TextStringObject("a reader's comment"))
    page[NameObject("/Annots")] = ArrayObject(
        [link, note] if in_line else [w._add_object(link), w._add_object(note)])
    with open(path, "wb") as f:
        w.write(f)
    return Path(path)


@pytest.mark.parametrize("in_line", [False, True])
def test_a_fitted_page_keeps_its_web_links_where_they_were(tmp_path, in_line):
    """The web address on a cover made elsewhere still answers a click after
    the cover is fitted: the link is carried and moved with the page. Other
    annotations (a reader's comments, form fields) are not part of a printed
    page and are left behind, knowingly."""
    src = _linked_page(tmp_path / "cover.pdf", in_line=in_line)
    out = tmp_path / "book.pdf"
    assert book.combine(out, [src], paper_mm=A5_MM, fit=True).ok
    sheet = PdfReader(str(out)).pages[0]
    annots = [a.get_object() for a in sheet["/Annots"]]
    assert [a["/Subtype"] for a in annots] == ["/Link"]
    assert annots[0]["/A"]["/URI"] == "https://example.com/"
    scale = min(595.28 / 792, 419.53 / 612)
    left = (595.28 - 792 * scale) / 2
    assert [float(v) for v in annots[0]["/Rect"]] == pytest.approx(
        [left + 100 * scale, 50 * scale, left + 300 * scale, 80 * scale], abs=0.05)
    # unfitted, a page is added as it is, every annotation with it
    book.combine(out, [src], fit=False)
    assert len(PdfReader(str(out)).pages[0]["/Annots"]) == 2


# ── the promise to IT ──────────────────────────────────────────────────────

_CONNECTS = re.compile(
    r"^\s*(?:import|from)\s+(socket|ssl|urllib\.request|urllib3|http\.client|"
    r"http\.server|requests|httpx|aiohttp|ftplib|smtplib|poplib|imaplib|"
    r"telnetlib|xmlrpc|webbrowser)\b", re.MULTILINE)


def test_the_pdf_library_cannot_connect():
    """pypdf ships in the bundle (2.3.2). GuildDraw promises a practice's IT
    that nothing in it connects; that holds for what it carries. No module of
    pypdf imports one that opens a connection, and importing the parts the
    catalog uses loads none."""
    import pypdf
    found = []
    for path in sorted(Path(pypdf.__file__).parent.rglob("*.py")):
        for match in _CONNECTS.finditer(path.read_text(encoding="utf-8")):
            found.append(f"{path.name}: {match.group(0).strip()}")
    assert not found, found
    code = ("import sys\n"
            "from pypdf import PdfReader, PdfWriter, Transformation\n"
            "bad = [m for m in ('socket', '_socket', 'ssl', '_ssl', 'http.client',\n"
            "                   'urllib.request') if m in sys.modules]\n"
            "print(','.join(bad))\n")
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True,
                         text=True, timeout=120, check=True)
    assert out.stdout.strip() == "", out.stdout


def test_a_turned_page_with_content_is_fitted_as_it_is_shown(tmp_path):
    """pypdf will not rewrite a page that belongs to a reader, so the turn is
    drawn into the placement: this failed on every real page until it was."""
    from pypdf.generic import DecodedStreamObject, NameObject
    w = PdfWriter()
    page = w.add_blank_page(width=420, height=595)            # upright A5
    stream = DecodedStreamObject()
    stream.set_data(b"10 10 100 50 re f")
    page[NameObject("/Contents")] = w._add_object(stream)
    page.rotate(90)                                           # shown landscape
    with open(tmp_path / "turned.pdf", "wb") as f:
        w.write(f)
    out = tmp_path / "book.pdf"
    report = book.combine(out, [tmp_path / "turned.pdf"], paper_mm=(215.9, 139.7))
    assert report.ok and report.fitted == ["turned.pdf"]
    sheet = PdfReader(str(out)).pages[0]
    assert round(float(sheet.mediabox.width)) == 612
    assert not sheet.get("/Rotate")
    drawn = sheet.get_contents().get_data()
    assert b"10 10 100 50 re" in _fitted_form(sheet).get_data()   # the drawing came along
    a, b, c, d, tx, ty = (float(g) for g in re.search(
        rb"([\d.e-]+) ([\d.e-]+) ([\d.e-]+) ([\d.e-]+) ([\d.e-]+) ([\d.e-]+) cm",
        drawn).groups())
    scale = min(612 / 595, 396 / 420)
    assert abs(a) < 1e-9 and abs(d) < 1e-9                    # a quarter turn
    assert (b, c) == pytest.approx((-scale, scale), abs=1e-6)  # clockwise, as shown
    assert (tx, ty) == pytest.approx(((612 - 595 * scale) / 2, 396.0), abs=0.01)
    # shown landscape and the same paper: not fitted at all
    report = book.combine(out, [tmp_path / "turned.pdf"], paper_mm=A5_MM)
    assert report.fitted == []


def _jbig2_page(path):
    """A page whose content stream claims JBIG2 compression: the one kind of
    stream pypdf would hand to another program."""
    from pypdf.generic import DecodedStreamObject, NameObject
    w = PdfWriter()
    page = w.add_blank_page(width=LETTER[0], height=LETTER[1])
    stream = DecodedStreamObject()
    stream.set_data(b"\x00\x01\x02\x03")
    stream[NameObject("/Filter")] = NameObject("/JBIG2Decode")
    page[NameObject("/Contents")] = w._add_object(stream)
    with open(path, "wb") as f:
        w.write(f)
    return Path(path)


def test_the_pdf_library_starts_no_other_program(tmp_path, monkeypatch):
    """GuildDraw starts no process (docs/IT-NOTES.md). pypdf can hand a JBIG2
    stream to a `jbig2dec` program where the computer has one; the catalog
    runs pypdf told that there is none, so even on such a computer the stream
    is an error, its file is named and left out, and nothing is started."""
    import pypdf
    from pypdf import filters

    started = []

    def run(cmd, *_a, **_k):
        started.append(cmd)
        raise AssertionError("a program was started")
    monkeypatch.setattr(filters.subprocess, "run", run)
    bad = _jbig2_page(tmp_path / "scan.pdf")
    good = _pdf(tmp_path / "a.pdf", (300, 200))

    # A computer that has the program: pypdf by itself reaches for it...
    with pypdf.apply_configuration(jbig2dec_binary="/usr/bin/jbig2dec"):
        with pytest.raises(AssertionError):
            PdfReader(str(bad)).pages[0].get_contents().get_data()
        assert len(started) == 1
        # ...and through the catalog it does not, though the page is fitted
        # (which reads its content) and listed.
        assert book.read_pdf(bad).ok                       # counted, not decoded
        out = tmp_path / "book.pdf"
        report = book.combine(out, [good, bad], paper_mm=A5_MM, fit=True)
    assert len(started) == 1
    assert report.files == 1 and report.pages == 1
    assert [p.split(":")[0] for p in report.problems] == ["scan.pdf"]
    assert len(PdfReader(str(out)).pages) == 1
    # the setting is the catalog's own and is put back after it
    assert pypdf.get_configuration().jbig2dec_binary == \
        pypdf.Configuration().jbig2dec_binary


def test_a_file_that_fails_halfway_leaves_none_of_its_pages(tmp_path):
    """Its first page is good and its second cannot be fitted: the catalog
    gets neither, not a file cut short."""
    from pypdf.generic import DecodedStreamObject, NameObject
    w = PdfWriter()
    w.add_blank_page(width=LETTER[0], height=LETTER[1])
    page = w.add_blank_page(width=LETTER[0], height=LETTER[1])
    stream = DecodedStreamObject()
    stream.set_data(b"\x00\x01")
    stream[NameObject("/Filter")] = NameObject("/JBIG2Decode")
    page[NameObject("/Contents")] = w._add_object(stream)
    with open(tmp_path / "two.pdf", "wb") as f:
        w.write(f)
    good = _pdf(tmp_path / "a.pdf", (300, 200))
    out = tmp_path / "book.pdf"
    report = book.combine(out, [tmp_path / "two.pdf", good], paper_mm=A5_MM)
    assert (report.files, report.pages) == (1, 1)
    assert report.problems and report.problems[0].startswith("two.pdf:")
    assert len(PdfReader(str(out)).pages) == 1


def test_the_one_place_the_pdf_library_can_start_a_program_is_the_one_switched_off():
    """If a later pypdf starts a process anywhere else, this says so before a
    build does."""
    import pypdf
    users = sorted(
        path.name for path in Path(pypdf.__file__).parent.rglob("*.py")
        if re.search(r"^\s*(?:import|from)\s+(subprocess|multiprocessing|ctypes)\b"
                     r"|os\.(system|popen|exec\w*|spawn\w*|startfile)\(",
                     path.read_text(encoding="utf-8"), re.MULTILINE))
    assert users == ["filters.py"]
    text = (Path(pypdf.__file__).parent / "filters.py").read_text(encoding="utf-8")
    assert text.count("subprocess.run(") == 2              # decode, and its version probe
    assert "configuration.jbig2dec_binary is None" in text  # the switch we set


# ── the sweep's smaller findings (2026-12-06) ──────────────────────────────

def test_a_name_with_a_superscript_or_a_circled_digit_sorts():
    """`str.isdigit` says yes to "²" and "①", which `int` refuses: one such
    name stopped File ▸ Catalog… from opening. Only a decimal digit is a
    number; any other is a letter."""
    names = ["1²2.pdf", "3①4.pdf", "2.pdf", "10.pdf", "٣ Arabic.pdf"]
    got = sorted(names, key=book.natural_key)
    assert got[:3] == ["1²2.pdf", "2.pdf", "٣ Arabic.pdf"]   # 1, 2, 3 (Arabic-Indic)
    assert set(got) == set(names)


def _info_not_a_dictionary(path):
    from pypdf.generic import ArrayObject, NumberObject
    w = PdfWriter()
    w.add_blank_page(width=A5[0], height=A5[1])
    w._info_obj = w._add_object(ArrayObject([NumberObject(1)]))
    with open(path, "wb") as f:
        w.write(f)
    return Path(path)


def test_a_page_whose_document_information_is_damaged_is_a_page(tmp_path):
    """The mark is read on its own: a PDF whose document information is not a
    dictionary was listed as one that cannot be read, and bound all the
    same, since the export never reads the mark."""
    path = _info_not_a_dictionary(tmp_path / "odd.pdf")
    pdf = book.read_pdf(path)
    assert pdf.ok and pdf.pages == 1 and not pdf.combined
    report = book.combine(tmp_path / "book.pdf", [path])
    assert report.ok and report.pages == 1


def _aes_page(path):
    """A page under AES encryption with an empty user password, the kind a
    PDF printer writes when asked to protect a file: pypdf needs a
    cryptography library for it, which GuildDraw does not ship. Written by
    hand from an RC4 file, the password check being the same."""
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, NumberObject
    w = PdfWriter()
    page = w.add_blank_page(width=A5[0], height=A5[1])
    drawing = DecodedStreamObject()
    drawing.set_data(b"0 0 m 100 100 l S\n")
    page[NameObject("/Contents")] = w._add_object(drawing)
    w.encrypt(user_password="", owner_password="owner", algorithm="RC4-128")
    e = w._encrypt_entry
    e[NameObject("/V")] = NumberObject(4)
    e[NameObject("/R")] = NumberObject(4)
    e[NameObject("/CF")] = DictionaryObject({NameObject("/StdCF"): DictionaryObject({
        NameObject("/CFM"): NameObject("/AESV2"), NameObject("/Length"): NumberObject(16),
        NameObject("/AuthEvent"): NameObject("/DocOpen")})})
    e[NameObject("/StmF")] = NameObject("/StdCF")
    e[NameObject("/StrF")] = NameObject("/StdCF")
    with open(path, "wb") as f:
        w.write(f)
    return Path(path)


def test_a_protected_pdf_is_named_as_protected_not_with_a_developers_message(tmp_path):
    pytest.importorskip("pypdf")
    try:
        import cryptography  # noqa: F401
        pytest.skip("this computer reads AES; the frozen build does not")
    except ImportError:
        pass
    path = _aes_page(tmp_path / "locked.pdf")
    pdf = book.read_pdf(path)
    assert not pdf.ok
    assert "protect" in pdf.problem and "cryptography" not in pdf.problem
    report = book.combine(tmp_path / "book.pdf", [path, _pdf(tmp_path / "a.pdf")])
    assert report.pages == 1
    assert len(report.problems) == 1
    assert "protect" in report.problems[0] and "cryptography" not in report.problems[0]


def _page_with_image(path, nbytes, filt="/DCTDecode"):
    """A page carrying one image of *nbytes* (random, as a photo is)."""
    import os as _os
    from pypdf.generic import DictionaryObject, NameObject, NumberObject, StreamObject
    w = PdfWriter()
    page = w.add_blank_page(width=A5[0], height=A5[1])
    img = StreamObject()
    img._data = _os.urandom(nbytes)
    for key, value in (("/Type", NameObject("/XObject")), ("/Subtype", NameObject("/Image")),
                       ("/Width", NumberObject(100)), ("/Height", NumberObject(100)),
                       ("/ColorSpace", NameObject("/DeviceGray")),
                       ("/BitsPerComponent", NumberObject(1)), ("/Filter", NameObject(filt))):
        img[NameObject(key)] = value
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/XObject"): DictionaryObject(
        {NameObject("/Im0"): w._add_object(img)})})
    with open(path, "wb") as f:
        w.write(f)
    return Path(path)


def test_reading_the_folder_does_not_read_each_pdf_whole(tmp_path):
    """The window reads the folder at every refresh, and pypdf given a path
    reads the whole file into memory first: ten 40 MB pages held 1.2 GB.
    Given an open file, it reads what it asks for: the page count, the
    first page's box, the mark."""
    import tracemalloc
    path = _page_with_image(tmp_path / "photo.pdf", 8_000_000)
    tracemalloc.start()
    try:
        pdf = book.read_pdf(path)
        _now, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert pdf.ok and pdf.pages == 1
    assert peak < 2_000_000, f"{peak / 1e6:.1f} MB held to read an 8 MB file"


def test_a_file_the_folder_lists_as_fine_is_bound(tmp_path):
    """pypdf refuses a stream it is told is longer than 75 MB, and the
    folder's reading never opens one: a photo cover of 150 MB was listed as
    fine and then refused at export. A stream can be as long as its file,
    and no longer; that is the limit the catalog sets. Shown here at a
    smaller scale, with pypdf's own limit taken down to 1 MB."""
    import pypdf
    path = _page_with_image(tmp_path / "photo.pdf", 3_000_000)
    with pypdf.apply_configuration(maximum_declared_stream_length=1_000_000):
        assert book.read_pdf(path).ok
        for paper in ((300.0, 200.0), None):
            report = book.combine(tmp_path / "book.pdf", [path], paper_mm=paper)
            assert report.ok, report.problems
        # a stream that says it is longer than its whole file is damage
        assert pypdf.get_configuration().maximum_declared_stream_length == 1_000_000


def test_a_jbig2_image_is_bound_untouched_and_nothing_is_started(tmp_path, monkeypatch):
    """What the IT notes say of JBIG2: image data is copied, never decoded,
    so a scanned page is bound as it is, fitted or not; only a fitted page's
    drawing is decoded, and that is the stream the switch covers."""
    from pypdf import filters
    started = []
    monkeypatch.setattr(filters.subprocess, "run",
                        lambda cmd, *_a, **_k: started.append(cmd))
    path = _page_with_image(tmp_path / "scan.pdf", 2000, filt="/JBIG2Decode")
    for paper in (None, (300.0, 200.0)):
        out = tmp_path / "book.pdf"
        report = book.combine(out, [path], paper_mm=paper, fit=paper is not None)
        assert report.ok, report.problems
        bound = PdfReader(str(out)).pages[0]
        xobjects = bound["/Resources"]["/XObject"]
        if paper is not None:                       # inside the fitted form
            xobjects = xobjects["/Fit0"]["/Resources"]["/XObject"]
        assert xobjects["/Im0"].get_object()._data == \
            PdfReader(str(path)).pages[0]["/Resources"]["/XObject"]["/Im0"].get_object()._data
    assert started == []


def test_a_second_cover_under_another_case_is_named_not_silently_unused(tmp_path):
    """On a disk that tells case apart, cover.pdf and Cover.PDF can both be
    there; one was bound and the other ignored without a word, and which one
    depended on the order the system listed them. The lower-case name is the
    cover; the other is listed as not used."""
    _pdf(tmp_path / "Cover.PDF", (700, 400))
    _pdf(tmp_path / "cover.pdf", (501, 400))
    _pdf(tmp_path / "a.pdf")
    try:
        names = {p.name for p in tmp_path.iterdir()}
    except OSError:
        names = set()
    if not {"Cover.PDF", "cover.pdf"} <= names:
        pytest.skip("this disk does not tell case apart")
    cat = book.scan(tmp_path)
    assert cat.cover.name == "cover.pdf"
    assert [p.name for p in cat.unused] == ["Cover.PDF"]
    assert [p.name for p in cat.pages] == ["a.pdf"]
