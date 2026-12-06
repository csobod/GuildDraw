"""The fit engine's inner loops on numpy (2.3.2, the efficiency report's D6).

An Offset spent 1.2 ms a node in `fitting.py`'s plain-Python arithmetic: half
a second at 400 nodes and two at 1,600, on the window's thread. A long span
is now worked as one array; a short one, where numpy's cost a call is more
than the loop's, stays a list. Both do the same arithmetic in the same order,
so the fit is the one it was (`test_fitting.py` and the rest of the suite
hold the fits themselves, unchanged)."""
import math
import random
import time

import pytest

import framedraft.fitting as fitting
from framedraft.fitting import fit_curve


def _trace(n, noise=0.0, seed=5):
    """A lens-like closed trace of *n* points, with tracer noise if asked."""
    rnd = random.Random(seed)
    return [((25 + 2 * math.cos(3 * t)) * math.cos(t) + rnd.gauss(0, noise),
             (19 + 1.5 * math.sin(5 * t)) * math.sin(t) + rnd.gauss(0, noise))
            for t in (2 * math.pi * k / n for k in range(n))]


def _coords(curve):
    out = []
    for nd in curve.nodes:
        out.append((nd.x, nd.y))
        out.append((nd.cp_in.x, nd.cp_in.y) if nd.cp_in else None)
        out.append((nd.cp_out.x, nd.cp_out.y) if nd.cp_out else None)
    return out


def _best_of(fn, n=3):
    best = float("inf")
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best


@pytest.mark.parametrize("kw", [dict(tol_mm=0.015, closed=True),
                                dict(tol_mm=0.05, closed=False),
                                dict(n_nodes=12, closed=True),
                                dict(n_nodes=7, closed=False)])
def test_the_arrays_and_the_loops_fit_the_same_curve(monkeypatch, kw):
    """Every span as a list (the loops) against every long span as an array:
    the same nodes, the same handles, the same deviation, to rounding."""
    pts = _trace(600, noise=0.004)
    if not kw["closed"]:
        pts = pts[:400]
    as_arrays = fit_curve(pts, **kw)
    monkeypatch.setattr(fitting, "_ARRAY_MIN_POINTS", 10 ** 9)
    as_lists = fit_curve(pts, **kw)
    assert len(as_arrays.curve.nodes) == len(as_lists.curve.nodes)
    for a, b in zip(_coords(as_arrays.curve), _coords(as_lists.curve), strict=True):
        assert (a is None) == (b is None)
        if a is not None:
            assert a == pytest.approx(b, abs=1e-9)
    assert as_arrays.max_deviation_mm == pytest.approx(as_lists.max_deviation_mm,
                                                       abs=1e-12)


def test_the_fit_hands_out_plain_numbers():
    """No numpy number leaves the engine: a node's coordinates are floats, as
    the file writers and the panel expect them."""
    r = fit_curve(_trace(500), tol_mm=0.01, closed=True)
    for nd in r.curve.nodes:
        for v in (nd.x, nd.y, nd.cp_in.x, nd.cp_in.y, nd.cp_out.x, nd.cp_out.y):
            assert type(v) is float
    assert type(r.max_deviation_mm) is float


def test_eight_times_the_points_cost_far_less_than_eight_times_the_time():
    """A dense trace's fit is paid by its spans, not point by point in Python.
    Measured against itself in the same process, not a fixed time (a CI runner
    is several times slower than the maker's machine): 8000 points took 7.8
    times as long as 1000 with the loops, and take about 3 times now (22
    nodes either way)."""
    small, large = _trace(1000), _trace(8000)
    fit_curve(small, tol_mm=0.015, closed=True)                 # warm
    t_small = _best_of(lambda: fit_curve(small, tol_mm=0.015, closed=True))
    t_large = _best_of(lambda: fit_curve(large, tol_mm=0.015, closed=True))
    assert t_large < 5.0 * t_small, (t_small, t_large)
