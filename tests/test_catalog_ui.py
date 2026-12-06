"""File ▸ Catalog… (2.3.2, `framedraft/catalog_ui.py`): the catalog folder
managed in one window. The pages and their order, the cover and the back,
the open design added in one step, and the whole exported as one PDF."""
import os
from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter
from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QPushButton

import framedraft.prefs as prefs_mod
from framedraft.catalog_ui import (CatalogDialog, catalog_folder, catalog_prefs,
                                   folder_state, paper_mm)
from framedraft.document import Layer
from framedraft.export import catalog_book as book
from helpers import circle, closed_diamond

YES, CANCEL = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Cancel


def _pdf(path, width=595, height=420, pages=1):
    w = PdfWriter()
    for _ in range(pages):
        w.add_blank_page(width=width, height=height)
    with open(path, "wb") as f:
        w.write(f)
    return Path(path)


def _widths(path) -> list[int]:
    return [round(float(p.mediabox.width)) for p in PdfReader(str(path)).pages]


@pytest.fixture()
def win(tmp_path, monkeypatch):
    monkeypatch.setattr(prefs_mod, "_DIR", tmp_path / "prefs")
    monkeypatch.setattr(prefs_mod, "_FILE", tmp_path / "prefs" / "prefs.json")
    (tmp_path / "prefs").mkdir()
    from framedraft.app import MainWindow
    w = MainWindow()
    QApplication.processEvents()
    yield w
    w._dirty = False
    w.close()
    w.deleteLater()
    QApplication.processEvents()


@pytest.fixture()
def folder(tmp_path):
    """Three pages, each a width of its own."""
    d = tmp_path / "Spring"
    d.mkdir()
    for name, w in (("10 Aaron.pdf", 510), ("2 Brigid.pdf", 502), ("Peter.pdf", 520)):
        _pdf(d / name, w)
    return d


@pytest.fixture()
def dlg(win, folder):
    win._prefs["catalog"] = {**prefs_mod.DEFAULTS["catalog"], "folder": str(folder)}
    d = CatalogDialog(win)
    yield d
    d.deleteLater()


def _draw_a_front(win):
    ws = win._workspaces[0]
    for c in (closed_diamond(0, 0, 40, layer=Layer.OUTLINE),
              circle(-15, 0, 10), circle(15, 0, 10)):
        ws.add_curve(c)


def _answer(monkeypatch, answer, asked=None):
    def question(_parent, title, text, *_a, **_k):
        if asked is not None:
            asked.append((title, text))
        return answer
    monkeypatch.setattr(QMessageBox, "question", staticmethod(question))


def _names(d) -> list[str]:
    return d._list.names()


# ── the preferences ────────────────────────────────────────────────────────

def test_the_catalog_has_its_preferences_and_starts_with_no_folder():
    cfg = prefs_mod.DEFAULTS["catalog"]
    # the order, the pages left out and the export path are each folder's own
    assert cfg == {"folder": "", "title": "", "subtitle": "", "back_line": "",
                   "scheme": "dark", "fit_pages": True, "folders": {}}
    assert catalog_folder({}) == "" and catalog_prefs({})["scheme"] == "dark"
    assert catalog_folder({"catalog": {"folder": "/no/such/folder/anywhere"}}) == ""
    assert paper_mm({}) == (210.0, 148.0)
    assert paper_mm({"catalog_pdf": {"paper": "half_letter"}}) == (215.9, 139.7)


def test_a_window_with_no_folder_offers_only_to_choose_one(win):
    d = CatalogDialog(win)
    assert d.folder() == "" and _names(d) == []
    for btn in (d._open_btn, d._add_btn, d._cover_btn, d._back_btn, d._export_btn):
        assert not btn.isEnabled()
    assert d._count_lbl.text() == "Choose a folder to start a catalog."
    # No button takes Enter: it would open the export from the Title field.
    assert not any(b.isDefault() or b.autoDefault() for b in d.findChildren(QPushButton))
    d.deleteLater()


def test_choosing_a_folder_lists_it_and_remembers_it(win, folder, monkeypatch):
    d = CatalogDialog(win)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                        staticmethod(lambda *_a, **_k: str(folder)))
    d._choose_folder()
    assert d.folder() == str(folder)
    assert _names(d) == ["2 Brigid.pdf", "10 Aaron.pdf", "Peter.pdf"]   # by name
    assert win._prefs["catalog"]["folder"] == str(folder)
    assert prefs_mod.load()["catalog"]["folder"] == str(folder)          # on disk
    assert d._add_btn.isEnabled() and d._export_btn.isEnabled()
    d.deleteLater()


# ── the list ───────────────────────────────────────────────────────────────

