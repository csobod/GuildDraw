"""The fills are held still while a design is loaded, and built once
(2.3.2, `FrameScene.fills_held`, `MainWindow._load_ws_data`).

A load clears the scene, sets each layer's state and the Ghost, adds the
curves, then sets each fill's color, opacity and material. Every one of
those steps asks the scene for a rebuild, and a fill left on by the design
before answered each of them: the Frame Fill was computed 25 times for one
open, against a scene half loaded. Held, each fill is rebuilt once, from the
scene as loaded, and what the window shows afterwards is what it showed
before the hold existed.
"""
import pytest
from PySide6.QtWidgets import QApplication

import framedraft.canvas.scene as scene_mod
import framedraft.prefs as prefs_mod
from framedraft.document import Layer, MirrorAxis
from helpers import circle, closed_diamond, line, spline


@pytest.fixture(scope="module")
def win(tmp_path_factory):
    root = tmp_path_factory.mktemp("fill_hold")
    mp = pytest.MonkeyPatch()
    mp.setattr(prefs_mod, "_DIR", root)
    mp.setattr(prefs_mod, "_FILE", root / "prefs.json")
    from framedraft.app import MainWindow
    mp.setattr(MainWindow, "_AUTOSAVE_DIR", root / "autosave")
    w = MainWindow()
    QApplication.processEvents()
    yield w
    w._dirty = False
    w.close()
    w.deleteLater()
    QApplication.processEvents()
    mp.undo()


# ── the designs ────────────────────────────────────────────────────────────

_ON = {"fill": {"visible": True, "color": "#2a6099", "opacity": 0.5},
       "lens_fill": {"visible": True}, "inlay_fill": {"visible": True}}


def _layers(**hidden_or_locked) -> dict:
    """Every layer's state, as a saved design carries it."""
    out = {name: {"visible": True, "locked": False}
           for name in ("OUTLINE", "LENS", "DRILL", "SCULPT", "COMPONENT",
                        "REF", "INLAY")}
    out.update(hidden_or_locked)
    return out


def _design(curves, on=True, **layers) -> dict:
    """What a file hands the loader: the layers' states, the Ghost (off: the
    whole frame is drawn), the curves and the fills."""
    return {"layers": _layers(**layers), "mirror": MirrorAxis(enabled=False),
            "curves": curves, **(_ON if on else {})}


def _front(r=40.0, dx=15.0):
    """A closed outline, two lenses and one inlay body."""
    return [closed_diamond(0, 0, r, layer=Layer.OUTLINE),
            circle(-dx, 0, 9), circle(dx, 0, 9),
            closed_diamond(0, r * 0.7, 3, layer=Layer.INLAY)]


def _open_front():
    """The same, its outline left open: no fill can close."""
    return [spline([(0, -40), (40, 0), (0, 40), (-40, 0)], closed=False,
                   layer=Layer.OUTLINE),
            circle(-15, 0, 9), circle(15, 0, 9)]


DESIGNS = {
    "filled":        lambda: _design(_front()),
    "filled, other": lambda: _design(_front(46.0, 17.0)),
    "unfilled":      lambda: _design(_front(44.0, 16.0), on=False),
    "filled, open":  lambda: _design(_open_front()),
    "filled, empty": lambda: _design([line([(0, 0), (5, 5)])]),
    "filled, outline hidden": lambda: _design(
        _front(38.0, 14.0), OUTLINE={"visible": False, "locked": False}),
    "filled, lenses hidden": lambda: _design(
        _front(42.0, 15.0), LENS={"visible": False, "locked": True}),
    # an older file: no layer states, no Ghost record
    "filled, bare":  lambda: {"curves": _front(41.0, 15.0), **_ON},
}


