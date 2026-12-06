"""The temples' blank link (2.3.2): the Stock Blank of Temple R and Temple L
is one size while linked, which a new design is; the switch sits in the Stock
Blank section on the temple tabs only, and its state travels in the .gdraw.
A file whose two temple blanks differ opens unlinked."""
import json
import zipfile

import pytest
from PySide6.QtWidgets import QApplication

import framedraft.prefs as prefs_mod
from framedraft.document import Layer
from helpers import closed_diamond


@pytest.fixture()
def win(tmp_path, monkeypatch):
    monkeypatch.setattr(prefs_mod, "_DIR", tmp_path)
    monkeypatch.setattr(prefs_mod, "_FILE", tmp_path / "prefs.json")
    from framedraft.app import MainWindow
    w = MainWindow()
    QApplication.processEvents()
    yield w
    w._dirty = False
    w.close()
    w.deleteLater()
    QApplication.processEvents()


def _tab(win, i):
    win._ws_tab_widget.setCurrentIndex(i)
    QApplication.processEvents()
    return win._active_ws


def _shown(win) -> bool:
    return not win._temple_link_btn.isHidden()


def test_a_new_design_is_linked_and_the_other_temple_follows(win):
    right, left = win._workspaces[1], win._workspaces[2]
    assert win._temple_blanks_linked
    _tab(win, 1)
    win._dirty = False
    win._stock_w_spin.setValue(155.0)
    win._stock_h_spin.setValue(24.0)
    assert (left.stock_w, left.stock_h) == (155.0, 24.0)
    assert (left.stock_guide.width_mm, left.stock_guide.height_mm) == (155.0, 24.0)
    assert left.scene.fill_blank_width() == 155.0      # the swatch's scale too
    assert win._dirty
    # and from the left
    _tab(win, 2)
    assert win._stock_w_spin.value() == 155.0          # the sidebar shows it
    win._stock_w_spin.setValue(160.0)
    assert right.stock_w == 160.0 and right.stock_guide.width_mm == 160.0


def test_the_front_and_the_component_are_no_part_of_it(win):
    front, right, left, component = win._workspaces
    before = (right.stock_w, right.stock_h, left.stock_w, left.stock_h)
    _tab(win, 0)
    win._stock_w_spin.setValue(181.0)
    _tab(win, 3)
    win._stock_w_spin.setValue(12.0)
    assert (right.stock_w, right.stock_h, left.stock_w, left.stock_h) == before
    assert front.stock_w == 181.0 and component.stock_w == 12.0


def test_the_switch_shows_on_the_temple_tabs_only(win):
    win.show()
    QApplication.processEvents()
    for i, want in ((0, False), (1, True), (2, True), (3, False)):
        _tab(win, i)
        assert _shown(win) is want, i
    assert win._temple_link_btn.isChecked()
    assert win._temple_link_btn.text() == "Linked"


def test_unlinked_each_temple_keeps_its_own(win):
    right, left = win._workspaces[1], win._workspaces[2]
    _tab(win, 1)
    win._dirty = False
    win._temple_link_btn.click()
    assert not win._temple_blanks_linked
    assert win._temple_link_btn.text() == "Unlinked"
    assert win._dirty                                   # saved with the design
    win._stock_w_spin.setValue(150.0)
    assert right.stock_w == 150.0 and left.stock_w == 170.0


def test_linking_again_gives_the_other_temple_this_tabs_size(win):
    right, left = win._workspaces[1], win._workspaces[2]
    _tab(win, 1)
    win._temple_link_btn.click()                        # off
    win._stock_w_spin.setValue(150.0)
    _tab(win, 2)
    win._stock_h_spin.setValue(22.0)
    assert (right.stock_w, right.stock_h) == (150.0, 30.0)
    assert (left.stock_w, left.stock_h) == (170.0, 22.0)
    win._temple_link_btn.click()                        # on, from Temple L
    assert win._temple_blanks_linked
    assert (right.stock_w, right.stock_h) == (170.0, 22.0)   # L's, no dialog
    assert right.stock_guide.width_mm == 170.0
    said = win._status.currentMessage()
    assert "Temple R" in said and "170 × 22 mm" in said


def test_the_link_travels_in_the_file(win, tmp_path):
    right, left = win._workspaces[1], win._workspaces[2]
    right.add_curve(closed_diamond(0, 0, 40, layer=Layer.OUTLINE))
    _tab(win, 1)
    win._temple_link_btn.click()                        # off
    win._stock_w_spin.setValue(150.0)
    path = str(tmp_path / "apart.gdraw")
    win._do_save_gdraw(path)
    with zipfile.ZipFile(path) as zf:
        assert json.loads(zf.read("manifest.json"))["temple_blanks_linked"] is False
    win._dirty = False
    win._new()
    assert win._temple_blanks_linked                    # a new design is linked
    assert right.stock_w == left.stock_w == 170.0
    win._open_gdraw(path, remember=False)
    assert not win._temple_blanks_linked
    assert (right.stock_w, left.stock_w) == (150.0, 170.0)
    _tab(win, 1)
    assert not win._temple_link_btn.isChecked()


def test_unlinked_but_alike_stays_unlinked(win, tmp_path):
    """The maker set them apart; that the sizes happen to agree is no
    reason to link them again on open."""
    _tab(win, 1)
    win._temple_link_btn.click()
    path = str(tmp_path / "alike.gdraw")
    win._do_save_gdraw(path)
    win._dirty = False
    win._new()
    win._open_gdraw(path, remember=False)
    assert not win._temple_blanks_linked