def test_the_list_shows_each_page_its_count_and_its_size(dlg, folder):
    _pdf(folder / "wide.pdf", 792, 612, pages=3)
    (folder / "torn.pdf").write_bytes(b"not a pdf")
    dlg.refresh()
    rows = {dlg._list.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole):
            dlg._list.topLevelItem(i) for i in range(dlg._list.topLevelItemCount())}
    assert rows["Peter.pdf"].text(0) == "Peter"                 # no ".pdf" on show
    assert rows["wide.pdf"].text(1) == "3" and rows["wide.pdf"].text(2) == "Letter"
    assert "fitted" in rows["wide.pdf"].toolTip(2)
    torn = rows["torn.pdf"]
    assert torn.text(2) == "cannot be read"
    assert not torn.flags() & Qt.ItemFlag.ItemIsUserCheckable   # never bound
    assert "torn.pdf" in torn.toolTip(0)
    # a row never takes a drop: a page cannot land inside a page
    assert not any(it.flags() & Qt.ItemFlag.ItemIsDropEnabled for it in rows.values())
    assert dlg._count_lbl.text() == "6 pages from 4 of 5 PDFs."


def test_a_page_left_out_stays_out(win, dlg):
    item = dlg._list.topLevelItem(0)                            # 2 Brigid
    item.setCheckState(0, Qt.CheckState.Unchecked)
    assert folder_state(win._prefs, dlg.folder())["left_out"] == ["2 Brigid.pdf"]
    assert dlg._count_lbl.text() == "2 pages from 2 of 3 PDFs."
    again = CatalogDialog(win)
    assert again._list.left_out() == ["2 Brigid.pdf"]
    again.deleteLater()


def test_a_dragged_order_is_kept_and_a_new_page_joins_at_the_end(win, dlg, folder):
    assert dlg._list.move_row(2, 0)                             # Peter to the front
    assert _names(dlg) == ["Peter.pdf", "2 Brigid.pdf", "10 Aaron.pdf"]
    assert folder_state(win._prefs, folder)["order"] == _names(dlg)
    _pdf(folder / "5 Clare.pdf")
    dlg.refresh()
    assert _names(dlg) == ["Peter.pdf", "2 Brigid.pdf", "10 Aaron.pdf", "5 Clare.pdf"]
    # the ticks travel with their rows
    dlg._list.topLevelItem(0).setCheckState(0, Qt.CheckState.Unchecked)
    dlg._list.move_row(0, 3)
    assert dlg._list.left_out() == ["Peter.pdf"]
    dlg._sort_by_name()                                         # and back by name
    assert _names(dlg) == ["2 Brigid.pdf", "5 Clare.pdf", "10 Aaron.pdf", "Peter.pdf"]
    assert dlg._list.left_out() == ["Peter.pdf"]


def test_while_never_dragged_a_new_page_slots_in_by_name(win, dlg, folder):
    dlg._store()                                                # the order as shown
    _pdf(folder / "5 Clare.pdf")
    again = CatalogDialog(win)
    assert _names(again) == ["2 Brigid.pdf", "5 Clare.pdf", "10 Aaron.pdf", "Peter.pdf"]
    again.deleteLater()


def test_another_folder_starts_with_its_own_order(win, dlg, tmp_path, monkeypatch):
    dlg._list.move_row(2, 0)
    dlg._list.topLevelItem(1).setCheckState(0, Qt.CheckState.Unchecked)
    other = tmp_path / "Autumn"
    other.mkdir()
    _pdf(other / "Peter.pdf")
    monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                        staticmethod(lambda *_a, **_k: str(other)))
    dlg._choose_folder()
    assert folder_state(win._prefs, other)["order"] == ["Peter.pdf"]
    assert folder_state(win._prefs, other)["left_out"] == []


def test_open_folder_asks_the_system_for_the_folder(dlg, folder, monkeypatch):
    opened = []
    monkeypatch.setattr(QDesktopServices, "openUrl",
                        staticmethod(lambda url: opened.append(url.toLocalFile())))
    dlg._open_btn.click()
    # as paths, not as text: Qt spells a Windows folder with forward slashes
    assert [Path(o) for o in opened] == [folder]


# ── the cover and the back ─────────────────────────────────────────────────

