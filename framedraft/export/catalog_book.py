"""The catalog as a folder of PDFs, and the one PDF made from it (2.3.2).

*File ▸ Catalog…* points at a folder. Every PDF in it is a page of the
catalog, in the order of their names unless the maker drags them into
another; ``cover.pdf`` and ``back.pdf`` are the covers, the maker's own or
the ones GuildDraw draws (``catalog_cover``). *Export Catalog…* writes one
PDF: the cover, the pages, the back.

This module is the part without a window, and without Qt: what the folder
holds (:func:`scan`), the order the pages go in (:func:`arrange`) and the
combining (:func:`combine`), which is ``pypdf``'s work. Three rules it keeps:

* The covers are never pages. ``cover.pdf`` and ``back.pdf`` are matched
  without regard to case, and go first and last whatever the list says.
* A catalog is never a page of itself. An exported catalog carries a mark in
  its document information (``/GuildCatalog``); a PDF with the mark, saved
  into the folder or left there, is listed as skipped and not combined.
* One bad file never stops the export. A PDF that cannot be read is named in
  the report and left out; the rest are written.

A page whose size differs from the catalog's paper is fitted onto it,
centered, its proportions kept, when *fit* is on (it is by default): a
cover drawn on letter paper then sits on an A5 catalog as a whole page
instead of making the booklet change size under the reader's hand.

**pypdf starts no other program here.** It can hand a JBIG2-compressed
stream to a `jbig2dec` program when the computer has one, the only place it
starts a process; GuildDraw promises a practice's IT that it starts none
(docs/IT-NOTES.md). Every use of pypdf in this module runs inside
:func:`_pdf_library`, which tells it there is no such program: a JBIG2
stream that had to be decoded would be an error, and its file reported as
one that cannot be read. None has to be: a page's images are copied as they
are, a scanned JBIG2 page's included, and only its drawing instructions are
decoded, which JBIG2 never compresses. `tests/test_catalog_book.py` holds
that, and that pypdf imports nothing that connects to a network.
"""
from __future__ import annotations

import os
import re
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

COVER_NAME = "cover.pdf"
BACK_NAME = "back.pdf"

#: The mark an exported catalog carries in its document information.
MARKER_KEY = "/GuildCatalog"
MARKER_VALUE = "combined"

_PT_PER_MM = 72.0 / 25.4
#: Two page sizes this close are the same paper (Qt rounds A5 to whole points).
_SAME_PT = 2.0


@contextmanager
def _pdf_library():
    """pypdf, set to start no other program (see the module docstring):
    ``with _pdf_library() as pypdf: ...``"""
    import pypdf

    with pypdf.apply_configuration(jbig2dec_binary=None):
        yield pypdf


@contextmanager
def _reading(pypdf, path):
    """*path* open for pypdf, through a file handle: pypdf given a path reads
    the whole file into memory first, and the window reads the folder at
    every refresh (ten 40 MB pages held 1.2 GB). Through the handle it reads
    what it is asked for. The stream limit is raised to the file's size: a
    stream can be as long as its file and no longer, and pypdf's own limit
    (75 MB) refused at export a photo the folder had listed as fine.
    ``with _reading(pypdf, path) as reader: ...``"""
    with open(path, "rb") as fh:
        limit = max(pypdf.get_configuration().maximum_declared_stream_length,
                    os.fstat(fh.fileno()).st_size)
        with pypdf.apply_configuration(maximum_declared_stream_length=limit):
            yield pypdf.PdfReader(fh, strict=False)


#: What a file whose encryption pypdf cannot undo is called (AES needs a
#: cryptography library, which GuildDraw does not ship).
_PROTECTED = ("it is protected by encryption that GuildDraw cannot open; "
              "save a copy without protection")


def _unlock(reader) -> None:
    """Open an encrypted PDF with the empty password, as a reader does, or
    say why it cannot be: a password, or a kind of encryption pypdf cannot
    undo here. A file opened so is tried once on its first page's drawing,
    the first stream the export would need, so a file the folder lists as
    fine is not refused at export."""
    from pypdf.errors import DependencyError
    if not reader.is_encrypted:
        return
    try:
        if not reader.decrypt(""):
            raise ValueError("it is locked with a password")
        if reader.pages:
            contents = reader.pages[0].get_contents()
            if contents is not None:
                contents.get_data()
    except DependencyError:
        raise ValueError(_PROTECTED) from None


# ── what the folder holds ──────────────────────────────────────────────────

