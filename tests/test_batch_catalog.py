"""Catalog PDFs for a folder (BUILDPLAN *Road to 1.4*, item 3): the Qt-free
pieces, and a run through a window that is never shown."""
import os
import shutil
import time

import pytest
from PySide6.QtWidgets import QApplication

import framedraft.prefs as prefs_mod
from framedraft.document import Layer
from framedraft.export.batch_catalog import (
    BatchCatalogOptions, BatchCatalogReport, FileVerdict, backup_dir_for,
    backup_original, library_files,
)

from helpers import circle, closed_diamond, line


# ── Qt-free ────────────────────────────────────────────────────────────────

def test_library_files_takes_the_top_level_only_sorted(tmp_path):
    for name in ("b.gdraw", "a.gdraw", "a.gdraw.bak", "notes.txt"):
        (tmp_path / name).write_text("")
    (tmp_path / "bespoke").mkdir()
    (tmp_path / "bespoke" / "c.gdraw").write_text("")
    assert [p.name for p in library_files(tmp_path)] == ["a.gdraw", "b.gdraw"]
    assert [p.name for p in library_files(tmp_path, only=("b*",))] == ["b.gdraw"]
    assert library_files(tmp_path / "bespoke" / "none") == []


def test_backup_dir_is_one_folder_per_run(tmp_path):
    d = backup_dir_for(tmp_path, now=time.mktime((2026, 10, 15, 9, 30, 5, 0, 0, -1)))
    assert d == tmp_path / "_backup" / "20261015-093005"
    assert not d.exists()                       # made on first use only


def test_backup_original_keeps_the_file_and_its_time(tmp_path):
    src = tmp_path / "a.gdraw"
    src.write_bytes(b"zip")
    os.utime(src, (1_000_000_000, 1_000_000_000))
    dest = backup_original(src, tmp_path / "_backup" / "x")
    assert dest.read_bytes() == b"zip"
    assert int(dest.stat().st_mtime) == 1_000_000_000
    assert src.exists()


def test_report_summary_names_what_needs_attention(tmp_path):
    r = BatchCatalogReport(updated=2, unchanged=1, pdfs=3,
                           problems=["x.gdraw: fill can't close"],
                           ghost_files=["y.gdraw"], backup_dir=tmp_path)
    s = r.summary()
    assert s.startswith("3 PDFs written. 2 designs updated; 1 already had the fill.")
    assert "Originals backed up to" in s and "1 file needs attention:" in s
    assert "half-drawn with the Ghost on" in s
    assert not r.ok
    assert BatchCatalogReport(dry_run=True).summary().startswith(
        "Report only, nothing written: 0 PDFs would go")
    assert FileVerdict("a.gdraw", notes=["fill set", "→ a.pdf"]).line() == \
        "ok   a.gdraw: fill set  → a.pdf"
    assert FileVerdict("b.gdraw", ok=False, notes=["bad"]).line().startswith("!!   b.gdraw")


# ── The run ────────────────────────────────────────────────────────────────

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
def library(win, tmp_path):
    """Two designs authored by the app: one whose outline closes, one whose
    outline does not (so the fill cannot). A copy in a subfolder is bait."""
    lib = tmp_path / "Frame Library"
    lib.mkdir()
    ws = win._active_ws
    for c in (closed_diamond(0, 0, 40, layer=Layer.OUTLINE),
              circle(-15, 0, 10), circle(15, 0, 10)):
        ws.add_curve(c)
    assert win._do_save(str(lib / "a.gdraw"))
    win._new()
    win._active_ws.add_curve(line([(0, 0), (40, 0), (40, 30)], layer=Layer.OUTLINE))
    assert win._do_save(str(lib / "open.gdraw"))
    (lib / "bespoke").mkdir()
    shutil.copy2(lib / "a.gdraw", lib / "bespoke" / "a.gdraw")
    return lib