def test_generating_writes_the_covers_onto_the_catalogs_paper(win, dlg, folder):
    assert dlg._cover_lbl.text() == "none" and dlg._back_lbl.text() == "none"
    dlg._title_edit.setText("Spring Collection")
    dlg._subtitle_edit.setText("2027")
    dlg._back_edit.setText("guild.vision")
    dlg._scheme_combo.setCurrentIndex(dlg._scheme_combo.findData("light"))
    dlg._cover_btn.click()
    dlg._back_btn.click()
    for name in ("cover.pdf", "back.pdf"):
        assert book.size_label(book.read_pdf(folder / name).size_mm) == "A5"
    assert dlg._cover_lbl.text() == "cover.pdf in the folder (A5)"
    assert dlg._back_lbl.text() == "back.pdf in the folder (A5)"
    assert _names(dlg) == ["2 Brigid.pdf", "10 Aaron.pdf", "Peter.pdf"]   # not pages
    assert dlg._count_lbl.text() == "3 pages from 3 of 3 PDFs; 5 with the cover and back."
    saved = win._prefs["catalog"]
    assert (saved["title"], saved["subtitle"], saved["back_line"], saved["scheme"]) == \
        ("Spring Collection", "2027", "guild.vision", "light")
    # the half-letter catalog's covers are half letter
    win._prefs["catalog_pdf"]["paper"] = "half_letter"
    os.remove(folder / "cover.pdf")
    dlg.refresh()
    dlg._cover_btn.click()
    assert book.size_label(book.read_pdf(folder / "cover.pdf").size_mm) == "Half Letter"


def test_a_cover_already_there_is_replaced_only_on_a_yes(dlg, folder, monkeypatch):
    own = _pdf(folder / "Cover.PDF", 700, 500)                  # the maker's own
    dlg.refresh()
    assert dlg._cover_lbl.text().startswith("Cover.PDF in the folder")
    before = own.read_bytes()
    asked = []
    _answer(monkeypatch, CANCEL, asked)
    dlg._cover_btn.click()
    assert own.read_bytes() == before and "Cover.PDF" in asked[0][1]
    _answer(monkeypatch, YES)
    dlg._cover_btn.click()
    assert own.read_bytes() != before
    # written over the file that was there, in its own spelling: never two
    assert sorted(p.name for p in folder.iterdir() if p.name.lower() == "cover.pdf") \
        == ["Cover.PDF"]


def test_a_cover_that_cannot_be_written_is_reported(dlg, monkeypatch):
    from framedraft.export import catalog_cover
    shown = []
    monkeypatch.setattr(catalog_cover, "export_cover_pdf",
                        lambda *_a, **_k: (_ for _ in ()).throw(OSError("read-only")))
    monkeypatch.setattr(QMessageBox, "critical",
                        staticmethod(lambda _p, title, text, *_a: shown.append((title, text))))
    dlg._cover_btn.click()
    assert shown and shown[0][0] == "Could Not Write the Cover"
    assert "read-only" in shown[0][1]


def test_a_cover_that_arrived_since_the_folder_was_read_is_not_replaced_unasked(
        dlg, folder, monkeypatch):
    """The maker drops a cover of their own into the folder while the window
    is open, then clicks Generate: the folder is read again first, so the
    question is asked and a Cancel keeps their cover."""
    assert dlg._cover_lbl.text() == "none"
    own = _pdf(folder / "cover.pdf", 700, 500)                  # behind the window's back
    before = own.read_bytes()
    asked = []
    _answer(monkeypatch, CANCEL, asked)
    dlg._cover_btn.click()
    assert asked and asked[0][0] == "Replace the Cover?"
    assert own.read_bytes() == before
    assert dlg._cover_lbl.text().startswith("cover.pdf in the folder")


def test_a_cover_that_fails_half_written_leaves_the_makers_cover_whole(
        dlg, folder, monkeypatch):
    """The cover is written beside its place and moved there whole: a write
    that fails half-way leaves the cover that was there, and no stray file."""
    from framedraft.export import catalog_cover
    own = _pdf(folder / "cover.pdf", 700, 500)
    dlg.refresh()
    before, held = own.read_bytes(), sorted(p.name for p in folder.iterdir())

    def half(path, *_a, **_k):
        Path(path).write_bytes(b"%PDF-1.4 cut short")
        raise OSError("the disk is full")
    monkeypatch.setattr(catalog_cover, "export_cover_pdf", half)
    monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda *_a: None))
    _answer(monkeypatch, YES)
    dlg._cover_btn.click()
    assert own.read_bytes() == before
    assert sorted(p.name for p in folder.iterdir()) == held


def test_the_window_reads_the_folder_again_when_it_comes_back_to_the_front(
        dlg, folder, monkeypatch):
    """Back from the file manager, the list shows what the folder holds now;
    and a folder that has not changed is not read again."""
    from PySide6.QtCore import QEvent
    scans = []
    real = book.scan
    monkeypatch.setattr(book, "scan", lambda f: scans.append(f) or real(f))
    dlg._list.setCurrentItem(dlg._list.topLevelItem(2))         # Peter
    dlg._say("Added: Peter.pdf")
    QApplication.sendEvent(dlg, QEvent(QEvent.Type.WindowActivate))
    assert scans == []                                          # nothing changed
    _pdf(folder / "Aaron 2.pdf", 530)
    os.remove(folder / "2 Brigid.pdf")
    QApplication.sendEvent(dlg, QEvent(QEvent.Type.WindowActivate))
    assert len(scans) == 1
    assert _names(dlg) == ["10 Aaron.pdf", "Aaron 2.pdf", "Peter.pdf"]
    assert dlg._list.currentItem().text(0) == "Peter"           # still selected
    assert dlg._status_lbl.text() == "Added: Peter.pdf"         # still said
    # a file written again under the same name is a change too
    _pdf(folder / "Peter.pdf", 520, pages=2)
    QApplication.sendEvent(dlg, QEvent(QEvent.Type.WindowActivate))
    assert len(scans) == 2 and dlg._list.topLevelItem(2).text(1) == "2"