@dataclass
class PdfFile:
    """One PDF of the folder, as far as it could be read."""
    path: Path
    pages: int = 0                      # 0 when it could not be read
    size_mm: tuple | None = None        # the first page, (width, height), as shown
    problem: str = ""                   # why it cannot be used, or ""
    combined: bool = False              # an exported catalog (carries the mark)

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def ok(self) -> bool:
        return not self.problem and self.pages > 0


@dataclass
class CatalogFolder:
    folder: Path
    cover: PdfFile | None = None
    back: PdfFile | None = None
    pages: list = field(default_factory=list)       # PdfFile, in natural order
    skipped: list = field(default_factory=list)     # PdfFile: exported catalogs
    # PdfFile: a second cover or back under another case (Cover.PDF beside
    # cover.pdf, on a disk that tells them apart), not bound
    unused: list = field(default_factory=list)

    def page(self, name: str) -> PdfFile | None:
        return next((p for p in self.pages if p.name == name), None)


def natural_key(name: str) -> list:
    """Sort key that reads the numbers in a name as numbers and ignores
    case: "2 Brigid" before "10 Aaron", "peter" beside "Peter"."""
    # isdecimal, not isdigit: "²" and "①" are digits to isdigit and not to
    # int, and one such name stopped the Catalog window from opening. A
    # decimal digit of any script is a number (r"\d" matches the same).
    return [(0, int(part)) if part.isdecimal() else (1, part.casefold())
            for part in re.split(r"(\d+)", name) if part]


def _shown_size_pt(page) -> tuple[float, float]:
    """A page's visible size in points, as a reader shows it: the crop box,
    turned by the page's rotation."""
    box = page.cropbox
    w, h = float(box.width), float(box.height)
    if int(page.get("/Rotate", 0) or 0) % 180:
        w, h = h, w
    return w, h


def read_pdf(path) -> PdfFile:
    """What one PDF holds: its page count, its first page's size, whether it
    is an exported catalog; or the reason it cannot be read."""
    out = PdfFile(Path(path))
    try:
        with _pdf_library() as pypdf, _reading(pypdf, path) as reader:
            _unlock(reader)
            out.pages = len(reader.pages)
            if out.pages == 0:
                out.problem = "it has no pages"
                return out
            w, h = _shown_size_pt(reader.pages[0])
            out.size_mm = (w / _PT_PER_MM, h / _PT_PER_MM)
            out.combined = _marked(reader)
    except Exception as exc:                       # noqa: BLE001 — any damage
        out.pages = 0
        out.problem = _reason(exc)
    return out


def _marked(reader) -> bool:
    """Whether the PDF carries the exported catalog's mark. Read on its own:
    a document information that is not a dictionary is damage the export
    never reads, and it made a page that binds well listed as one that
    cannot be read."""
    try:
        info = reader.metadata or {}
        return str(info.get(MARKER_KEY, "")) == MARKER_VALUE
    except Exception:                               # noqa: BLE001 — damage
        return False


def _reason(exc: Exception) -> str:
    if str(exc).startswith("it "):                  # a reason of our own
        return str(exc)
    text = str(exc).strip().splitlines()[0] if str(exc).strip() else ""
    return ("it could not be read as a PDF"
            + (f" ({text[:80]})" if text else ""))


def same_file(a, b) -> bool:
    """Whether two paths name one file on disk, however each is spelled:
    through a link, in another case on a disk that ignores case, in another
    Unicode form on a Mac. A path that is not there yet names no file that
    could be written over; it is compared by its spelling."""
    try:
        return os.path.samefile(a, b)
    except OSError:
        return (os.path.normcase(os.path.abspath(a))
                == os.path.normcase(os.path.abspath(b)))


def folder_key(folder) -> str:
    """The key a folder's own settings are kept under in the preferences
    (the order of its pages, those left out, where its catalog was last
    exported): the folder's full path, normalized, so the same folder
    spelled two ways is one key, and on Windows in one case."""
    return os.path.normcase(os.path.normpath(os.path.abspath(str(folder))))


def folder_stamp(folder) -> tuple:
    """What a glance at the folder tells without reading a PDF: each one's
    name, size and time. Two glances with the same stamp hold the same
    catalog, so the window reads the folder again only when this changes."""
    out = []
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if (entry.name.startswith(".")
                        or not entry.name.lower().endswith(".pdf")):
                    continue
                try:
                    if entry.is_file():
                        st = entry.stat()
                        out.append((entry.name, st.st_size, st.st_mtime_ns))
                except OSError:
                    continue
    except OSError:
        return ()
    return tuple(sorted(out))


