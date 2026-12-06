"""The fit offered at DXF import for a dense polyline (2.3.2, the efficiency
report's D5).

A DXF polyline came in vertex for vertex: a lens another CAD program or a
tracer wrote point by point arrived as a 2,000-node line curve, and every
drag, fill and measurement on it paid for every vertex (52 frames a second
at 2,000 vertices, 17 at 8,000). The OMA import fits a trace to a few dozen
nodes; the DXF import now offers the same for a straight polyline of
`DENSE_VERTICES` vertices or more, with the fit's guarantee stated and kept:
every vertex within 0.01 mm of the fitted curve, every point of the fitted
curve within 0.01 mm of the polyline. The fewest nodes that keep it."""
import gc
import math
import random

import ezdxf
import numpy as np
import pytest
import shapely
from PySide6.QtWidgets import QApplication

import framedraft.prefs as prefs_mod
from framedraft.document import Curve, Layer, SplineNode
from framedraft.export import dxf_import
from framedraft.export.dxf_import import (DENSE_VERTICES, dense_polylines,
                                          fit_dense_polyline, import_dxf)
from framedraft.geometry import sample_curve

GUARANTEE_MM = 0.01


def _lens_points(n, w=25.0, h=19.0, noise=0.0, seed=2):
    rnd = random.Random(seed)
    return [((w + 1.5 * math.cos(3 * t)) * math.cos(t) + rnd.gauss(0, noise),
             (h + 1.0 * math.sin(5 * t)) * math.sin(t) + rnd.gauss(0, noise))
            for t in (2 * math.pi * k / n for k in range(n))]


def _rounded_rectangle(per_corner=60, w=50.0, h=30.0, r=6.0):
    """Long straight sides between densely sampled corners: a fit that saw
    only the vertices could bow along a side, unseen."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(per_corner):
            a = math.radians(a0 + 90 * k / (per_corner - 1))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _polyline(pts, closed=True, layer=Layer.LENS):
    return Curve(kind="line", layer=layer, closed=closed,
                 nodes=[SplineNode(x=x, y=y) for x, y in pts])


def _two_way_mm(fitted, pts, closed):
    """The farther of: a vertex from the fitted curve; a point of the fitted
    curve (finely sampled) from the polyline. Measured here, independently
    of the engine's own check."""
    seq = np.asarray(pts + ([pts[0]] if closed else []), dtype=float)
    poly = shapely.LineString(seq)
    on_fit = np.asarray([(x, y) for x, y, _ in sample_curve(fitted, 128)])
    out = float(shapely.distance(shapely.points(on_fit), poly).max())
    fit_line = shapely.LineString(on_fit)
    back = float(shapely.distance(shapely.points(np.asarray(pts)), fit_line).max())
    return max(out, back)


# ── the engine ─────────────────────────────────────────────────────────────

def test_only_a_straight_polyline_of_many_vertices_is_offered():
    dense = _polyline(_lens_points(DENSE_VERTICES))
    sparse = _polyline(_lens_points(DENSE_VERTICES - 1))
    a_line = Curve(kind="line", layer=Layer.OUTLINE,
                   nodes=[SplineNode(0, 0), SplineNode(10, 0)])
    a_spline = Curve(kind="spline", layer=Layer.LENS, closed=True,
                     nodes=[SplineNode(x=x, y=y) for x, y in _lens_points(400)])
    assert dense_polylines([sparse, a_line, dense, a_spline]) == [dense]
    assert DENSE_VERTICES == 200


@pytest.mark.parametrize("closed", [True, False])
def test_a_dense_lens_is_fitted_to_a_few_dozen_nodes_within_the_guarantee(closed):
    pts = _lens_points(2000)
    if not closed:
        pts = pts[:1200]
    src = _polyline(pts, closed=closed)
    src.line_weight = 0.8
    fitted = fit_dense_polyline(src)
    assert fitted is not None
    assert fitted.kind == "spline" and fitted.closed is closed
    assert fitted.layer == Layer.LENS and fitted.line_weight == 0.8
    assert len(fitted.nodes) <= 80                 # from 2000 (1200) vertices
    assert _two_way_mm(fitted, pts, closed) <= GUARANTEE_MM + 1e-6
    # the ends of an open polyline stay where they were
    if not closed:
        assert (fitted.nodes[0].x, fitted.nodes[0].y) == pytest.approx(pts[0], abs=1e-9)
        assert (fitted.nodes[-1].x, fitted.nodes[-1].y) == pytest.approx(pts[-1], abs=1e-9)
    assert src.kind == "line" and len(src.nodes) == len(pts)    # the source untouched


def test_a_long_straight_side_does_not_bow_between_its_vertices():
    pts = _rounded_rectangle()
    fitted = fit_dense_polyline(_polyline(pts))
    assert fitted is not None and len(fitted.nodes) < 40
    assert _two_way_mm(fitted, pts, True) <= GUARANTEE_MM + 1e-6


def test_coordinates_rounded_to_a_hundredth_still_keep_the_guarantee():
    """A DXF written with two decimals: the first fit at the guarantee
    itself misses it (rounding steps), and a tighter one is taken."""
    pts = [(round(x, 2), round(y, 2)) for x, y in _lens_points(1500)]
    fitted = fit_dense_polyline(_polyline(pts))
    assert fitted is not None and len(fitted.nodes) < len(pts) // 3
    assert _two_way_mm(fitted, pts, True) <= GUARANTEE_MM + 1e-6