def test_a_run_fills_saves_backs_up_and_writes_the_pdfs(win, library):
    from framedraft.export.gdraw import load_gdraw
    before_open = (library / "open.gdraw").stat().st_mtime_ns
    report = win._run_catalog_batch(
        str(library), BatchCatalogOptions(color="#112233", opacity=0.5))
    assert (report.updated, report.unchanged, report.pdfs) == (1, 0, 1)
    assert len(report.problems) == 1 and report.problems[0].startswith("open.gdraw:")
    assert "fill can't close" in report.problems[0]
    assert [v.name for v in report.verdicts] == ["a.gdraw", "open.gdraw"]
    assert "(no outline in temple_r, temple_l)" in report.verdicts[0].notes
    # The PDF, beside the designs
    pdf = library / "catalog" / "a.pdf"
    assert pdf.stat().st_size > 0
    assert not (library / "catalog" / "open.pdf").exists()
    # The original, backed up, then the fill written into the file
    assert (report.backup_dir / "a.gdraw").exists()
    fill = load_gdraw(str(library / "a.gdraw"))["front"]["fill"]
    assert (fill["visible"], fill["color"], fill["opacity"], fill["style"]) == \
        (True, "#112233", 0.5, "color")
    # The file that could not be filled is exactly as it was
    assert (library / "open.gdraw").stat().st_mtime_ns == before_open
    assert not (report.backup_dir / "open.gdraw").exists()
    # The subfolder was never looked at
    assert not (library / "bespoke" / "catalog").exists()
    # The design open in the real window was never touched
    assert win._current_path == str(library / "open.gdraw")
    assert not win._dirty
    # A second run finds the fill already set and backs nothing up (the
    # two runs may share a timestamp; what matters is that no copy is made)
    copy_time = (report.backup_dir / "a.gdraw").stat().st_mtime_ns
    again = win._run_catalog_batch(
        str(library), BatchCatalogOptions(color="#112233", opacity=0.5))
    assert (again.updated, again.unchanged, again.pdfs) == (0, 1, 1)
    backups = [p for p in (library / "_backup").rglob("*.gdraw")]
    assert [p.name for p in backups] == ["a.gdraw"]
    assert backups[0].stat().st_mtime_ns == copy_time


def test_a_run_never_writes_the_preferences(win, library):
    # The hidden window takes the run's frame style and was never shown;
    # neither may reach the maker's prefs file, not even as it closes.
    prefs_mod.save(win._prefs)
    on_disk = prefs_mod._FILE.read_bytes()
    win._run_catalog_batch(str(library), BatchCatalogOptions(
        dry_run=True, frame_style="hatched"))
    assert prefs_mod._FILE.read_bytes() == on_disk
    assert win._prefs["catalog_pdf"]["frame_style"] == "filled"


def test_a_dry_run_writes_nothing(win, library):
    stamp = (library / "a.gdraw").stat().st_mtime_ns
    report = win._run_catalog_batch(str(library), BatchCatalogOptions(dry_run=True))
    assert report.dry_run and report.updated == 1 and report.pdfs == 1
    assert not (library / "catalog").exists()
    assert not (library / "_backup").exists()
    assert (library / "a.gdraw").stat().st_mtime_ns == stamp
    assert report.summary().startswith("Report only, nothing written: 1 PDF would go")


def test_the_pdfs_can_go_elsewhere_and_the_files_can_stay(win, library, tmp_path):
    out = tmp_path / "pages"
    stamp = (library / "a.gdraw").stat().st_mtime_ns
    report = win._run_catalog_batch(
        str(library), BatchCatalogOptions(out=out, save=False))
    assert (out / "a.pdf").stat().st_size > 0
    assert (library / "a.gdraw").stat().st_mtime_ns == stamp
    assert report.backup_dir is None
    assert "fill applied (not saved)" in report.verdicts[0].notes