def _state(ws) -> dict:
    """Everything about the fills a maker or a save could tell apart."""
    s = ws.scene
    frame = s._fill_item
    return {
        "ws": (ws.fill_visible, ws.lens_fill_visible, ws.inlay_fill_visible),
        "on": (s._fill_visible, s._lens_fill_visible, s._inlay_fill_visible),
        "paused": sorted(s._fills_paused),
        "frame shown": frame is not None and frame.isVisible(),
        "frame path": frame.path() if frame is not None and frame.isVisible() else None,
        "lens paths": [it.path() for it in s._lens_fill_items],
        "inlay paths": [it.path() for it in s._inlay_fill_items],
        "brush": frame.brush().color().name() if frame is not None else None,
    }


def _truly_paused(ws) -> list:
    """The fills that are on, with their layer shown, and do not close."""
    s = ws.scene
    out = []
    for kind, on, layer, compute in (
            ("frame", s._fill_visible, Layer.OUTLINE, s._compute_fill),
            ("lens", s._lens_fill_visible, Layer.LENS, s._compute_lens_fill),
            ("inlay", s._inlay_fill_visible, Layer.INLAY, s._compute_inlay_fill)):
        if not on:
            continue
        status = compute()[1]
        if status != "ok" and not (status == "empty"
                                   and not s.is_layer_visible(layer)):
            out.append(kind)
    return sorted(out)


def _load(win, ws, design, loader=None):
    (loader or win._load_ws_data)(ws, DESIGNS[design]())
    QApplication.processEvents()            # the scene's own deferred rebuild
    return _state(ws)


def _count(monkeypatch) -> dict:
    """Count each fill's computations from here on."""
    n = {"frame": 0, "lens": 0, "inlay": 0}
    for kind, name in (("frame", "_compute_fill"), ("lens", "_compute_lens_fill"),
                       ("inlay", "_compute_inlay_fill")):
        real = getattr(scene_mod.FrameScene, name)

        def counted(self, _real=real, _kind=kind):
            n[_kind] += 1
            return _real(self)
        monkeypatch.setattr(scene_mod.FrameScene, name, counted)
    return n


# ── once ───────────────────────────────────────────────────────────────────

def test_a_design_opened_over_a_filled_one_builds_each_fill_once(win, monkeypatch):
    ws = win._workspaces[0]
    _load(win, ws, "filled")
    n = _count(monkeypatch)
    after = _load(win, ws, "filled, other")
    assert n == {"frame": 1, "lens": 1, "inlay": 1}
    assert after["frame shown"] and after["paused"] == []
    assert after["frame path"] == ws.scene._compute_fill()[0]   # of the new design
    assert len(after["lens paths"]) == 2 and len(after["inlay paths"]) == 1


def test_the_steps_of_a_load_asked_many_times(win, monkeypatch):
    """What the hold is for: the same load, not held, computes the Frame
    Fill several times over."""
    ws = win._workspaces[0]
    _load(win, ws, "filled")
    n = _count(monkeypatch)
    _load(win, ws, "filled, other", loader=win._load_ws_data_steps)
    assert n["frame"] > 3


def test_a_design_opened_over_an_unfilled_one_builds_each_fill_once(win, monkeypatch):
    ws = win._workspaces[0]
    _load(win, ws, "unfilled")
    n = _count(monkeypatch)
    after = _load(win, ws, "filled")
    assert n == {"frame": 1, "lens": 1, "inlay": 1}
    assert after["frame shown"] and after["ws"] == (True, True, True)


def test_a_design_with_no_fill_on_builds_none(win, monkeypatch):
    ws = win._workspaces[0]
    _load(win, ws, "filled")
    n = _count(monkeypatch)
    after = _load(win, ws, "unfilled")
    assert n == {"frame": 0, "lens": 0, "inlay": 0}
    assert not after["frame shown"] and after["on"] == (False, False, False)
    assert after["lens paths"] == [] and after["inlay paths"] == []


# ── the same picture as before ─────────────────────────────────────────────