def test_a_polyline_no_fit_can_improve_is_kept_as_drawn():
    # every vertex a corner: the fit would have a node for each
    zigzag = _polyline([(0.5 * i, 2.0 if i % 2 else 0.0) for i in range(300)],
                       closed=False)
    assert fit_dense_polyline(zigzag) is None
    # tracer noise larger than the guarantee: no smooth curve keeps it
    noisy = _polyline(_lens_points(1500, noise=0.012))
    assert fit_dense_polyline(noisy) is None


# ── the import, through the window ─────────────────────────────────────────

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
    gc.collect()


def _dxf(tmp_path, polylines, name="dense.dxf"):
    """A DXF in millimeters: each (points, layer) as a closed LWPOLYLINE, in
    DXF coordinates (y up), and one plain LINE beside them."""
    doc = ezdxf.new()
    doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    for pts, layer in polylines:
        msp.add_lwpolyline([(x, -y) for x, y in pts], close=True,
                           dxfattribs={"layer": layer})
    msp.add_line((-40, 30), (40, 30), dxfattribs={"layer": "REF"})
    path = str(tmp_path / name)
    doc.saveas(path)
    return path


def _answer(win, monkeypatch, answer, asked):
    def ask(n, most):
        asked.append((n, most))
        return answer
    monkeypatch.setattr(win, "_ask_dxf_fit", ask)


def test_the_import_offers_the_fit_and_fits_on_yes(win, tmp_path, monkeypatch):
    lens = _lens_points(2000)
    outline = [(1.3 * x, 1.3 * y) for x, y in _lens_points(2400)]
    path = _dxf(tmp_path, [(lens, "LENS"), (outline, "OUTLINE")])
    asked = []
    _answer(win, monkeypatch, "fit", asked)
    win._import_dxf(path)
    assert asked == [(2, 2400)]                    # one question for the file
    ws = win._active_ws
    by_layer = {c.layer: c for c in ws.doc_curves}
    for layer, pts in ((Layer.LENS, lens), (Layer.OUTLINE, outline)):
        c = by_layer[layer]
        assert c.kind == "spline" and len(c.nodes) <= 80
        assert _two_way_mm(c, pts, True) <= GUARANTEE_MM + 1e-6
    ref = by_layer[Layer.REF]
    assert ref.kind == "line" and len(ref.nodes) == 2    # a plain line is a line
    msg = win._status.currentMessage()
    assert "Fitted 2 dense polylines" in msg and "0.01 mm" in msg
    # one undo takes the whole import away, fitted curves and all
    win._undo()
    assert ws.doc_curves == []


def test_keep_every_vertex_imports_the_polyline_as_drawn(win, tmp_path, monkeypatch):
    lens = _lens_points(2000)
    asked = []
    _answer(win, monkeypatch, "keep", asked)
    win._import_dxf(_dxf(tmp_path, [(lens, "LENS")]))
    assert asked == [(1, 2000)]
    c = next(c for c in win._active_ws.doc_curves if c.layer == Layer.LENS)
    assert c.kind == "line" and len(c.nodes) == 2000
    assert "Fitted" not in win._status.currentMessage()


def test_cancel_imports_nothing(win, tmp_path, monkeypatch):
    asked = []
    _answer(win, monkeypatch, None, asked)
    depth = len(win._undo_stack)
    win._import_dxf(_dxf(tmp_path, [(_lens_points(2000), "LENS")]))
    assert asked and win._active_ws.doc_curves == []
    assert len(win._undo_stack) == depth            # no step for nothing


def test_a_file_without_a_dense_polyline_asks_nothing(win, tmp_path, monkeypatch):
    def never(*_a):
        raise AssertionError("asked about a file with no dense polyline")
    monkeypatch.setattr(win, "_ask_dxf_fit", never)
    win._import_dxf(_dxf(tmp_path, [(_lens_points(DENSE_VERTICES - 1), "LENS")]))
    c = next(c for c in win._active_ws.doc_curves if c.layer == Layer.LENS)
    assert c.kind == "line" and len(c.nodes) == DENSE_VERTICES - 1


def test_a_polyline_the_fit_cannot_hold_is_kept_and_named(win, tmp_path, monkeypatch):
    zig = [(0.5 * i - 75, 2.0 if i % 2 else 0.0) for i in range(300)]
    path = _dxf(tmp_path, [(_lens_points(2000), "LENS"), (zig, "OUTLINE")])
    _answer(win, monkeypatch, "fit", [])
    win._import_dxf(path)
    by_layer = {c.layer: c for c in win._active_ws.doc_curves}
    assert by_layer[Layer.LENS].kind == "spline"
    assert by_layer[Layer.OUTLINE].kind == "line" and len(by_layer[Layer.OUTLINE].nodes) == 300
    msg = win._status.currentMessage()
    assert "Fitted 1 dense polyline" in msg and "kept as drawn" in msg


def test_the_engine_alone_still_brings_a_polyline_in_vertex_for_vertex(tmp_path):
    """import_dxf itself changes nothing: the offer is the window's, so a
    script or a test reading a DXF gets the file's own vertices."""
    curves, _notes = import_dxf(_dxf(tmp_path, [(_lens_points(2000), "LENS")]),
                                Layer.OUTLINE, "front")
    lens = next(c for c in curves if c.layer == Layer.LENS)
    assert lens.kind == "line" and len(lens.nodes) == 2000
    assert dxf_import.dense_polylines(curves) == [lens]