def scan(folder) -> CatalogFolder:
    """The catalog a folder holds: its covers, its pages in natural order,
    and the exported catalogs found there, which are not pages. Subfolders
    are not searched. A folder that is not there holds nothing."""
    folder = Path(folder)
    out = CatalogFolder(folder)
    try:
        files = [p for p in folder.iterdir()
                 if p.is_file() and p.suffix.lower() == ".pdf"
                 and not p.name.startswith(".")]
    except OSError:
        return out
    # the lower-case name first, then by plain sort: which of cover.pdf and
    # Cover.PDF is the cover must not hang on the order the system lists them
    for path in sorted(files, key=lambda p: (natural_key(p.name),
                                             p.name != p.name.lower(), p.name)):
        lower = path.name.lower()
        if lower in (COVER_NAME, BACK_NAME):
            kind = "cover" if lower == COVER_NAME else "back"
            if getattr(out, kind) is None:
                setattr(out, kind, read_pdf(path))
            else:
                out.unused.append(PdfFile(path))
            continue
        pdf = read_pdf(path)
        (out.skipped if pdf.combined else out.pages).append(pdf)
    return out


def arrange(names, order=()) -> list[str]:
    """The pages' order: *names* as the folder holds them, in the order the
    maker left them (*order*, from the preferences). A name the order does
    not know is a new file. While the remembered order is still the natural
    one, new files slot in where their names put them; once the maker has
    dragged pages about, new files join at the end, in natural order, so a
    hand-made sequence is never disturbed. Names the folder no longer holds
    are dropped."""
    names = list(names)
    present = set(names)
    known = [n for n in dict.fromkeys(order) if n in present]
    new = sorted((n for n in names if n not in set(known)), key=natural_key)
    if known == sorted(known, key=natural_key):
        return sorted(names, key=natural_key)
    return known + new


def size_label(size_mm) -> str:
    """"A5", "Half Letter", "Letter", "A4", or the millimeters, with the
    orientation when it is not landscape (the catalog's own)."""
    if not size_mm:
        return ""
    w, h = size_mm
    long, short = max(w, h), min(w, h)
    for label, (a, b) in (("A5", (210.0, 148.0)), ("Half Letter", (215.9, 139.7)),
                          ("A4", (297.0, 210.0)), ("Letter", (279.4, 215.9)),
                          ("A3", (420.0, 297.0)), ("Legal", (355.6, 215.9))):
        if abs(long - a) <= 1.0 and abs(short - b) <= 1.0:
            return label if w >= h else f"{label}, portrait"
    return f"{w:.0f} × {h:.0f} mm"


# ── the combining ──────────────────────────────────────────────────────────

@dataclass
class CombineReport:
    path: Path | None = None
    pages: int = 0                                  # pages written
    files: int = 0                                  # files that went in
    fitted: list = field(default_factory=list)      # names fitted to the paper
    problems: list = field(default_factory=list)    # "name: reason", left out

    @property
    def ok(self) -> bool:
        return self.pages > 0 and not self.problems

    def summary(self, limit: int | None = None) -> str:
        """What the export did, in a few lines. *limit*, when given, is how
        many of the files fitted and of those left out are named; the rest
        are counted ("and 195 more"), so a long report does not make the
        window that shows it thousands of pixels tall."""
        def n(k, one, many):
            return f"{k} {one if k == 1 else many}"

        def first(names):
            if limit is None or len(names) <= limit:
                return list(names), 0
            return list(names[:limit]), len(names) - limit
        if not self.pages:
            head = "Nothing was written: no page could be read."
        else:
            head = (f"{n(self.pages, 'page', 'pages')} from "
                    f"{n(self.files, 'file', 'files')} written to {self.path}.")
        lines = [head]
        if self.fitted:
            shown, more = first(self.fitted)
            lines.append("Fitted to the catalog's paper: " + ", ".join(shown)
                         + (f" and {more} more." if more else "."))
        if self.problems:
            lines.append(n(len(self.problems), "file was", "files were")
                         + " left out:")
            shown, more = first(self.problems)
            lines += ["  - " + p for p in shown]
            if more:
                lines.append(f"  - and {more} more")
        return "\n".join(lines)


def _number(value: float) -> str:
    """A number as a PDF content stream takes it: no exponent, no "-0"."""
    text = f"{value:.8f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


#: The name a fitted sheet gives the one form it places.
_FORM_NAME = "/Fit0"