@pytest.mark.parametrize("before", ["filled", "unfilled", "filled, open"])
@pytest.mark.parametrize("design", list(DESIGNS))
def test_held_or_not_the_window_ends_the_same(win, before, design):
    """Each design opened over each kind of design before it, held and step
    by step as it was: the same fills on, paused and shown, the same paths."""
    ws = win._workspaces[0]
    _load(win, ws, before)
    held = _load(win, ws, design)
    _load(win, ws, before)
    stepped = _load(win, ws, design, loader=win._load_ws_data_steps)
    # The fills paused are compared apart: a note the scene keeps so that it
    # tells the maker once, which nothing else reads.
    paused_held, paused_stepped = held.pop("paused"), stepped.pop("paused")
    assert held == stepped
    # Held, the note is the same or one short: step by step, the half-loaded
    # scene could note a fill as paused while it was empty (the lens fill,
    # before its layer was hidden) and never clear it. Such a note is not a
    # fill that fails to close, and every fill that does fail is noted.
    assert set(paused_held) <= set(paused_stepped)
    truly = set(_truly_paused(ws))
    assert not (set(paused_stepped) - set(paused_held)) & truly
    assert truly <= set(paused_held)


def test_a_fill_that_cannot_close_is_paused_and_said_once_with_the_reason(win):
    """Step by step, the half-loaded scene paused the fill as "no OUTLINE"
    before the curves were in. Held, the one rebuild sees the design as
    loaded, and the status bar gives the true reason."""
    ws = win._workspaces[0]
    win._ws_tab_widget.setCurrentIndex(0)
    _load(win, ws, "filled")
    said = []
    real = ws.scene.fill_auto_disabled
    ws.scene.fill_auto_disabled = lambda status: said.append(status) or real(status)
    try:
        after = _load(win, ws, "filled, open")
    finally:
        ws.scene.fill_auto_disabled = real
    assert said == ["leak"]
    assert after["on"][0] and "frame" in after["paused"] and not after["frame shown"]


# ── the hold itself ────────────────────────────────────────────────────────

def test_rebuilds_asked_for_in_a_hold_are_done_once_at_its_end(win, monkeypatch):
    ws = win._workspaces[0]
    _load(win, ws, "filled")
    s = ws.scene
    n = _count(monkeypatch)
    with s.fills_held():
        with s.fills_held():                        # a hold inside a hold
            s.set_layer_visible(Layer.DRILL, False)
            s.set_layer_visible(Layer.DRILL, True)
            s.rebuild_fill()
            s.refresh_curve(next(c for c in ws.doc_curves if c.layer == Layer.LENS))
        assert n == {"frame": 0, "lens": 0, "inlay": 0}     # the inner end: still held
    assert n == {"frame": 1, "lens": 1, "inlay": 1}
    QApplication.processEvents()                    # and nothing left on the timer
    assert n == {"frame": 1, "lens": 1, "inlay": 1}


def test_a_fill_switched_on_in_a_hold_is_answered_on_the_spot(win, monkeypatch):
    """The caller needs the answer (ok, or why not), so a fill turned on
    during a hold is resolved there, and then owes no rebuild."""
    ws = win._workspaces[0]
    _load(win, ws, "unfilled")
    s = ws.scene
    n = _count(monkeypatch)
    with s.fills_held():
        s.set_layer_visible(Layer.DRILL, True)      # a rebuild owed, in passing
        assert s.set_fill_visible(True) == "ok"
        assert s._fill_item.isVisible()
    assert n["frame"] == 1
    s.set_fill_visible(False)
    # and one that cannot close is refused there, as it is outside a hold
    _load(win, ws, "unfilled")
    ws.add_curve(line([(100, 100), (120, 100)], layer=Layer.OUTLINE))
    with s.fills_held():
        assert s.set_fill_visible(True) == "leak"
    assert not s._fill_visible


def test_a_hold_ends_though_the_load_fails(win):
    ws = win._workspaces[0]
    s = ws.scene
    with pytest.raises(RuntimeError):
        with s.fills_held():
            raise RuntimeError("the load failed")
    assert s._fills_hold == 0
    _load(win, ws, "filled")
    assert ws.scene._fill_item.isVisible()
