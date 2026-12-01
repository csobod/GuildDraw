"""A number field keeps its number clear of its frame and of its arrows
(2026-12-01).

The stylesheet draws a spin box's arrows itself, so Qt's stylesheet layer
places the text field: inside the border and the padding, and short of the
arrow buttons. Qt 6.11.3 changed that placement. The field then began at the
widget's left edge, border and padding dropped, and ended on the first column
of the buttons: a number ran to the frame on one side and into the arrows on
the other.

The builds install the newest Qt the requirements allow. Through 2.0.0 that
was 6.11.2; for 2.3.0 it was 6.11.3, and Windows and Mac users saw number
fields crowded by their arrows while the Linux the program is written on, at
6.11.1, showed nothing. `requirements.txt` pins Qt now. These tests are the
other half: they fail on a Qt that places the field that way, so a raised pin
is looked at before it ships. GuildModel holds the same in its
`tests/test_spin_arrows.py`.
"""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QDoubleSpinBox, QFormLayout,
                               QSpinBox, QStyle, QStyleOptionSpinBox, QWidget)

from framedraft import theme

CC, SC = QStyle.ComplexControl.CC_SpinBox, QStyle.SubControl


@pytest.fixture(scope="module")
def qt_app():
    return QApplication.instance()                  # conftest's


def _fields(dark: bool):
    """A window in the program's sheet with two number fields."""
    was = theme.is_dark()
    theme.set_dark(dark)
    try:
        sheet = theme.build_qss()
    finally:
        theme.set_dark(was)
    window = QWidget()
    window.setStyleSheet(sheet)
    form = QFormLayout(window)
    wide = QDoubleSpinBox()
    wide.setRange(0.0, 999.99)
    wide.setSuffix(" mm")
    wide.setValue(123.45)
    tight = QSpinBox()
    tight.setRange(0, 24000)
    tight.setValue(18000)
    tight.setAlignment(Qt.AlignmentFlag.AlignRight)
    tight.setFixedWidth(88)
    form.addRow("Wide", wide)
    form.addRow("Tight", tight)
    window.resize(260, 90)
    window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    window.show()
    QApplication.processEvents()
    return window, (wide, tight)


def _parts(spin):
    opt = QStyleOptionSpinBox()
    spin.initStyleOption(opt)
    style = spin.style()
    return (spin.lineEdit().geometry(),
            style.subControlRect(CC, opt, SC.SC_SpinBoxUp, spin),
            style.subControlRect(CC, opt, SC.SC_SpinBoxDown, spin))


@pytest.mark.parametrize("dark", [False, True])
def test_a_number_keeps_clear_of_its_frame_and_its_arrows(qt_app, dark):
    window, fields = _fields(dark)
    for spin in fields:
        edit, up, down = _parts(spin)
        assert not edit.intersects(up) and not edit.intersects(down)
        assert up.left() == down.left() and not up.intersects(down)   # stacked
        assert spin.rect().contains(up) and spin.rect().contains(down)
        # the border and the padding on the left, the padding before the arrows
        assert edit.left() >= 4, edit
        assert up.left() - edit.right() - 1 >= 4, (edit, up)
    window.deleteLater()
