"""The formed drawing over the faded flat one: View Formed's overlay
(BUILDPLAN *Road to 2.3*).

The window works out where every point lands after the press (the front,
`forming.FrontForming`) or after the tip bend (a temple, `forming.TipBend`)
and hands this overlay one polyline per drawn curve, Ghost twin and text,
each with its layer and weight; the overlay paints them in the layer pens
above the flat items, which the scene fades meanwhile. A view only: the
items here are never selectable or snapped to, and no export carries them
but the PNG, which is the canvas as seen (as it is with View Obverse).
"""
from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QPainterPath

from .items import FLAT_FADE, _layer_pen   # noqa: F401  (FLAT_FADE: the scene's)

#: The overlay's z: above the curves (10) and the Ghost (9), under the
#: dimensions and the node dots.
Z_FORMED = 10.5


def _path_of(polylines) -> QPainterPath:
    path = QPainterPath()
    for pts in polylines:
        if len(pts) < 2:
            continue
        path.moveTo(QPointF(float(pts[0][0]), float(pts[0][1])))
        for x, y in pts[1:]:
            path.lineTo(QPointF(float(x), float(y)))
    return path


class FormedOverlay:
    """``set_entries([(polylines, layer, line_weight, ghost, filled), …])``;
    *polylines* is a list of point lists (a text is several), *ghost* draws
    dotted as the Ghost does, *filled* tints the path as a text is.

    An entry whose *polylines* is the very list an item was made from, in
    the same pen, keeps that item: the window hands back the list it bent
    before for a curve that did not move. Each drag tick re-made every item,
    50 ms a tick on an engraved temple of 380 curves (the 2.3.2 efficiency
    hunt)."""

    def __init__(self, scene):
        self._scene = scene
        self._items: list = []
        self._made: list = []       # per item: (polylines, its pen's key)

    def clear(self) -> None:
        for item in self._items:
            self._scene.removeItem(item)
        self._items.clear()
        self._made.clear()

    def set_entries(self, entries) -> None:
        held = {id(made[0]): (item, made, k)
                for k, (item, made) in enumerate(zip(self._items, self._made, strict=True))}
        pens: dict = {}
        plan = []               # per entry: (polylines, pen, style, kept item)
        last = -1
        in_order = True
        for polylines, layer, line_weight, ghost, filled in entries:
            got = pens.get((layer, line_weight, ghost))
            if got is None:
                pen = _layer_pen(layer, line_weight)
                if ghost:
                    pen.setStyle(Qt.PenStyle.DotLine)
                got = pens[(layer, line_weight, ghost)] = (
                    pen, (pen.color().rgba(), pen.widthF(), pen.style()))
            pen, style = got
            style = (style, bool(filled))
            hit = held.pop(id(polylines), None)
            if hit is not None and (hit[1][0] is not polylines or hit[1][1] != style):
                held[id(polylines)] = hit           # another list, or a new pen
                hit = None
            if hit is not None:
                in_order = in_order and hit[2] > last
                last = hit[2]
            plan.append((polylines, pen, style, hit[0] if hit is not None else None))
        if not in_order:
            # The drawing's order changed: the scene stacks the overlay's
            # items in the order they were made, so make them all again.
            plan = [(polys, pen, style, None) for polys, pen, style, _ in plan]
        kept = {id(item) for *_, item in plan if item is not None}
        for item in self._items:
            if id(item) not in kept:
                self._scene.removeItem(item)
        items, made = [], []
        fresh = []
        for polylines, pen, style, item in plan:
            if item is None:
                path = _path_of(polylines)
                if path.isEmpty():
                    continue
                item = self._scene.addPath(path, pen)
                if style[1]:
                    fill = QColor(pen.color())
                    fill.setAlpha(70)
                    item.setBrush(QBrush(fill))
                item.setZValue(Z_FORMED)
                item.setFlag(item.GraphicsItemFlag.ItemIsSelectable, False)
                item.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
                fresh.append(len(items))
            items.append(item)
            made.append((polylines, style))
        # A new item goes under the items after it, where its entry is: the
        # scene puts it on top of the kept ones.
        above = None
        for k in range(len(items) - 1, -1, -1):
            if fresh and fresh[-1] == k:
                fresh.pop()
                if above is not None:
                    items[k].stackBefore(above)
            above = items[k]
        self._items, self._made = items, made

    def __len__(self) -> int:
        return len(self._items)

    def paths(self) -> list[QPainterPath]:
        """The painted paths, for tests."""
        return [item.path() for item in self._items]