def test_a_cancel_stops_before_the_next_file(win, library):
    seen = []
    report = win._run_catalog_batch(
        str(library), BatchCatalogOptions(dry_run=True),
        progress=lambda i, n, v: seen.append(v.name),
        should_stop=lambda: len(seen) >= 1)
    assert seen == ["a.gdraw"] and report.stopped
    assert "Stopped before the end." in report.summary()


# ── The dialogs ────────────────────────────────────────────────────────────

def test_the_options_dialog_hands_back_what_it_shows(tmp_path):
    from framedraft.batch_catalog_ui import BatchCatalogOptionsDialog
    last = {"set_fill": True, "color": "#445566", "opacity_pct": 80,
            "save_fill": False, "temple_ghost_off": True, "out": ""}
    dlg = BatchCatalogOptionsDialog(None, str(tmp_path), last)
    opts = dlg.options()
    assert (opts.color, opts.opacity, opts.save, opts.temple_ghost_off,
            opts.dry_run, opts.out) == ("#445566", 0.8, False, True, False, None)
    assert opts.frame_style is None               # the saved preference's
    dlg._out_edit.setText(str(tmp_path / "pages"))
    dlg._dry_chk.setChecked(True)
    assert dlg.options().out == str(tmp_path / "pages")
    assert dlg.options().dry_run
    remembered = dlg.remembered()
    assert remembered["library"] == str(tmp_path)
    assert (remembered["color"], remembered["opacity_pct"]) == ("#445566", 80)
    assert remembered["set_fill"] is True
    dlg.deleteLater()


def test_the_options_dialog_sets_no_fill_unless_asked(tmp_path):
    """2.3.2: the pages are filled by the catalog's frame style, so a run
    need not write a Frame Fill into the designs; the dialog starts with
    that off, and says how the pages are drawn."""
    from PySide6.QtWidgets import QLabel
    from framedraft.batch_catalog_ui import BatchCatalogOptionsDialog
    from framedraft.prefs import DEFAULTS
    catalog = tmp_path / "book"
    catalog.mkdir()
    dlg = BatchCatalogOptionsDialog(None, str(tmp_path), dict(DEFAULTS["batch_catalog"]),
                                    frame_style="hatched", catalog_dir=str(catalog))
    opts = dlg.options()
    assert opts.color is None and opts.inlay_color is None
    assert opts.out == str(catalog)               # the catalog folder, once chosen
    assert any("Hatched" in lbl.text() for lbl in dlg.findChildren(QLabel))
    # nothing to save until something is set
    assert not dlg._save_chk.isEnabled() and not dlg._color_btn.isEnabled()
    dlg._fill_chk.setChecked(True)
    assert dlg._save_chk.isEnabled() and dlg._color_btn.isEnabled()
    assert dlg.options().color == "#000000"
    dlg._dry_chk.setChecked(True)
    assert not dlg._save_chk.isEnabled()          # Report only writes nothing
    assert dlg.remembered()["set_fill"] is True
    # a folder named last time wins over the catalog folder
    dlg2 = BatchCatalogOptionsDialog(None, str(tmp_path), {"out": "/elsewhere"},
                                     catalog_dir=str(catalog))
    assert dlg2.options().out == "/elsewhere"
    dlg.deleteLater()
    dlg2.deleteLater()


def test_the_progress_dialog_counts_logs_and_turns_cancel_into_close():
    from PySide6.QtWidgets import QDialogButtonBox
    from framedraft.batch_catalog_ui import BatchCatalogProgressDialog
    dlg = BatchCatalogProgressDialog(None, 3)
    assert not dlg.canceled()
    dlg.step(1, 3, FileVerdict("a.gdraw", notes=["fill set"]).line())
    assert dlg._bar.value() == 1 and "a.gdraw" in dlg._log.toPlainText()
    dlg._on_cancel()                              # Cancel while running
    assert dlg.canceled()
    dlg.finish("updated 1, already set 0, PDFs 1, problems 0 (stopped)")
    assert dlg._buttons.button(QDialogButtonBox.StandardButton.Close) is not None
    assert dlg._buttons.button(QDialogButtonBox.StandardButton.Cancel) is None
    assert "(stopped)" in dlg._log.toPlainText()
    dlg.deleteLater()