def _copied_into(writer, obj):
    """*obj* copied into *writer*: the copy's reference there when it has one
    (an object the file kept apart), else the copy itself. pypdf gives a
    dictionary written in line no reference at all, not an empty one, so the
    attribute is asked for with a default."""
    copy = obj.get_object().clone(writer)
    return getattr(copy, "indirect_reference", None) or copy


def _fit_onto(writer, page, paper_pt) -> None:
    """Add *page* to *writer* on a sheet of *paper_pt*, centered, scaled to
    fit whole, its proportions kept. The page's own turn (``/Rotate``) is
    drawn into the placement, so the sheet shows it as a reader does; the
    page itself is left as it was read.

    The page is placed as a form (a Form XObject): its drawing and its
    resources whole, in a box the size of its crop box, drawn once by the
    sheet through the placement. A PDF pattern (a gradient, a tiled texture)
    is anchored to the page or the form that owns it, never to the scale in
    force where it is used; a page merged into the sheet's own drawing kept
    its patterns where the sheet's corner is, so a Lens Fill gradient shifted
    or went flat and a swatch's tiles kept their old size. Inside a form they
    move and scale with it. It is also the cheaper way: the drawing is copied,
    not parsed.

    Web links (a link annotation whose action is an address) are carried and
    moved with the page, so the address on a cover made elsewhere still
    answers a click. Every other annotation of a fitted page is left behind,
    knowingly: comments, form fields and links into the page's own file are
    not part of a printed sheet, and an unfitted page keeps all of its own."""
    from pypdf import Transformation
    from pypdf.generic import (ArrayObject, DecodedStreamObject,
                               DictionaryObject, FloatObject, NameObject,
                               NumberObject)

    box = page.cropbox
    w, h = float(box.width), float(box.height)
    left, bottom = float(box.left), float(box.bottom)
    turn = int(page.get("/Rotate", 0) or 0) % 360
    move = Transformation().translate(-left, -bottom)
    if turn == 90:                                  # shown turned clockwise
        move = move.rotate(-90).translate(0, w)
    elif turn == 180:
        move = move.rotate(180).translate(w, h)
    elif turn == 270:
        move = move.rotate(90).translate(h, 0)
    shown_w, shown_h = (h, w) if turn in (90, 270) else (w, h)
    pw, ph = paper_pt
    s = min(pw / shown_w, ph / shown_h)
    move = move.scale(s, s).translate((pw - shown_w * s) / 2.0,
                                      (ph - shown_h * s) / 2.0)

    drawing = page.get_contents()
    form = DecodedStreamObject()
    form.set_data(drawing.get_data() if drawing is not None else b"")
    form[NameObject("/Type")] = NameObject("/XObject")
    form[NameObject("/Subtype")] = NameObject("/Form")
    form[NameObject("/FormType")] = NumberObject(1)
    form[NameObject("/BBox")] = ArrayObject(
        FloatObject(v) for v in (left, bottom, left + w, bottom + h))
    resources = page.get("/Resources")
    form[NameObject("/Resources")] = (
        _copied_into(writer, resources) if resources is not None
        else DictionaryObject())
    group = page.get("/Group")                      # the page's own blending
    if group is not None:
        form[NameObject("/Group")] = _copied_into(writer, group)
    form_ref = writer._add_object(form.flate_encode())

    sheet = writer.add_blank_page(width=pw, height=ph)
    sheet[NameObject("/Resources")] = DictionaryObject({
        NameObject("/XObject"): DictionaryObject({NameObject(_FORM_NAME): form_ref})})
    draw = DecodedStreamObject()
    draw.set_data(("q " + " ".join(_number(v) for v in move.ctm)
                   + f" cm {_FORM_NAME} Do Q\n").encode("ascii"))
    sheet[NameObject("/Contents")] = writer._add_object(draw)

    links = ArrayObject()
    for annot in _web_links(page):
        try:
            link = annot.clone(writer, force_duplicate=True,
                               ignore_fields=("/P", "/StructParent", "/Parent"))
            r = [float(v) for v in annot["/Rect"]]
            corners = [move.apply_on(pt, True) for pt in
                       ((r[0], r[1]), (r[2], r[1]), (r[0], r[3]), (r[2], r[3]))]
            xs, ys = [c[0] for c in corners], [c[1] for c in corners]
            link[NameObject("/Rect")] = ArrayObject(
                FloatObject(v) for v in (min(xs), min(ys), max(xs), max(ys)))
            if "/QuadPoints" in annot:
                q = [float(v) for v in annot["/QuadPoints"]]
                link[NameObject("/QuadPoints")] = ArrayObject(
                    FloatObject(v) for i in range(0, len(q) - 1, 2)
                    for v in move.apply_on((q[i], q[i + 1]), True))
            link[NameObject("/P")] = sheet.indirect_reference
            links.append(getattr(link, "indirect_reference", None)
                         or writer._add_object(link))
        except Exception:                           # noqa: BLE001 — a damaged
            continue                                # link is not worth a page
    if links:
        sheet[NameObject("/Annots")] = links


