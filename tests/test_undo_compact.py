"""The history holds each step compact (the 2.3.2 efficiency hunt, D9): a
step was a deep copy of the whole tab, 26 ms and 1.6 MB with an engraving
study on a temple, 162 MB at the limit of 100 steps. A step is now the tab
pickled, and comes back as new objects equal to what was drawn."""
import tracemalloc

import pytest
from PySide6.QtWidgets import QApplication

import framedraft.prefs as prefs_mod
from framedraft.document import ControlPoint, Curve, DimLine, Layer, SplineNode, TextObject
from helpers import arc, circle, closed_diamond


@pytest.fixture()
def win(tmp_path, monkeypatch):
    monkeypatch.setattr(prefs_mod, "_DIR", tmp_path)
    monkeypatch.setattr(prefs_mod, "_FILE", tmp_path / "prefs.json")
    from framedraft.app import MainWindow
    w = MainWindow()
    yield w
    w._dirty = False
    w.close()
    w.deleteLater()
    QApplication.processEvents()


def _dense(n=2000, layer=Layer.ENGRAVING):
    """A closed spline of *n* nodes, each with both handles."""
    import math
    nodes = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = 30 * math.cos(a), 20 * math.sin(a)
        nodes.append(SplineNode(x=x, y=y, cp_in=ControlPoint(x - 0.01, y),
                                cp_out=ControlPoint(x + 0.01, y)))
    return Curve(kind="spline", layer=layer, nodes=nodes, closed=True)


def _drawing(ws):
    ws.add_curve(closed_diamond())
    ws.add_curve(circle(-20, 0, 12))
    ws.add_curve(arc(0, 10, 5, 30, 150))
    ws.add_curve(_dense(200))
    ws.add_dim(DimLine(0, 0, 10, 0, offset=3.0))
    ws.add_text(TextObject(text="GUILD", family="DejaVu Sans", size_mm=4.0,
                           anchor_x=5.0, anchor_y=1.0))


def _state(ws):
    return (list(ws.doc_curves), list(ws.doc_dims), list(ws.doc_texts))


def test_a_step_holds_a_fraction_of_a_deep_copy(win):
    import copy
    ws = win._active_ws
    ws.add_curve(_dense(4000))
    tracemalloc.start()
    try:
        m0 = tracemalloc.get_traced_memory()[0]
        deep = copy.deepcopy(ws.doc_curves)
        m1 = tracemalloc.get_traced_memory()[0]
        ws.push_undo_snapshot()
        m2 = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
    del deep
    assert (m2 - m1) < 0.5 * (m1 - m0)


def test_undo_and_redo_bring_back_equal_new_objects(win):
    ws = win._active_ws
    _drawing(ws)
    before = _state(ws)
    ws.push_undo_snapshot()
    # The live drawing changes in place, as a node drag does.
    ws.doc_curves[0].nodes[1].x += 5.0
    ws.doc_curves[1].radius = 9.0
    ws.doc_texts[0].text = "GUILD 2"
    after = [(c.kind, [(n.x, n.y) for n in c.nodes], c.radius) for c in ws.doc_curves]
    assert ws.undo()
    curves, dims, texts = _state(ws)
    assert curves[0].nodes[1].x == pytest.approx(before[0][0].nodes[1].x - 5.0)
    assert curves[1].radius == 12.0 and texts[0].text == "GUILD"
    assert curves[3] == before[0][3] and curves[3] is not before[0][3]
    assert dims == [DimLine(0, 0, 10, 0, offset=3.0)]
    assert all(c.layer is b.layer for c, b in zip(curves, before[0], strict=True))
    # Every item on the canvas is the restored curve's.
    assert {id(c) for c in curves} == set(ws.scene._curve_items)
    assert ws.redo()
    assert [(c.kind, [(n.x, n.y) for n in c.nodes], c.radius)
            for c in ws.doc_curves] == after
    assert ws.doc_texts[0].text == "GUILD 2"


def test_a_step_is_not_changed_by_a_later_edit(win):
    ws = win._active_ws
    ws.add_curve(closed_diamond())
    ws.push_undo_snapshot()
    ws.doc_curves[0].nodes[0].y = 99.0
    ws.push_undo_snapshot()
    ws.doc_curves[0].nodes[0].y = 77.0
    assert ws.undo() and ws.doc_curves[0].nodes[0].y == 99.0
    assert ws.undo() and ws.doc_curves[0].nodes[0].y == -20.0


def test_a_snapshot_taken_first_and_pushed_later_is_the_state_before(win):
    """The pattern for an edit that may come to nothing: take, try, push."""
    ws = win._active_ws
    ws.add_curve(closed_diamond())
    snap = ws.take_snapshot()
    assert snap["curves"] == ws.doc_curves and snap["curves"][0] is not ws.doc_curves[0]
    ws.doc_curves[0].nodes[0].x = 50.0
    ws.push_undo_state(snap)
    assert ws.undo() and ws.doc_curves[0].nodes[0].x == 0.0


def test_the_ghost_kept_with_a_step_comes_back_with_it(win):
    ws = win._active_ws
    ws.add_curve(closed_diamond())
    seen = []
    ws.on_mirror_restored = seen.append
    ws.push_undo_snapshot()
    ws.undo_stack[-1]["mirror"] = True
    ws.mirror_enabled = False
    assert ws.undo() and seen == [True]
    assert ws.redo() and seen == [True, False]


def test_the_history_keeps_its_limit(win):
    ws = win._active_ws
    ws.add_curve(closed_diamond())
    for k in range(ws.MAX_UNDO + 5):
        ws.push_undo_snapshot()
        ws.doc_curves[0].nodes[0].x = float(k + 1)
    assert len(ws.undo_stack) == ws.MAX_UNDO
    while ws.undo():
        pass
    assert ws.doc_curves[0].nodes[0].x == 5.0