def test_closing_the_progress_window_mid_run_cancels_and_keeps_it_open():
    from PySide6.QtWidgets import QDialog
    from framedraft.batch_catalog_ui import BatchCatalogProgressDialog
    dlg = BatchCatalogProgressDialog(None, 2)
    dlg.show()
    dlg.reject()                                  # Esc, or the title bar's close
    dlg.reject()
    assert dlg.canceled() and dlg.isVisible()
    assert dlg._log.toPlainText().count("Stopping after this file") == 1
    dlg.finish("updated 0, already set 0, PDFs 0, problems 0 (stopped)")
    dlg.reject()                                  # now it is Close
    assert not dlg.isVisible()
    assert dlg.result() == QDialog.DialogCode.Accepted
    dlg.deleteLater()


# ── The Inlay Fill too (2.0) ───────────────────────────────────────────────

def test_a_run_can_set_the_inlay_fill_too(win, tmp_path):
    from framedraft.export.gdraw import load_gdraw
    lib = tmp_path / "Inlays"
    lib.mkdir()
    ws = win._active_ws
    for c in (closed_diamond(0, 0, 40), circle(-15, 0, 10), circle(15, 0, 10),
              closed_diamond(0, -30, 4, layer=Layer.INLAY)):
        ws.add_curve(c)
    assert win._do_save(str(lib / "seat.gdraw"))
    win._new()
    win._active_ws.add_curve(closed_diamond(0, 0, 40))
    win._active_ws.add_curve(circle(-15, 0, 10))
    assert win._do_save(str(lib / "plain.gdraw"))

    # Not asked: the Inlay Fill stays as each design has it.
    win._run_catalog_batch(str(lib), BatchCatalogOptions(pdf=False))
    assert load_gdraw(str(lib / "seat.gdraw"))["front"]["inlay_fill"]["visible"] is False

    opts = BatchCatalogOptions(pdf=False, inlay_color="#AA5500", inlay_opacity=0.6)
    report = win._run_catalog_batch(str(lib), opts)
    inlay = load_gdraw(str(lib / "seat.gdraw"))["front"]["inlay_fill"]
    assert (inlay["visible"], inlay["color"], inlay["opacity"], inlay["style"]) == \
        (True, "#aa5500", 0.6, "color")
    by_name = {v.name: v for v in report.verdicts}
    assert "(inlay fill: front)" in by_name["seat.gdraw"].notes
    assert not any("inlay" in n for n in by_name["plain.gdraw"].notes)
    assert report.updated == 1                       # only the design with a seat
    again = win._run_catalog_batch(str(lib), opts)
    assert again.updated == 0 and again.unchanged == 2


def test_the_dialog_sets_the_inlay_fill_only_when_asked(tmp_path):
    from framedraft.batch_catalog_ui import BatchCatalogOptionsDialog
    dlg = BatchCatalogOptionsDialog(None, str(tmp_path), {})
    assert dlg.options().inlay_color is None          # off by default
    assert not dlg._inlay_color_btn.isEnabled()
    dlg._inlay_chk.setChecked(True)
    dlg._inlay_opacity.setValue(70)
    opts = dlg.options()
    assert (opts.inlay_color, opts.inlay_opacity) == ("#3fb0a5", 0.7)
    r = dlg.remembered()
    assert (r["inlay_fill"], r["inlay_color"], r["inlay_opacity_pct"]) == \
        (True, "#3fb0a5", 70)
    dlg.deleteLater()