# ── adding the open design ─────────────────────────────────────────────────

def test_an_unsaved_design_is_asked_to_be_saved_first(win, dlg, folder, monkeypatch):
    _draw_a_front(win)
    said = []
    monkeypatch.setattr(QMessageBox, "information",
                        staticmethod(lambda _p, _t, text, *_a: said.append(text)))
    dlg._add_btn.click()
    assert said and said[0].startswith("Save the design first.")
    assert len(list(folder.glob("*.pdf"))) == 3


def test_an_empty_design_has_nothing_to_add(win, dlg, monkeypatch):
    said = []
    monkeypatch.setattr(QMessageBox, "information",
                        staticmethod(lambda _p, _t, text, *_a: said.append(text)))
    dlg._add_btn.click()
    assert said and said[0].startswith("Nothing to add")


def test_the_open_designs_page_goes_into_the_folder_under_its_name(
        win, dlg, folder, tmp_path, monkeypatch):
    _draw_a_front(win)
    assert win._do_save(str(tmp_path / "Clare 50□18.gdraw"))
    dlg._add_btn.click()
    page = folder / "Clare 50□18.pdf"
    assert book.read_pdf(page).ok
    assert "Clare 50□18.pdf" in _names(dlg)
    assert dlg._list.currentItem().text(0) == "Clare 50□18"     # shown, selected
    assert dlg._status_lbl.text() == "Added: Clare 50□18.pdf"
    # again: the page is replaced only on a Yes
    before = page.read_bytes()
    win._prefs["catalog_pdf"]["frame_style"] = "hatched"        # a different page
    asked = []
    _answer(monkeypatch, CANCEL, asked)
    dlg._add_btn.click()
    assert page.read_bytes() == before and asked[0][0] == "Replace the Page?"
    _answer(monkeypatch, YES)
    dlg._add_btn.click()
    assert page.read_bytes() != before


def test_a_page_that_fails_half_written_leaves_the_page_that_was_there(
        win, dlg, folder, tmp_path, monkeypatch):
    from framedraft.export import catalog_pdf
    _draw_a_front(win)
    assert win._do_save(str(tmp_path / "Peter.gdraw"))
    before, held = (folder / "Peter.pdf").read_bytes(), sorted(
        p.name for p in folder.iterdir())

    def half(path, *_a, **_k):
        Path(path).write_bytes(b"%PDF-1.4 cut short")
        raise OSError("the disk is full")
    monkeypatch.setattr(catalog_pdf, "export_catalog_pdf", half)
    shown = []
    monkeypatch.setattr(QMessageBox, "critical",
                        staticmethod(lambda _p, title, *_a: shown.append(title)))
    _answer(monkeypatch, YES)
    dlg._add_btn.click()
    assert shown == ["Could Not Add to the Catalog"]
    assert (folder / "Peter.pdf").read_bytes() == before
    assert sorted(p.name for p in folder.iterdir()) == held


def test_a_design_named_cover_is_not_taken_for_the_cover(win, dlg, folder, tmp_path,
                                                        monkeypatch):
    _draw_a_front(win)
    assert win._do_save(str(tmp_path / "Cover.gdraw"))
    said = []
    monkeypatch.setattr(QMessageBox, "information",
                        staticmethod(lambda _p, _t, text, *_a: said.append(text)))
    dlg._add_btn.click()
    assert said and "taken for the catalog's cover" in said[0]
    assert not (folder / "Cover.pdf").exists()


def test_the_file_menu_adds_the_design_in_one_step(win, folder, tmp_path, monkeypatch):
    _draw_a_front(win)
    assert win._do_save(str(tmp_path / "Clare.gdraw"))
    # no folder yet: the Catalog window opens to choose one
    opened = []
    monkeypatch.setattr(CatalogDialog, "exec", lambda self: opened.append(self) or 0)
    win._act_add_to_catalog.trigger()
    assert len(opened) == 1 and not (folder / "Clare.pdf").exists()
    win._prefs["catalog"]["folder"] = str(folder)
    win._act_add_to_catalog.trigger()
    assert (folder / "Clare.pdf").exists() and len(opened) == 1
    assert win._status.currentMessage() == "Added to the catalog: Clare.pdf"
    # and File ▸ Catalog… is the window itself
    win._act_catalog.trigger()
    assert len(opened) == 2 and opened[1].folder() == str(folder)