def _web_links(page) -> list:
    """The page's link annotations that open an address."""
    try:
        annots = page.get("/Annots")
        annots = annots.get_object() if annots is not None else None
        out = []
        for ref in annots or ():
            annot = ref.get_object()
            if annot.get("/Subtype") != "/Link":
                continue
            action = annot.get("/A")
            action = action.get_object() if action is not None else None
            if action is not None and action.get("/S") == "/URI":
                out.append(annot)
        return out
    except Exception:                               # noqa: BLE001 — damage
        return []


def combine(out_path, files, paper_mm=None, fit: bool = True,
            title: str = "", producer: str = "GuildDraw") -> CombineReport:
    """Write *files* (paths, in order: the cover first and the back last, as
    the caller puts them) into one PDF at *out_path*.

    *paper_mm* is the catalog's paper, (width, height) as read; with *fit*
    on, a page of another size is fitted onto it (see the module docstring).
    None, or *fit* off, keeps every page as it is. A file that cannot be read
    is named in the report and left out. The PDF is written beside its place
    and moved there whole, so a failed export never leaves half a catalog;
    it carries the mark that keeps it out of its own page list. It is never
    written over one of *files*: that is a ``ValueError``, and nothing is
    touched."""
    with _pdf_library() as pypdf:
        return _combine(pypdf, Path(out_path), files, paper_mm, fit, title, producer)


def _combine(pypdf, out_path: Path, files, paper_mm, fit, title, producer):
    files = list(files)
    if any(same_file(out_path, f) for f in files):
        raise ValueError(f"{out_path.name} is one of its own pages: the "
                         "catalog cannot be written over a file it is made of")
    report = CombineReport()
    paper_pt = ((paper_mm[0] * _PT_PER_MM, paper_mm[1] * _PT_PER_MM)
                if (fit and paper_mm) else None)
    writer = pypdf.PdfWriter()
    for path in files:
        name = Path(path).name
        try:
            with _reading(pypdf, path) as reader:
                _unlock(reader)
                if not reader.pages:
                    raise ValueError("it has no pages")
                # Into a writer of its own first: a file that fails halfway (a
                # stream that cannot be decoded while its third page is
                # fitted) leaves none of its pages in the catalog. Every
                # object a page needs is copied while the file is open.
                part = pypdf.PdfWriter()
                fitted = False
                for page in reader.pages:
                    w, h = _shown_size_pt(page)
                    if paper_pt and (abs(w - paper_pt[0]) > _SAME_PT
                                     or abs(h - paper_pt[1]) > _SAME_PT):
                        _fit_onto(part, page, paper_pt)
                        fitted = True
                    else:
                        part.add_page(page)
                for page in part.pages:
                    writer.add_page(page)
            report.pages += len(part.pages)
            report.files += 1
            if fitted:
                report.fitted.append(name)
        except Exception as exc:                   # noqa: BLE001 — one bad file
            report.problems.append(f"{name}: {_reason(exc)}")
    if not report.pages:
        return report
    info = {"/Producer": producer, "/Creator": producer,
            MARKER_KEY: MARKER_VALUE}
    if title:
        info["/Title"] = title
    writer.add_metadata(info)
    tmp = out_path.with_name(out_path.name + ".tmp")
    try:
        with open(tmp, "wb") as f:
            writer.write(f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, out_path)
    finally:
        if tmp.exists():
            tmp.unlink()
    report.path = out_path
    return report


def catalog_files(cat: CatalogFolder, order=(), left_out=()) -> list[Path]:
    """The files an export combines, in order: the cover, the pages as
    arranged less those left out, the back. A cover or a page that cannot be
    read is still handed over, so the export's report names it."""
    out = []
    if cat.cover is not None:
        out.append(cat.cover.path)
    skip = set(left_out)
    by_name = {p.name: p for p in cat.pages}
    out += [by_name[n].path for n in arrange(by_name, order) if n not in skip]
    if cat.back is not None:
        out.append(cat.back.path)
    return out