def test_the_command_line_takes_the_inlay_fill(tmp_path):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "batch_catalog_cli",
        Path(__file__).resolve().parent.parent / "scripts" / "batch_catalog.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    a = cli.parse_args([str(tmp_path), "--inlay-color", "#AA5500",
                        "--inlay-opacity", "60"])
    assert (a.inlay_color, a.inlay_opacity) == ("#aa5500", 0.6)
    assert cli.parse_args([str(tmp_path)]).inlay_color is None
    with pytest.raises(SystemExit):
        cli.parse_args([str(tmp_path), "--inlay-color", "teal"])


def test_a_read_only_design_is_left_alone_and_a_private_one_stays_private(win, library):
    """File ▸ Save refuses a read-only design; the batch replaced it all the
    same, and it came out writable (the 2.3 sweep)."""
    import os
    import stat
    import sys
    a = library / "a.gdraw"
    was = a.read_bytes()
    os.chmod(a, stat.S_IREAD)
    try:
        report = win._run_catalog_batch(
            str(library), BatchCatalogOptions(color="#112233", opacity=0.5))
        assert a.read_bytes() == was and not os.access(a, os.W_OK)
        assert report.updated == 0
        assert any(p.startswith("a.gdraw:") and "read-only" in p for p in report.problems)
        assert not (report.backup_dir / "a.gdraw").exists() if report.backup_dir else True
    finally:
        os.chmod(a, stat.S_IREAD | stat.S_IWRITE)
    if sys.platform != "win32":                 # mode bits are POSIX's
        os.chmod(a, 0o600)
        report = win._run_catalog_batch(
            str(library), BatchCatalogOptions(color="#112233", opacity=0.5))
        assert report.updated == 1
        assert stat.S_IMODE(a.stat().st_mode) == 0o600


# ── A run that sets no fill (2.3.2) ────────────────────────────────────────

def test_a_run_that_sets_no_fill_writes_the_pages_and_leaves_the_designs(win, library):
    """The catalog's frame style fills or hatches the page, so the designs
    need not be touched: no fill is written, no backup made, and an outline
    that does not close is a note, not a failure (its page is line work)."""
    from framedraft.export.gdraw import load_gdraw
    stamps = {n: (library / n).stat().st_mtime_ns for n in ("a.gdraw", "open.gdraw")}
    report = win._run_catalog_batch(str(library), BatchCatalogOptions(color=None))
    assert not report.sets_fill and report.ok
    assert (report.updated, report.unchanged, report.pdfs) == (0, 2, 2)
    assert {p.name for p in (library / "catalog").iterdir()} == {"a.pdf", "open.pdf"}
    for name, stamp in stamps.items():
        assert (library / name).stat().st_mtime_ns == stamp
    assert not (library / "_backup").exists()
    assert load_gdraw(str(library / "a.gdraw"))["front"]["fill"]["visible"] is False
    notes = {v.name: v.notes for v in report.verdicts}
    assert notes["a.gdraw"][0] == "→ a.pdf"                     # no word on a fill
    assert "(outline open in front: line work only)" in notes["open.gdraw"]
    summary = report.summary()
    assert summary.startswith("2 PDFs written to ")
    assert "had the fill" not in summary and "updated" not in summary


def test_the_runs_style_is_the_pages_style(win, library, tmp_path):
    """The saved style by default; the run's own when it names one. A hatched
    page holds more drawing than a line-only one."""
    sizes = {}
    for style in ("outline", "hatched", None):
        out = tmp_path / f"pages-{style}"
        win._run_catalog_batch(str(library), BatchCatalogOptions(
            color=None, out=out, only=("a.gdraw",), frame_style=style))
        sizes[style] = (out / "a.pdf").stat().st_size
    assert sizes["hatched"] > sizes["outline"]
    assert sizes[None] != sizes["outline"]                      # filled, the default


def test_the_summary_of_a_run_without_a_fill(tmp_path):
    r = BatchCatalogReport(pdfs=3, unchanged=3, sets_fill=False, out_dir=tmp_path)
    assert r.summary().splitlines()[0] == f"3 PDFs written to {tmp_path}."
    r = BatchCatalogReport(pdfs=1, updated=1, sets_fill=False, dry_run=True,
                           out_dir=tmp_path)
    assert r.summary().splitlines()[0] == (
        f"Report only, nothing written: 1 PDF would go to {tmp_path}. "
        "1 design would be updated.")


