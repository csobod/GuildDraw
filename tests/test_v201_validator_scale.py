"""The readiness check on a large drawing (BUILDPLAN, "The offset's cousins",
item 1): it runs on the GUI thread after every edit, and it compared every
piece, curve and contour of a layer with every other. An outline exploded
into 899 pieces with one deleted took 297 s a check, 2000 small closed
curves on OUTLINE 21 s, 1000 SCULPT lines 1.3 s. Each test counts the work
one rule does, not the time it takes, so a slow computer passes it too."""
import math
import time

import pytest
from shapely.geometry.base import BaseGeometry

import framedraft.export.validate as V
from framedraft.document import Layer
from framedraft.export.validate import validate
from helpers import circle, line, spline


def _ring(n, rx=60.0, ry=25.0, layer=Layer.OUTLINE):
    """An outline exploded into *n* straight pieces, end to end."""
    pts = [(rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n))
           for i in range(n)]
    return [line([pts[i], pts[(i + 1) % n]], layer=layer) for i in range(n)]


def _blob(x, y, r, layer=Layer.OUTLINE):
    return spline([(x + r * math.cos(math.pi * k / 4), y + r * math.sin(math.pi * k / 4))
                   for k in range(8)], closed=True, layer=layer)


def _blobs(n, layer=Layer.OUTLINE, pitch=1.0, r=0.3, grow=0.0):
    side = math.ceil(math.sqrt(n))
    return [_blob((i % side) * pitch, (i // side) * pitch, r + grow * i, layer)
            for i in range(n)]


def _strokes(n, layer=Layer.SCULPT):
    """Short lines on a grid right of the axis, as a DXF of hatch or section
    lines brings in."""
    return [line([(5 + (i % 20) * 2.0, -15 + (i // 20) * 1.0),
                  (6.3 + (i % 20) * 2.0, -14.6 + (i // 20) * 1.0)], layer=layer)
            for i in range(n)]


def _front():
    pts = [(70 * math.cos(2 * math.pi * i / 40), 25 * math.sin(2 * math.pi * i / 40))
           for i in range(40)]
    return [spline(pts, closed=True), circle(-30, 0, 18), circle(30, 0, 18)]


class _Count:
    """Wraps a function and counts its calls."""
    def __init__(self, fn):
        self.fn, self.n = fn, 0

    def __call__(self, *args, **kwargs):
        self.n += 1
        return self.fn(*args, **kwargs)


class _CountingMath:
    """The math module, with math.hypot counted: each end measured against
    another."""
    def __init__(self):
        self.hypot = _Count(math.hypot)

    def __getattr__(self, name):
        return getattr(math, name)


# ── Pieces that meet end to end (_closed_chains) ──────────────────────────

def test_an_exploded_outline_with_a_gap_measures_each_end_a_few_times(monkeypatch):
    # Every piece started a walk to the gap, and each step measured the tip
    # against every end: 0.9 s at 179 pieces, 297 s at 899.
    pieces = _ring(150)
    del pieces[75]
    m = _CountingMath()
    monkeypatch.setattr(V, "math", m)
    assert V._closed_chains(pieces) == []
    assert m.hypot.n < 5 * len(pieces)        # 714 249 before


def test_an_exploded_outline_closes_into_one_ring_in_order(monkeypatch):
    pieces = _ring(150)
    for p in pieces[::3]:
        p.nodes.reverse()                     # pieces drawn either way
    shuffled = pieces[1::2] + pieces[::2]
    m = _CountingMath()
    monkeypatch.setattr(V, "math", m)
    chains = V._closed_chains(shuffled)
    assert m.hypot.n < 5 * len(pieces)
    assert len(chains) == 1 and len(chains[0]) == 150
    start = pieces.index(shuffled[0])
    order = [pieces.index(c) for c in chains[0]]
    step = order[1] - order[0]
    assert order == [(start + step * k) % 150 for k in range(150)]


def test_a_ring_with_a_spur_still_closes():
    # The walk goes to the lowest-numbered piece at a fork, as it always has;
    # a spur that ends nowhere is no ring.
    ring = _ring(40)
    spur = line([(60, 0), (80, 0)], layer=Layer.OUTLINE)
    chains = V._closed_chains([spur] + ring)
    assert len(chains) == 1 and set(map(id, chains[0])) == set(map(id, ring))


def _naive_chains(curves):
    """The walk as it was first written, the oracle the faster ones must
    match: from each piece in turn, step to the lowest-numbered piece not yet
    used or walked with an end at the tip (its first end before its last),
    until the tip is back at the start or no piece is there."""
    ends = [(i, V._curve_ends(c)) for i, c in enumerate(curves)]
    ends = [(i, e) for i, e in ends if e is not None]

    def near(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1]) <= V._CLOSURE_TOL_MM

    used, chains = set(), []
    for k, (_i, (start, tip)) in enumerate(ends):
        if k in used:
            continue
        chain, walked = [k], {k}
        while not near(tip, start):
            step = None
            for j, (_n, (a, b)) in enumerate(ends):
                if j in used or j in walked:
                    continue
                if near(tip, a):
                    step = (j, b)
                    break
                if near(tip, b):
                    step = (j, a)
                    break
            if step is None:
                break
            chain.append(step[0])
            walked.add(step[0])
            tip = step[1]
        if len(chain) >= 2 and near(tip, start):
            used.update(chain)
            chains.append([curves[ends[j][0]] for j in chain])
    return chains


def _wide_ring(n):
    """*n* straight pieces end to end on a circle, each about 1 mm long, so no
    end comes within the closure tolerance of any but its neighbor's."""
    r = max(60.0, n / (2 * math.pi))
    pts = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n))
           for i in range(n)]
    return [line([pts[i], pts[(i + 1) % n]], layer=Layer.OUTLINE) for i in range(n)], pts


def test_a_ring_with_a_spur_late_in_the_walk_measures_each_end_a_few_times(monkeypatch):
    # At a fork the walk takes the lowest-numbered piece, here the spur, and
    # stops. With the fork at the last place of the ring, every piece before
    # it walked the ring to the fork and stopped there: 1.2 s at 2000 pieces,
    # 5 s at 4000, 20 s at 8000 (the "left for later" of 2.0.1).
    n = 400
    ring, pts = _wide_ring(n)
    fork = pts[n - 1]
    spur = line([fork, (fork[0], fork[1] - 30.0)], layer=Layer.OUTLINE)
    curves = [spur] + ring
    m = _CountingMath()
    monkeypatch.setattr(V, "math", m)
    chains = V._closed_chains(curves)
    assert m.hypot.n < 20 * len(curves)         # 81 403 before
    monkeypatch.setattr(V, "math", math)
    assert [[id(c) for c in ch] for ch in chains] == \
        [[id(c) for c in ch] for ch in _naive_chains(curves)]
    # the ring is found, from the piece that leaves the fork
    assert len(chains) == 1 and chains[0][0] is ring[n - 1]


def test_the_rings_found_are_the_first_walks_rings_in_its_order():
    # Forks, spurs, figure eights, pieces drawn either way, two pieces on the
    # same pair of places, a piece whose two ends meet, ends a hair apart and
    # ends that are not numbers: on every one the rings and their order are
    # the first walk's.
    import random
    nan = float("nan")
    for seed in range(400):
        rnd = random.Random(seed)
        places = [(rnd.randrange(8) * 1.0, rnd.randrange(8) * 1.0)
                  for _ in range(rnd.randrange(3, 14))]

        def at(p, rnd=rnd):
            x, y = p
            jitter = rnd.choice((0.0, 0.0, 0.0, 0.04, -0.06))
            return (x + jitter, y - jitter)

        curves = []
        for _ in range(rnd.randrange(2, 40)):
            a, b = rnd.choice(places), rnd.choice(places)
            if rnd.random() < 0.02:
                a = (nan, a[1])
            curves.append(line([at(a), at(b)], layer=Layer.OUTLINE))
        rnd.shuffle(curves)
        got = V._closed_chains(curves)
        want = _naive_chains(curves)
        assert [[id(c) for c in ch] for ch in got] == \
            [[id(c) for c in ch] for ch in want], seed


def test_rings_with_spurs_at_scale_match_the_first_walk():
    # Many rings, each with a spur somewhere along it, and pieces numbered in
    # every order: the skip a doomed walk takes must not change a ring.
    import random
    for seed in range(12):
        rnd = random.Random(1000 + seed)
        curves = []
        for r in range(rnd.randrange(1, 6)):
            n = rnd.randrange(30, 160)
            ring, pts = _wide_ring(n)
            dx = 3000.0 * r
            ring = [line([(c.nodes[0].x + dx, c.nodes[0].y),
                          (c.nodes[1].x + dx, c.nodes[1].y)], layer=Layer.OUTLINE)
                    for c in ring]
            for c in ring:
                if rnd.random() < 0.3:
                    c.nodes.reverse()
            for _ in range(rnd.randrange(0, 3)):
                fx, fy = pts[rnd.randrange(n)]
                curves.append(line([(fx + dx, fy), (fx + dx + 5.0, fy + 7.0)],
                                   layer=Layer.OUTLINE))
            curves += ring
        rnd.shuffle(curves)
        got = V._closed_chains(curves)
        want = _naive_chains(curves)
        assert [[id(c) for c in ch] for ch in got] == \
            [[id(c) for c in ch] for ch in want], seed


def test_a_check_on_an_exploded_outline_with_a_gap_names_each_piece():
    pieces = _ring(300)
    del pieces[100]
    errors, _ = validate(_front()[1:] + pieces, True)
    assert sum("OUTLINE contour is not closed" in e for e in errors) == 299


# ── Curves that lie one on another (_copy_checks) ─────────────────────────

def test_copies_are_sought_only_among_curves_of_the_same_size_and_place(monkeypatch):
    # Every SCULPT line was compared with every other: 1.3 s an edit at 1000.
    strokes = _strokes(400)
    copies = [line([(n.x, n.y) for n in reversed(s.nodes)], layer=Layer.SCULPT)
              for s in strokes[::100]]
    seen = _Count(V._traces_coincide)
    monkeypatch.setattr(V, "_traces_coincide", seen)
    errors, _ = validate(_front() + strokes + copies, False)
    assert errors == ["4 SCULPT curves lie on top of another SCULPT curve, and "
                      "GuildModel reads each: delete the copies."]
    assert seen.n < len(strokes) // 4          # 80 405 pairs before


# ── The Ghost's twins (_ghost_checks) ─────────────────────────────────────

def test_a_twin_is_compared_only_with_the_curves_within_its_reach(monkeypatch):
    strokes = _strokes(400)
    meets = _Count(V._meet)
    monkeypatch.setattr(V, "_meet", meets)
    errors, _ = validate(_front() + strokes, True)
    assert any(e.startswith("400 SCULPT curves have a twin") for e in errors)
    assert meets.n < 3 * len(strokes)          # 160 403 before


# ── OUTLINE contours inside one another (_outline_bodies) ─────────────────

@pytest.fixture()
def shapely_calls(monkeypatch):
    """Counts of the area and containment tests shapely is asked for."""
    calls = {"area": 0, "contains": 0, "intersection": 0}
    area, contains, intersection = (BaseGeometry.area, BaseGeometry.contains,
                                    BaseGeometry.intersection)

    def counted_area(self):
        calls["area"] += 1
        return area.fget(self)

    def counted(name, fn):
        def wrapper(self, *args, **kwargs):
            calls[name] += 1
            return fn(self, *args, **kwargs)
        return wrapper

    monkeypatch.setattr(BaseGeometry, "area", property(counted_area))
    monkeypatch.setattr(BaseGeometry, "contains", counted("contains", contains))
    monkeypatch.setattr(BaseGeometry, "intersection",
                        counted("intersection", intersection))
    return calls


def test_outline_contours_are_tested_only_where_their_bounds_meet(shapely_calls):
    # Each contour was tested against every other, its area recomputed each
    # time: 2000 small closed curves on OUTLINE took 21 s a check.
    polys = V._area_polys(_blobs(600, grow=1e-4))
    shapely_calls.update(area=0, contains=0)
    bodies, holes, strays = V._outline_bodies(polys)
    assert len(bodies) == 1 and bodies[0] is polys[-1]
    assert holes == [] and len(strays) == 599
    assert shapely_calls["contains"] < 10      # 180 299 before
    assert shapely_calls["area"] < 2 * len(polys)


def test_openings_inside_a_profile_are_still_found(shapely_calls):
    profile = spline([(-5, -5), (40, -5), (40, 40), (-5, 40)], closed=True)
    polys = V._area_polys([profile] + _blobs(400, grow=1e-4))
    bodies, holes, strays = V._outline_bodies(polys)
    assert bodies == [polys[0]] and len(holes) == 400 and strays == []


# ── INLAY seats (_inlay_checks) ───────────────────────────────────────────

def test_seats_are_tested_only_against_what_they_can_meet(shapely_calls):
    seats = [circle(-9 + (i % 10) * 2.0, -20 + (i // 10) * 2.0, 0.8, layer=Layer.INLAY)
             for i in range(120)]           # in the bridge, clear of the lenses
    errors, _ = validate(_front() + seats, False)
    assert not any("INLAY" in e for e in errors)
    # one test against the body for each seat, a few more where a seat
    # nears a lens
    assert shapely_calls["intersection"] < 2 * len(seats)   # 7504 before


def test_overlapping_seats_are_still_named_in_order():
    seats = [circle(-8 + i * 1.5, -10, 1.0, layer=Layer.INLAY) for i in range(6)]
    errors, _ = validate(_front() + seats, False)
    pairs = [e for e in errors if "overlap without nesting" in e]
    assert pairs == [f"INLAY {i} and INLAY {i + 1} overlap without nesting; nest "
                     "one inside the other for a step, or move them apart."
                     for i in range(1, 6)]


# ── One check on a whole drawing ──────────────────────────────────────────

def test_two_thousand_small_closed_outline_curves_check_in_good_time():
    # 21 s before; the aim is half a second, and the bound is ten times that
    # for a slow computer.
    curves = _blobs(2000)
    start = time.perf_counter()
    validate(curves, True)
    assert time.perf_counter() - start < 5.0