def test_pdf_for_catalog_starts_in_the_catalog_folder(win, folder, tmp_path, monkeypatch):
    _draw_a_front(win)
    assert win._do_save(str(tmp_path / "Clare.gdraw"))
    offered = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(
        lambda _p, _t, suggested, *_a: offered.append(suggested) or ("", "")))
    win._export_pdf_catalog()
    assert os.path.dirname(offered[0]) == str(tmp_path)         # beside the design
    win._prefs["catalog"]["folder"] = str(folder)
    win._export_pdf_catalog()
    assert offered[1] == str(folder / "Clare.pdf")


# ── the export ─────────────────────────────────────────────────────────────

def _export_to(monkeypatch, path, offered=None):
    def save(_parent, _title, suggested, *_a):
        if offered is not None:
            offered.append(suggested)
        return (str(path), "PDF Files (*.pdf)") if path else ("", "")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(save))


def test_the_catalog_is_the_cover_the_ticked_pages_in_order_and_the_back(
        win, dlg, folder, tmp_path, monkeypatch):
    _pdf(folder / "cover.pdf", 501)
    _pdf(folder / "back.pdf", 509)
    dlg.refresh()
    dlg._list.move_row(2, 0)                                    # Peter first
    dlg._list.topLevelItem(1).setCheckState(0, Qt.CheckState.Unchecked)   # Brigid out
    dlg._title_edit.setText("Spring Collection")
    dlg._fit_chk.setChecked(False)
    out, offered = tmp_path / "Spring Collection.pdf", []
    _export_to(monkeypatch, out, offered)
    dlg._export_btn.click()
    assert _widths(out) == [501, 520, 510, 509]
    # offered beside the folder, not in it, under the title
    assert offered == [str(tmp_path / "Spring Collection.pdf")]
    info = PdfReader(str(out)).metadata
    assert info["/Title"] == "Spring Collection"
    assert info["/Producer"].startswith("GuildDraw ")
    assert dlg._status_lbl.text() == f"4 pages from 4 files written to {out}."
    assert folder_state(win._prefs, folder)["export_path"] == str(out)
    assert win._prefs["catalog"]["fit_pages"] is False
    # the next export starts where the last one went
    offered.clear()
    dlg._export_btn.click()
    assert offered == [str(out)]


def test_other_sizes_are_fitted_onto_the_catalogs_paper_unless_asked_not(
        dlg, folder, tmp_path, monkeypatch):
    _pdf(folder / "cover.pdf", 792, 612)                        # a letter cover
    dlg.refresh()
    out = tmp_path / "book"                                     # no suffix typed
    _export_to(monkeypatch, out)
    dlg._export_btn.click()
    assert _widths(str(out) + ".pdf") == [595, 595, 595, 595]   # all on A5
    assert "Fitted to the catalog's paper" in dlg._status_lbl.text()


def test_a_catalog_saved_into_its_own_folder_is_not_a_page(dlg, folder, monkeypatch):
    out = folder / "Spring.pdf"
    _export_to(monkeypatch, out)
    dlg._export_btn.click()
    assert out.exists()
    assert _names(dlg) == ["2 Brigid.pdf", "10 Aaron.pdf", "Peter.pdf"]
    assert "Not a page: Spring.pdf (an exported catalog)." in dlg._count_lbl.text()
    dlg._export_btn.click()                                     # and again: no growth
    assert len(PdfReader(str(out)).pages) == 3


def test_a_catalog_cannot_be_saved_over_one_of_its_own_pages(dlg, folder, monkeypatch):
    before = (folder / "Peter.pdf").read_bytes()
    warned = []
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda _p, _t, text, *_a: warned.append(text)))
    _export_to(monkeypatch, folder / "Peter.pdf")
    dlg._export_btn.click()
    assert warned and "one of this catalog's own pages" in warned[0]
    assert (folder / "Peter.pdf").read_bytes() == before


def _refused(dlg, monkeypatch, path) -> list[str]:
    """Export to *path*; the warnings shown."""
    warned = []
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda _p, _t, text, *_a: warned.append(text)))
    _export_to(monkeypatch, path)
    dlg._export_btn.click()
    return warned


def test_a_catalog_cannot_be_saved_over_a_page_left_out(dlg, folder, monkeypatch):
    """A page unticked is out of this export and still the maker's page."""
    dlg._list.topLevelItem(2).setCheckState(0, Qt.CheckState.Unchecked)   # Peter out
    before = (folder / "Peter.pdf").read_bytes()
    warned = _refused(dlg, monkeypatch, folder / "Peter.pdf")
    assert warned and "one of this catalog's own pages" in warned[0]
    assert (folder / "Peter.pdf").read_bytes() == before