# ── the sweep's findings (2026-12-06) ──────────────────────────────────────

def test_a_run_that_saves_nothing_does_not_say_it_updated_a_design(win, library, tmp_path):
    """With Save off the fill reaches the page and never the file: the
    summary said "1 design updated", and nothing had been written."""
    stamp = (library / "a.gdraw").stat().st_mtime_ns
    report = win._run_catalog_batch(
        str(library), BatchCatalogOptions(out=tmp_path / "pages", save=False))
    assert (library / "a.gdraw").stat().st_mtime_ns == stamp
    first = report.summary().splitlines()[0]
    assert "updated" not in first
    assert "1 design takes the fill on its page only; not saved." in first
    # a run with no fill, whose only change is a Ghost switched off, says the same
    r = BatchCatalogReport(updated=1, pdfs=1, sets_fill=False, saved=False)
    assert r.summary().splitlines()[0] == (
        "1 PDF written. 1 design changed for its page only; not saved.")
    # and a run that saves still says updated
    assert BatchCatalogReport(updated=2, unchanged=1, pdfs=3).summary().startswith(
        "3 PDFs written. 2 designs updated; 1 already had the fill.")


def test_a_design_named_cover_or_back_never_replaces_the_catalogs_covers(win, tmp_path):
    """Its page would be written as cover.pdf in the catalog folder: the
    maker's own cover replaced, and the design bound as the cover."""
    lib = tmp_path / "lib"
    lib.mkdir()
    win._active_ws.add_curve(closed_diamond(0, 0, 40, layer=Layer.OUTLINE))
    assert win._do_save(str(lib / "Cover.gdraw"))
    assert win._do_save(str(lib / "back.gdraw"))
    assert win._do_save(str(lib / "Clare.gdraw"))
    pages = tmp_path / "Spring"
    pages.mkdir()
    (pages / "cover.pdf").write_bytes(b"%PDF-1.4 the maker's own cover")
    report = win._run_catalog_batch(str(lib), BatchCatalogOptions(color=None, out=pages))
    assert (pages / "cover.pdf").read_bytes() == b"%PDF-1.4 the maker's own cover"
    assert not (pages / "back.pdf").exists()
    assert (pages / "Clare.pdf").exists()
    assert report.pdfs == 1
    bad = sorted(report.problems)
    assert len(bad) == 2
    assert bad[0].startswith("Cover.gdraw:") and "taken for a catalog's cover" in bad[0]
    assert bad[1].startswith("back.gdraw:") and "taken for a catalog's back" in bad[1]


def test_the_pdf_folder_follows_the_catalog_folder_unless_another_was_named(tmp_path):
    """The dialog offers the catalog folder, and remembered it as a folder
    named: once the maker chose another catalog folder, the next run still
    wrote into the old one."""
    from framedraft.batch_catalog_ui import BatchCatalogOptionsDialog
    old, new, own = (tmp_path / n for n in ("Spring", "Autumn", "pages"))
    for d in (old, new, own):
        d.mkdir()
    dlg = BatchCatalogOptionsDialog(None, str(tmp_path), {}, catalog_dir=str(old))
    assert dlg.options().out == str(old)
    last = dlg.remembered()
    dlg.deleteLater()
    dlg = BatchCatalogOptionsDialog(None, str(tmp_path), last, catalog_dir=str(new))
    assert dlg.options().out == str(new)                        # it follows
    dlg._out_edit.setText(str(own))                             # a folder of its own
    last = dlg.remembered()
    dlg.deleteLater()
    dlg = BatchCatalogOptionsDialog(None, str(tmp_path), last, catalog_dir=str(old))
    assert dlg.options().out == str(own)                        # is kept
    dlg.deleteLater()
