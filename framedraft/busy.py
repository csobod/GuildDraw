"""A wait cursor over work the window cannot paint through (2.3.2).

Most of what GuildDraw does is done before the next frame. A few things are
not: a look that really changes at Preferences ▸ OK restyles every widget
(half a second), Export Catalog binds every page, and the Offset of a dense
curve fits a new one node by node. All of them run where the window is
drawn, so the window stands still for them, and until 2.3.2 nothing said it
was working.

`busy_cursor` is the whole of it: the wait cursor for as long as a block
runs, put back however the block ends. Two rules for its use:

* Around the work only, never around a question. A dialog opened inside the
  block would be shown under a wait cursor; end the block first.
* Not for work too short to wait for (`when=False`): a cursor that flickers
  at every keystroke is worse than none.
"""
from __future__ import annotations

from contextlib import contextmanager

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication


@contextmanager
def busy_cursor(when: bool = True):
    """The wait cursor while the block runs, if *when*; put back at its end,
    by a return or by an exception. Blocks nest: each puts back its own."""
    if not when or QGuiApplication.instance() is None:
        yield
        return
    QGuiApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        yield
    finally:
        QGuiApplication.restoreOverrideCursor()