def test_a_catalog_cannot_be_saved_over_a_page_under_another_spelling(
        dlg, folder, tmp_path, monkeypatch):
    """The same file by another road (a link to the folder, a link to the
    page) is the same file."""
    try:
        os.symlink(folder, tmp_path / "Link", target_is_directory=True)
        os.symlink(folder / "Peter.pdf", tmp_path / "alias.pdf")
    except (OSError, NotImplementedError):
        pytest.skip("this computer does not let a test make a link")
    before = (folder / "Peter.pdf").read_bytes()
    for road in (tmp_path / "Link" / "Peter.pdf", tmp_path / "alias.pdf",
                 folder / "." / "Peter.pdf"):
        warned = _refused(dlg, monkeypatch, road)
        assert warned and "one of this catalog's own pages" in warned[0], road
        assert (folder / "Peter.pdf").read_bytes() == before


def test_a_catalog_cannot_be_saved_over_a_page_that_arrived_since(
        dlg, folder, monkeypatch):
    late = _pdf(folder / "Zeno.pdf", 540)                       # after the last read
    before = late.read_bytes()
    warned = _refused(dlg, monkeypatch, late)
    assert warned and "one of this catalog's own pages" in warned[0]
    assert late.read_bytes() == before


def test_a_catalog_cannot_be_saved_over_a_cover_or_under_a_covers_name(
        dlg, folder, tmp_path, monkeypatch):
    """Over cover.pdf it would destroy the cover; under a cover's name where
    there is none it would be bound into the next catalog as its own cover,
    and grow at every export."""
    own = _pdf(folder / "cover.pdf", 501)
    dlg.refresh()
    before = own.read_bytes()
    warned = _refused(dlg, monkeypatch, own)
    assert warned and "this catalog's cover" in warned[0]
    assert own.read_bytes() == before
    warned = _refused(dlg, monkeypatch, folder / "Back.PDF")    # none there yet
    assert warned and "the name of the catalog's back" in warned[0]
    assert not (folder / "Back.PDF").exists()
    # outside the folder the name is only a name
    dlg._fit_chk.setChecked(False)
    out = tmp_path / "back.pdf"
    assert _refused(dlg, monkeypatch, out) == []
    assert _widths(out) == [501, 502, 510, 520]


def test_the_engine_itself_never_writes_a_catalog_over_one_of_its_files(folder, tmp_path):
    before = (folder / "Peter.pdf").read_bytes()
    files = book.catalog_files(book.scan(folder))
    with pytest.raises(ValueError, match="one of its own pages"):
        book.combine(folder / "Peter.pdf", files, fit=False)
    assert (folder / "Peter.pdf").read_bytes() == before
    assert book.same_file(folder / "Peter.pdf", folder / "." / "Peter.pdf")
    assert not book.same_file(folder / "Peter.pdf", folder / "2 Brigid.pdf")
    assert book.same_file(tmp_path / "not there.pdf", tmp_path / "." / "not there.pdf")


def test_a_page_that_cannot_be_read_is_named_and_the_rest_are_bound(
        dlg, folder, tmp_path, monkeypatch):
    (folder / "cover.pdf").write_bytes(b"torn")                 # a cover that is damaged
    dlg.refresh()
    assert dlg._cover_lbl.text() == "cover.pdf cannot be read"
    warned = []
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda _p, _t, text, *_a: warned.append(text)))
    out = tmp_path / "book.pdf"
    _export_to(monkeypatch, out)
    dlg._export_btn.click()
    assert len(PdfReader(str(out)).pages) == 3
    assert warned and "cover.pdf" in warned[0] and "left out" in warned[0]


def test_an_empty_folder_says_what_to_do(win, tmp_path, monkeypatch):
    empty = tmp_path / "Empty"
    empty.mkdir()
    win._prefs["catalog"] = {**prefs_mod.DEFAULTS["catalog"], "folder": str(empty)}
    d = CatalogDialog(win)
    said = []
    monkeypatch.setattr(QMessageBox, "information",
                        staticmethod(lambda _p, _t, text, *_a: said.append(text)))
    d._export_btn.click()
    assert said and "holds no PDF to bind yet" in said[0]
    assert d._count_lbl.text() == "No pages yet."
    d.deleteLater()


def test_canceling_the_save_dialog_writes_nothing(dlg, tmp_path, monkeypatch):
    _export_to(monkeypatch, None)
    dlg._export_btn.click()
    assert dlg._status_lbl.text() == ""


def test_closing_the_window_keeps_what_was_typed(win, dlg):
    dlg._title_edit.setText("Autumn")
    dlg._scheme_combo.setCurrentIndex(dlg._scheme_combo.findData("light"))
    dlg.accept()
    saved = prefs_mod.load()["catalog"]
    assert (saved["title"], saved["scheme"]) == ("Autumn", "light")
    assert win._prefs["catalog"]["title"] == "Autumn"


