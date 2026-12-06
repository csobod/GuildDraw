"""The SVG fill rule against GuildModel's even-odd (BUILDPLAN, "The offset's
cousins", item 14, left for later in 2.0.1).

GuildModel carves the closed curves of a temple's ENGRAVING layer as filled
regions, combined even-odd (`engrave_centerline.even_odd_regions`): a closed
curve inside another is an island, so an "O" is two circles. An SVG fills by
its own rule, nonzero unless it says otherwise, and two shapes drawn over one
another are both ink. Where the two rules part, a logo imported onto
ENGRAVING loses ink in GuildModel without a word. The import now says so,
with how much; the curves themselves are not changed."""
import re
from functools import reduce

from shapely.geometry import Point

from framedraft.document import Layer
from framedraft.export.svg_import import read_svg

_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="60mm" height="50mm" '
        'viewBox="0 0 60 50">{style}{body}</svg>')


def _read(tmp_path, body, layer=Layer.ENGRAVING, workspace="temple_r", style=""):
    p = tmp_path / "logo.svg"
    p.write_text(_SVG.format(style=style, body=body), encoding="utf-8")
    return read_svg(str(p), layer, workspace)


def _note(doc):
    hits = [n for n in doc.notes if "even-odd" in n]
    assert len(hits) <= 1
    return hits[0] if hits else None


def _percent(note) -> float:
    return float(re.search(r"([\d.]+) ?% of", note).group(1))


def _circle_d(cx, cy, r, clockwise=False):
    """A circle as one path of two arcs, run either way."""
    sweep = 1 if clockwise else 0
    return (f"M {cx + r} {cy} A {r} {r} 0 0 {sweep} {cx - r} {cy} "
            f"A {r} {r} 0 0 {sweep} {cx + r} {cy} Z")


def _lost(discs) -> float:
    """The share of two or more discs' ink that even-odd leaves out."""
    polys = [Point(x, y).buffer(r, 512) for x, y, r in discs]
    union = reduce(lambda a, b: a.union(b), polys)
    odd = reduce(lambda a, b: a.symmetric_difference(b), polys)
    return 100.0 * (union.area - odd.area) / union.area


def test_two_overlapping_discs_on_engraving_are_named_with_the_ink_lost(tmp_path):
    doc = _read(tmp_path, '<circle cx="25" cy="25" r="10"/><circle cx="37" cy="25" r="10"/>')
    assert len(doc.curves) == 2                        # the curves as drawn
    note = _note(doc)
    assert note is not None and "ENGRAVING" in note
    assert abs(_percent(note) - _lost([(25, 25, 10), (37, 25, 10)])) < 0.1   # 16.6


def test_one_path_whose_parts_overlap_the_same_way_round_is_named(tmp_path):
    d = _circle_d(25, 25, 10) + " " + _circle_d(37, 25, 10)
    note = _note(_read(tmp_path, f'<path d="{d}"/>'))
    assert note is not None
    assert abs(_percent(note) - _lost([(25, 25, 10), (37, 25, 10)])) < 0.2


def test_a_ring_inside_another_the_same_way_round_is_named(tmp_path):
    # Nonzero fills the inner ring's area too; even-odd makes it a hole.
    d = _circle_d(30, 25, 12) + " " + _circle_d(30, 25, 6)
    note = _note(_read(tmp_path, f'<path d="{d}"/>'))
    assert note is not None
    assert abs(_percent(note) - 100.0 * 36 / 144) < 0.3


def test_an_o_drawn_as_a_ring_inside_the_other_way_round_is_quiet(tmp_path):
    d = _circle_d(30, 25, 12) + " " + _circle_d(30, 25, 6, clockwise=True)
    assert _note(_read(tmp_path, f'<path d="{d}"/>')) is None


def test_a_path_filled_even_odd_is_quiet(tmp_path):
    d = _circle_d(25, 25, 10) + " " + _circle_d(37, 25, 10)
    assert _note(_read(tmp_path, f'<path fill-rule="evenodd" d="{d}"/>')) is None
    assert _note(_read(tmp_path, f'<path style="fill-rule:evenodd" d="{d}"/>')) is None
    # inherited from a group, or set by a class
    assert _note(_read(tmp_path, f'<g fill-rule="evenodd"><path d="{d}"/></g>')) is None
    assert _note(_read(tmp_path, f'<path class="eo" d="{d}"/>',
                       style="<style>.eo { fill-rule: evenodd; }</style>")) is None
    # a closer setting wins
    assert _note(_read(tmp_path, f'<g fill-rule="evenodd"><path fill-rule="nonzero" '
                                 f'd="{d}"/></g>')) is not None


def test_shapes_side_by_side_or_drawn_as_lines_are_quiet(tmp_path):
    assert _note(_read(tmp_path, '<circle cx="15" cy="25" r="8"/>'
                                 '<circle cx="40" cy="25" r="8"/>')) is None
    lines = '<circle cx="25" cy="25" r="10" fill="none" stroke="black"/>' \
            '<circle cx="37" cy="25" r="10" style="fill:none;stroke:black"/>'
    assert _note(_read(tmp_path, lines)) is None
    assert _note(_read(tmp_path, f'<g fill="none">{lines}</g>')) is None


def test_overlaps_on_a_layer_guildmodel_does_not_fill_are_quiet(tmp_path):
    body = '<circle cx="25" cy="25" r="10"/><circle cx="37" cy="25" r="10"/>'
    assert _note(_read(tmp_path, body, layer=Layer.REF)) is None
    assert _note(_read(tmp_path, body, layer=Layer.SCULPT)) is None
    # a group labeled ENGRAVING is ENGRAVING whatever the active layer
    labeled = f'<g inkscape:label="ENGRAVING" xmlns:inkscape=' \
              f'"http://www.inkscape.org/namespaces/inkscape">{body}</g>'
    assert _note(_read(tmp_path, labeled, layer=Layer.REF)) is not None


def test_many_glyphs_are_weighed_quickly(tmp_path):
    # A line of text converted to paths: 600 rings, a counter in each glyph.
    import time
    parts = []
    for i in range(300):
        x, y = 2.0 + (i % 30) * 1.9, 2.0 + (i // 30) * 4.5
        parts.append(f'<path d="{_circle_d(x, y, 0.8)} '
                     f'{_circle_d(x, y, 0.4, clockwise=True)}"/>')
    start = time.perf_counter()
    doc = _read(tmp_path, "".join(parts))
    assert time.perf_counter() - start < 5.0
    assert len(doc.curves) == 600 and _note(doc) is None