def test_a_file_from_before_the_link_decides_by_match(win, tmp_path):
    from framedraft.export.gdraw import load_gdraw, save_gdraw
    right, left = win._workspaces[1], win._workspaces[2]

    def older_file(name, left_w):
        """A .gdraw with no word on the link: what 2.3.0 wrote."""
        win._new()
        win._temple_blanks_linked = False               # so the sizes may differ
        win._set_guide_sizes(right, (165.0, 28.0))
        win._set_guide_sizes(left, (left_w, 28.0))
        tabs = ("front", "temple_r", "temple_l", "component")
        data = {t: win._ws_to_data_dict(ws) for t, ws in zip(tabs, win._workspaces, strict=True)}
        path = str(tmp_path / name)
        save_gdraw(data, path)                          # no link passed
        assert load_gdraw(path)["temple_blanks_linked"] is None
        win._dirty = False
        win._new()
        return path

    win._open_gdraw(older_file("same.gdraw", 165.0), remember=False)
    assert win._temple_blanks_linked
    assert (right.stock_w, left.stock_w) == (165.0, 165.0)

    win._open_gdraw(older_file("differ.gdraw", 140.0), remember=False)
    assert not win._temple_blanks_linked                # never overwritten unasked
    assert (right.stock_w, left.stock_w) == (165.0, 140.0)
    assert not win._dirty                               # and opening changed nothing


def test_a_file_that_says_linked_but_differs_opens_unlinked(win, tmp_path):
    from framedraft.export.gdraw import save_gdraw
    right, left = win._workspaces[1], win._workspaces[2]
    win._temple_blanks_linked = False
    win._set_guide_sizes(right, (165.0, 28.0))
    win._set_guide_sizes(left, (140.0, 28.0))
    tabs = ("front", "temple_r", "temple_l", "component")
    data = {t: win._ws_to_data_dict(ws) for t, ws in zip(tabs, win._workspaces, strict=True)}
    path = str(tmp_path / "odd.gdraw")
    save_gdraw(data, path, temple_blanks_linked=True)
    win._dirty = False
    win._new()
    win._open_gdraw(path, remember=False)
    assert not win._temple_blanks_linked
    assert (right.stock_w, left.stock_w) == (165.0, 140.0)


def test_preferences_still_set_both_temple_blanks(win, monkeypatch):
    """Preferences ▸ Temple blank is one preference for both tabs, linked or
    not, from whichever tab is open."""
    right, left = win._workspaces[1], win._workspaces[2]
    monkeypatch.setattr(win, "_ask_apply_to_open_design", lambda: True)
    for active, linked in ((0, True), (1, True), (2, False)):
        _tab(win, active)
        win._temple_blanks_linked = linked
        new = dict(win._prefs)
        new["temple_stock_width_mm"] = win._prefs["temple_stock_width_mm"] + 5.0
        new["temple_stock_height_mm"] = win._prefs["temple_stock_height_mm"] + 1.0
        win._apply_settings(new)
        want = (new["temple_stock_width_mm"], new["temple_stock_height_mm"])
        assert (right.stock_w, right.stock_h) == want, (active, linked)
        assert (left.stock_w, left.stock_h) == want, (active, linked)
        assert win._temple_blanks_linked is linked


def _temple_svg(win, tmp_path, size):
    """A temple drawn on Temple R with a blank of *size*, exported as an SVG
    (which names its tab), then a new design."""
    right = win._workspaces[1]
    right.add_curve(closed_diamond(0, 0, 40, layer=Layer.OUTLINE))
    win._temple_blanks_linked = False
    win._set_guide_sizes(right, size)
    path = str(tmp_path / "temple.svg")
    win._do_save_svg(path, ws=right, export=True)
    win._dirty = False
    win._new()
    return path


def test_a_temple_opened_from_an_svg_is_linked_only_if_the_blanks_agree(win, tmp_path):
    """The other temple starts empty, at the shipped blank: linked when the
    drawn temple's blank is that size, unlinked when it is not, as any
    design whose two blanks differ (the maker's ruling, 2026-12-06)."""
    right, left = win._workspaces[1], win._workspaces[2]
    default = (left.stock_w, left.stock_h)
    win._open_path(_temple_svg(win, tmp_path, (158.0, 26.0)))
    assert win._active_ws is right and right.doc_curves and not left.doc_curves
    assert (right.stock_w, right.stock_h) == (158.0, 26.0)
    assert (left.stock_w, left.stock_h) == default
    assert not win._temple_blanks_linked
    win._dirty = False
    win._new()
    win._open_path(_temple_svg(win, tmp_path, default))
    assert win._temple_blanks_linked


def test_linking_from_the_empty_temple_gives_it_the_drawn_ones_size(win, tmp_path):
    """Linking from the empty temple's tab gave the drawn temple the empty
    one's shipped size. The empty temple takes the drawn one's, from either
    tab; between two drawn temples, or two empty ones, the tab you are on
    gives its size, as before."""
    right, left = win._workspaces[1], win._workspaces[2]
    win._open_path(_temple_svg(win, tmp_path, (158.0, 26.0)))
    _tab(win, 2)                                        # the empty one
    win._temple_link_btn.click()
    assert win._temple_blanks_linked
    assert (right.stock_w, right.stock_h) == (158.0, 26.0)   # the drawn one kept
    assert (left.stock_w, left.stock_h) == (158.0, 26.0)
    assert left.stock_guide.width_mm == 158.0
    said = win._status.currentMessage()
    assert "Temple L now 158 × 26 mm, as Temple R" in said
    assert win._stock_w_spin.value() == 158.0           # this tab's sidebar shows it