# ── the sweep's smaller findings (2026-12-06) ──────────────────────────────

def test_the_window_fits_a_small_screen(dlg):
    """It could not be made shorter than 699 px: too tall for a 1366 × 768
    screen, and far too tall at 150 % scaling (512 px). The body scrolls; the
    buttons stay in view."""
    assert dlg.minimumSizeHint().height() <= 460
    dlg.resize(640, 460)
    dlg.show()
    QApplication.processEvents()
    try:
        assert dlg.height() <= 470
        assert dlg._export_btn.isVisible()
        assert dlg._export_btn.mapTo(dlg, dlg._export_btn.rect().bottomLeft()).y() <= dlg.height()
    finally:
        dlg.hide()


def test_a_long_report_does_not_grow_the_window(win, dlg, folder, tmp_path, monkeypatch):
    """Two hundred files that cannot be read made the window and the message
    box thousands of pixels tall. The window and the box name a few; the box
    holds the whole list in its details."""
    for i in range(200):
        (folder / f"torn {i:03d}.pdf").write_bytes(b"not a pdf")
    dlg.refresh()
    for i in range(dlg._list.topLevelItemCount()):
        it = dlg._list.topLevelItem(i)
        if it.flags() & Qt.ItemFlag.ItemIsUserCheckable:
            it.setCheckState(0, Qt.CheckState.Checked)
    before = dlg.minimumSizeHint().height()
    shown = []

    def exec_(box):
        shown.append((box.text(), box.detailedText()))
        return QMessageBox.StandardButton.Ok
    monkeypatch.setattr(QMessageBox, "exec", exec_)
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda _p, _t, text, *_a: shown.append((text, ""))))
    out = tmp_path / "book.pdf"
    _export_to(monkeypatch, out)
    dlg._export_btn.click()
    assert len(PdfReader(str(out)).pages) == 3
    assert dlg._status_lbl.text().count("\n") <= 8
    assert "195 more" in dlg._status_lbl.text()
    assert dlg.minimumSizeHint().height() <= before + 60
    (text, details), = shown
    assert text.count("\n") <= 10 and "195 more" in text
    assert all(f"torn {i:03d}.pdf" in details for i in range(200))


def test_an_export_from_a_folder_that_is_gone_says_so_once(win, dlg, folder, tmp_path,
                                                           monkeypatch):
    import shutil
    said = []
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda _p, _t, text, *_a: said.append(text)))
    shutil.rmtree(folder)
    out = tmp_path / "book.pdf"
    _export_to(monkeypatch, out)
    monkeypatch.setattr(dlg, "_refresh_if_changed", lambda: False)   # no reading first
    dlg._export_btn.click()
    assert not out.exists()
    assert len(said) == 1 and "is no longer there" in said[0]
    assert said[0].count("\n") <= 4
    assert not dlg._export_btn.isEnabled()


def test_each_folder_keeps_its_own_order_pages_left_out_and_export_path(
        win, dlg, folder, tmp_path, monkeypatch):
    from framedraft.catalog_ui import folder_state
    dlg._list.move_row(2, 0)                                    # Peter first
    dlg._list.topLevelItem(1).setCheckState(0, Qt.CheckState.Unchecked)
    out = tmp_path / "Spring.pdf"
    _export_to(monkeypatch, out)
    dlg._export_btn.click()
    other = tmp_path / "Autumn"
    other.mkdir()
    _pdf(other / "Zeno.pdf")
    _pdf(other / "Abel.pdf")
    monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                        staticmethod(lambda *_a, **_k: str(other)))
    dlg._choose_folder()
    assert _names(dlg) == ["Abel.pdf", "Zeno.pdf"] and dlg._list.left_out() == []
    offered = []
    _export_to(monkeypatch, None, offered)
    dlg._export_btn.click()
    assert offered == [str(tmp_path / "Autumn.pdf")]             # not Spring's path
    dlg._list.move_row(1, 0)
    # back to the first folder: its own order, its page left out, its path
    monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                        staticmethod(lambda *_a, **_k: str(folder)))
    dlg._choose_folder()
    assert _names(dlg) == ["Peter.pdf", "2 Brigid.pdf", "10 Aaron.pdf"]
    assert dlg._list.left_out() == ["2 Brigid.pdf"]
    offered.clear()
    dlg._export_btn.click()
    assert offered == [str(out)]
    saved = prefs_mod.load()
    assert folder_state(saved, other)["order"] == ["Zeno.pdf", "Abel.pdf"]
    assert folder_state(saved, folder)["export_path"] == str(out)


