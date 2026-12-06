"""A wait cursor over the work the window cannot paint through (2.3.2,
`framedraft/busy.py`): a look that really changes at Preferences ▸ OK, the
binding of Export Catalog, the Offset of a dense curve. Before it, nothing
in the program said it was working. The cursor is put back however the work
ends, and it is never up while a dialog asks something."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

import framedraft.prefs as prefs_mod
from framedraft.busy import busy_cursor
from framedraft.document import Layer
from helpers import circle, closed_diamond, spline

WAIT = Qt.CursorShape.WaitCursor


def _shape():
    """The override cursor's shape, or None when there is none."""
    cursor = QApplication.overrideCursor()
    return cursor.shape() if cursor is not None else None


@pytest.fixture(autouse=True)
def no_cursor_left_behind():
    assert _shape() is None
    yield
    assert _shape() is None, "an override cursor was left up"


# ── the cursor itself ──────────────────────────────────────────────────────

def test_the_wait_cursor_is_up_for_the_block_and_no_longer():
    with busy_cursor():
        assert _shape() == WAIT
        with busy_cursor():                         # work inside work
            assert _shape() == WAIT
        assert _shape() == WAIT
    assert _shape() is None


def test_the_cursor_is_put_back_when_the_work_fails():
    with pytest.raises(RuntimeError):
        with busy_cursor():
            raise RuntimeError("the work failed")
    assert _shape() is None


def test_work_too_short_to_wait_for_shows_no_cursor():
    with busy_cursor(when=False):
        assert _shape() is None


# ── where it is used ───────────────────────────────────────────────────────

@pytest.fixture()
def win(tmp_path, monkeypatch):
    monkeypatch.setattr(prefs_mod, "_DIR", tmp_path / "prefs")
    monkeypatch.setattr(prefs_mod, "_FILE", tmp_path / "prefs" / "prefs.json")
    (tmp_path / "prefs").mkdir()
    from framedraft.app import MainWindow
    monkeypatch.setattr(MainWindow, "_AUTOSAVE_DIR", tmp_path / "autosave")
    w = MainWindow()
    QApplication.processEvents()
    yield w
    w._dirty = False
    w.close()
    w.deleteLater()
    QApplication.processEvents()


def _prefs_as_the_dialog_gives_them(win) -> dict:
    from framedraft.app import SettingsDialog
    current = {**win._prefs, "dark_mode": win._dark_mode,
               "default_line_weight": win._default_line_weight,
               "toolbar": dict(win._toolbar_prefs),
               "hotkeys": dict(win._hotkey_prefs)}
    dlg = SettingsDialog(current, win)
    try:
        return dlg.to_prefs()
    finally:
        dlg.deleteLater()


def test_preferences_ok_waits_while_the_look_is_applied_and_not_while_it_asks(
        win, monkeypatch):
    seen = {}
    real_refresh = win._refresh_theme_dependents

    def refresh():
        seen["restyle"] = _shape()
        real_refresh()
    monkeypatch.setattr(win, "_refresh_theme_dependents", refresh)

    def ask():
        seen["question"] = _shape()
        return False
    monkeypatch.setattr(win, "_ask_apply_to_open_design", ask)
    win._workspaces[0].add_curve(closed_diamond(0, 0, 40))     # a design is open
    p = _prefs_as_the_dialog_gives_them(win)
    p["stock_width_mm"] = float(p["stock_width_mm"]) + 5.0     # a change it asks about
    p["dark_mode"] = not win._dark_mode                        # and a real change of look
    win._apply_settings(p)
    assert seen == {"restyle": WAIT, "question": None}
    assert _shape() is None


def test_export_catalog_waits_while_it_binds(win, tmp_path, monkeypatch):
    from pypdf import PdfWriter
    from framedraft.catalog_ui import CatalogDialog
    from framedraft.export import catalog_book as book
    folder = tmp_path / "Spring"
    folder.mkdir()
    for name in ("a.pdf", "b.pdf"):
        w = PdfWriter()
        w.add_blank_page(width=595, height=420)
        with open(folder / name, "wb") as f:
            w.write(f)
    win._prefs["catalog"] = {**prefs_mod.DEFAULTS["catalog"], "folder": str(folder)}
    dlg = CatalogDialog(win)
    seen = []
    real = book.combine

    def combine(*a, **k):
        seen.append(_shape())
        return real(*a, **k)
    monkeypatch.setattr(book, "combine", combine)
    out = tmp_path / "book.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *_a, **_k: (str(out), "")))
    dlg._export_btn.click()
    assert seen == [WAIT] and out.exists() and _shape() is None

    # a binding that fails: the cursor is back before the message is shown
    def fails(*_a, **_k):
        raise OSError("the disk is full")
    monkeypatch.setattr(book, "combine", fails)
    shown = []
    monkeypatch.setattr(QMessageBox, "critical",
                        staticmethod(lambda *_a: shown.append(_shape())))
    dlg._export_btn.click()
    assert shown == [None]
    dlg.deleteLater()


def test_the_offset_of_a_dense_curve_waits_and_a_plain_one_does_not(monkeypatch):
    import math
    import framedraft.geometry as geometry
    from framedraft.tools.offset import OffsetTool
    seen = []
    real = geometry.offset_curve

    def offset_curve(curve, d):
        seen.append(_shape())
        return real(curve, d)
    monkeypatch.setattr(geometry, "offset_curve", offset_curve)

    def ellipse(n):
        return spline([(30 * math.cos(2 * math.pi * k / n),
                        20 * math.sin(2 * math.pi * k / n)) for k in range(n)],
                      closed=True, layer=Layer.LENS)
    dense = ellipse(320)
    plain = closed_diamond(0, 0, 20, layer=Layer.LENS)
    # Since 2.3.2's numpy fit a 240-node curve is offset in 75 ms, before a
    # cursor could be seen; it flickered at each keystroke of the distance.
    middling = ellipse(240)
    tool = OffsetTool()
    for curve, expected in ((dense, WAIT), (plain, None), (middling, None)):
        tool._source_curve = curve
        tool._forget_result()
        off, why_not, _ = tool._offset_for(1.0)
        assert off is not None and why_not is None
        assert seen.pop() == expected
        assert _shape() is None
    # an offset that is refused puts the cursor back too
    tool._source_curve = dense
    tool._forget_result()
    off, why_not, out_of_range = tool._offset_for(-500.0)
    assert off is None and why_not and _shape() is None
    # a circle is worked out at once, whatever its size
    tool._source_curve = circle(0, 0, 30)
    tool._forget_result()
    assert tool._offset_for(1.0)[0] is not None and seen.pop() is None