def test_the_window_never_writes_into_the_shipped_defaults(win, folder, tmp_path,
                                                           monkeypatch):
    """Preferences missing the per-folder table, or sharing the defaults' own
    (as a shallow copy of them does), were given the shipped table itself, and
    each folder's order went into every later window's defaults."""
    for cfg in ({"folder": str(folder)},
                {**prefs_mod.DEFAULTS["catalog"], "folder": str(folder)}):
        win._prefs["catalog"] = cfg
        d = CatalogDialog(win)
        d._list.move_row(2, 0)
        _export_to(monkeypatch, tmp_path / "Spring.pdf")
        d._export_btn.click()
        d.deleteLater()
        assert prefs_mod.DEFAULTS["catalog"]["folders"] == {}
        assert win._prefs["catalog"]["folders"]                 # kept, in its own


def test_the_one_order_kept_before_goes_to_its_folder(tmp_path, monkeypatch):
    """A preferences file from earlier in 2.3.2 kept one order, one list of
    pages left out and one export path, for whichever folder was chosen."""
    import json
    from framedraft.catalog_ui import folder_state
    monkeypatch.setattr(prefs_mod, "_DIR", tmp_path / "prefs")
    monkeypatch.setattr(prefs_mod, "_FILE", tmp_path / "prefs" / "prefs.json")
    (tmp_path / "prefs").mkdir()
    shelf = tmp_path / "Shelf"
    shelf.mkdir()
    (tmp_path / "prefs" / "prefs.json").write_text(json.dumps({"catalog": {
        "folder": str(shelf), "order": ["b.pdf", "a.pdf"], "left_out": ["c.pdf"],
        "export_path": str(tmp_path / "Shelf.pdf"), "title": "Shelf"}}))
    p = prefs_mod.load()
    assert not {"order", "left_out", "export_path"} & set(p["catalog"])
    assert folder_state(p, shelf) == {"order": ["b.pdf", "a.pdf"], "left_out": ["c.pdf"],
                                      "export_path": str(tmp_path / "Shelf.pdf")}
    assert folder_state(p, tmp_path) == {"order": [], "left_out": [], "export_path": ""}
    assert folder_state(p, shelf / ".") == folder_state(p, shelf)   # one folder, one key
    assert p["catalog"]["title"] == "Shelf"


def test_a_page_left_out_stays_out_while_it_is_unreadable_or_away(win, dlg, folder):
    """It was ticked again after one refresh that found it absent or
    unreadable (a file being written again by another program). A name left
    out is kept until its file is there, readable and ticked."""
    from framedraft.catalog_ui import folder_state
    dlg._list.move_row(2, 0)                                    # Peter first
    dlg._list.topLevelItem(0).setCheckState(0, Qt.CheckState.Unchecked)
    peter = (folder / "Peter.pdf").read_bytes()
    (folder / "Peter.pdf").write_bytes(b"half written")
    dlg.refresh()
    dlg._store()
    (folder / "Peter.pdf").unlink()
    dlg.refresh()
    dlg._store()
    assert folder_state(win._prefs, folder)["left_out"] == ["Peter.pdf"]
    (folder / "Peter.pdf").write_bytes(peter)
    dlg.refresh()
    assert dlg._list.left_out() == ["Peter.pdf"]
    assert _names(dlg) == ["Peter.pdf", "2 Brigid.pdf", "10 Aaron.pdf"]   # its place too
    dlg._list.topLevelItem(0).setCheckState(0, Qt.CheckState.Checked)
    assert folder_state(win._prefs, folder)["left_out"] == []


def test_the_suggested_name_is_a_file_name_whatever_the_title(dlg, tmp_path, monkeypatch):
    """"Spring/Summer 2027" suggested a subfolder; a colon or a question mark
    is refused by Windows."""
    offered = []
    for title, name in (("Spring/Summer 2027", "Spring Summer 2027.pdf"),
                        ('AW 26: "Heritage"?', "AW 26 Heritage.pdf"),
                        ("a\\b*c<d>e|f", "a b c d e f.pdf"),
                        ("///", "Spring.pdf")):
        dlg._title_edit.setText(title)
        offered.clear()
        _export_to(monkeypatch, None, offered)
        dlg._export_btn.click()
        assert offered == [str(tmp_path / name)], title


def test_a_second_cover_is_named_in_the_window(win, dlg, folder):
    _pdf(folder / "cover.pdf", 501)
    _pdf(folder / "COVER.pdf", 700)
    if not (folder / "COVER.pdf").exists() or len(list(folder.glob("*.pdf"))) < 5:
        pytest.skip("this disk does not tell case apart")
    dlg.refresh()
    assert dlg._cover_lbl.text().startswith("cover.pdf in the folder")
    assert "Not used: COVER.pdf (a second cover; cover.pdf is the one bound)" \
        in dlg._count_lbl.text()
