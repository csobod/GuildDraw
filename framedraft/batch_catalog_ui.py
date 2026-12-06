"""The two dialogs of File ▸ Export ▸ Catalog PDFs for a Folder… (BUILDPLAN
*Road to 1.4*, item 3): the options after the folder is picked, and the
progress with one verdict per file. The engine is export/batch_catalog.py.
"""
from __future__ import annotations

import os

from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
    QProgressBar, QPushButton, QSpinBox, QVBoxLayout,
)

from .canvas.scene import DEFAULT_INLAY_FILL_COLOR
from .export.batch_catalog import BatchCatalogOptions


_STYLE_WORDS = {"filled": "Filled", "hatched": "Hatched", "outline": "Line only"}


class BatchCatalogOptionsDialog(QDialog):
    """What to do with the folder just picked: where the PDFs go; whether a
    Frame Fill and an Inlay Fill are set in every design, and at what color
    and opacity; whether those are saved into the files (originals backed up
    first) and whether a temple's Ghost is switched off.

    The pages are drawn in the frame style of Preferences ▸ Print & PDF
    (*frame_style*, shown here in words); since 2.3.2 a run need not set a
    fill for the pages to be filled. *catalog_dir* is the catalog folder
    (File ▸ Catalog…), where the PDFs go unless another folder is named."""

    def __init__(self, parent, library: str, last: dict,
                 frame_style: str = "filled", catalog_dir: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Catalog PDFs for a Folder")
        self._library = library
        self._catalog_dir = catalog_dir
        self._color = str(last.get("color", "#000000")).lower()
        self._inlay_color = str(last.get("inlay_color",
                                         DEFAULT_INLAY_FILL_COLOR)).lower()

        form = QFormLayout(self)
        form.setSpacing(8)
        folder = QLabel(library)
        folder.setWordWrap(True)
        folder.setToolTip("Every .gdraw at the top of this folder; subfolders "
                          "are left alone.")
        form.addRow("Folder:", folder)

        out_row = QHBoxLayout()
        self._out_edit = QLineEdit(last.get("out", "") or catalog_dir)
        self._out_edit.setPlaceholderText(os.path.join(library, "catalog"))
        self._out_edit.setToolTip("Where the PDFs go, one per design: the "
                                  "catalog folder of File ▸ Catalog… once one "
                                  "is chosen. Empty = a catalog folder inside "
                                  "the library.")
        out_browse = QPushButton("Browse…")
        out_browse.clicked.connect(self._browse_out)
        out_row.addWidget(self._out_edit, 1)
        out_row.addWidget(out_browse)
        form.addRow("PDFs to:", out_row)

        style = QLabel(
            f"Pages are drawn {_STYLE_WORDS.get(frame_style, 'Filled')}, as "
            "Preferences ▸ Print & PDF sets the catalog page.")
        style.setObjectName("hintLabel")
        style.setWordWrap(True)
        style.setToolTip(
            "Filled prints each design's own Frame Fill where it is on and "
            "the catalog's fill color where it is off; Hatched and Line only "
            "print no Frame Fill. Setting a fill below changes the designs; "
            "it is not needed for filled pages.")
        form.addRow(style)

        fill_row = QHBoxLayout()
        self._fill_chk = QCheckBox("Set")
        self._fill_chk.setChecked(bool(last.get("set_fill", False)))
        self._fill_chk.setToolTip(
            "Turn the Frame Fill on in every design (front and both temples) "
            "at this color and opacity. Off: each design's Frame Fill stays "
            "as it is.")
        self._color_btn = QPushButton("Color…")
        self._color_btn.setToolTip("The Frame Fill color set in every design "
                                   "(front and both temples).")
        self._color_btn.clicked.connect(self._pick_color)
        self._update_swatch()
        self._opacity = QSpinBox()
        self._opacity.setRange(0, 100)
        self._opacity.setSuffix(" %")
        self._opacity.setValue(int(last.get("opacity_pct", 100)))
        self._opacity.setToolTip("The fill's opacity.")
        fill_row.addWidget(self._fill_chk)
        fill_row.addWidget(self._color_btn)
        fill_row.addWidget(QLabel("at"))
        fill_row.addWidget(self._opacity)
        fill_row.addStretch(1)
        form.addRow("Frame Fill:", fill_row)

        inlay_row = QHBoxLayout()
        self._inlay_chk = QCheckBox("Set")
        self._inlay_chk.setChecked(bool(last.get("inlay_fill", False)))
        self._inlay_chk.setToolTip(
            "Also turn the Inlay Fill on, at this color and opacity, on every "
            "tab with a closed INLAY seat. Off: each design's Inlay Fill stays "
            "as it is.")
        self._inlay_color_btn = QPushButton("Color…")
        self._inlay_color_btn.setToolTip("The Inlay Fill color.")
        self._inlay_color_btn.clicked.connect(self._pick_inlay_color)
        self._update_inlay_swatch()
        self._inlay_opacity = QSpinBox()
        self._inlay_opacity.setRange(0, 100)
        self._inlay_opacity.setSuffix(" %")
        self._inlay_opacity.setValue(int(last.get("inlay_opacity_pct", 85)))
        self._inlay_opacity.setToolTip("The Inlay Fill's opacity.")
        inlay_row.addWidget(self._inlay_chk)
        inlay_row.addWidget(self._inlay_color_btn)
        inlay_row.addWidget(QLabel("at"))
        inlay_row.addWidget(self._inlay_opacity)
        inlay_row.addStretch(1)
        form.addRow("Inlay Fill:", inlay_row)
        self._inlay_chk.toggled.connect(self._sync_inlay_row)
        self._sync_inlay_row(self._inlay_chk.isChecked())

        self._save_chk = QCheckBox("Save the fills into the files (originals "
                                   "backed up first)")
        # Off on a first run: the run writes into the maker's designs.
        self._save_chk.setChecked(bool(last.get("save_fill", False)))
        self._save_chk.setToolTip(
            "Each design whose fill changes is written back, after a copy of "
            "the original goes to _backup/<timestamp>/ in the folder. Off: "
            "the PDFs show the fill, the files stay as they are.")
        self._ghost_chk = QCheckBox("Switch the Ghost off in the temple tabs")
        self._ghost_chk.setChecked(bool(last.get("temple_ghost_off", False)))
        self._ghost_chk.setToolTip(
            "A Ghost left on in a temple tab prints a flipped second outline "
            "over the temple on the catalog page.")
        self._dry_chk = QCheckBox("Report only; write nothing")
        self._dry_chk.setToolTip("See what would change without writing a "
                                 "file or a PDF.")
        # Report only writes nothing, so Save means nothing beside it; nor
        # does it with no fill to save (the Ghost switched off is saved
        # with the fills).
        for chk in (self._dry_chk, self._fill_chk, self._inlay_chk, self._ghost_chk):
            chk.toggled.connect(self._sync_rows)
        for chk in (self._save_chk, self._ghost_chk, self._dry_chk):
            form.addRow(chk)
        self._sync_rows()

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Run")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _update_swatch(self):
        pm = QPixmap(16, 16)
        pm.fill(QColor(self._color))
        self._color_btn.setIcon(QIcon(pm))
        self._color_btn.setText(self._color)

    def _pick_color(self):
        c = QColorDialog.getColor(QColor(self._color), self, "Frame Fill color")
        if c.isValid():
            self._color = c.name().lower()
            self._update_swatch()

    def _update_inlay_swatch(self):
        pm = QPixmap(16, 16)
        pm.fill(QColor(self._inlay_color))
        self._inlay_color_btn.setIcon(QIcon(pm))
        self._inlay_color_btn.setText(self._inlay_color)

    def _pick_inlay_color(self):
        c = QColorDialog.getColor(QColor(self._inlay_color), self,
                                  "Inlay Fill color")
        if c.isValid():
            self._inlay_color = c.name().lower()
            self._update_inlay_swatch()

    def _sync_inlay_row(self, on: bool):
        self._inlay_color_btn.setEnabled(on)
        self._inlay_opacity.setEnabled(on)

    def _sync_rows(self, *_a):
        fill = self._fill_chk.isChecked()
        self._color_btn.setEnabled(fill)
        self._opacity.setEnabled(fill)
        changes = (fill or self._inlay_chk.isChecked()
                   or self._ghost_chk.isChecked())
        self._save_chk.setEnabled(changes and not self._dry_chk.isChecked())

    def _browse_out(self):
        start = self._out_edit.text().strip() or self._library
        d = QFileDialog.getExistingDirectory(self, "Folder for the PDFs", start)
        if d:
            self._out_edit.setText(d)

    def options(self) -> BatchCatalogOptions:
        out = self._out_edit.text().strip() or None
        return BatchCatalogOptions(
            color=self._color if self._fill_chk.isChecked() else None,
            opacity=round(self._opacity.value() / 100.0, 4),
            out=out,
            dry_run=self._dry_chk.isChecked(),
            save=self._save_chk.isChecked(),
            temple_ghost_off=self._ghost_chk.isChecked(),
            inlay_color=self._inlay_color if self._inlay_chk.isChecked() else None,
            inlay_opacity=round(self._inlay_opacity.value() / 100.0, 4),
        )

    def _out_remembered(self) -> str:
        """The PDF folder as the next run should start from it: '' while it
        is the catalog folder, so it follows that folder when the maker
        chooses another (it was kept as a folder named, and the next run
        wrote into the old catalog folder); a folder of its own is kept."""
        out = self._out_edit.text().strip()
        if out and self._catalog_dir:
            from .export.catalog_book import folder_key
            if folder_key(out) == folder_key(self._catalog_dir):
                return ""
        return out

    def remembered(self) -> dict:
        """What the next run starts from (prefs ▸ batch_catalog)."""
        return {"library": self._library,
                "out": self._out_remembered(),
                "set_fill": self._fill_chk.isChecked(),
                "color": self._color,
                "opacity_pct": int(self._opacity.value()),
                "save_fill": self._save_chk.isChecked(),
                "temple_ghost_off": self._ghost_chk.isChecked(),
                "inlay_fill": self._inlay_chk.isChecked(),
                "inlay_color": self._inlay_color,
                "inlay_opacity_pct": int(self._inlay_opacity.value())}


class BatchCatalogProgressDialog(QDialog):
    """A bar, one line per file as it is done, and Cancel — which turns into
    Close when the run ends with the summary appended."""

    def __init__(self, parent, n_files: int):
        super().__init__(parent)
        self.setWindowTitle("Catalog PDFs for a Folder")
        self.setModal(True)
        self.setMinimumWidth(560)
        self._canceled = False
        lay = QVBoxLayout(self)
        self._bar = QProgressBar()
        self._bar.setRange(0, max(n_files, 1))
        self._bar.setValue(0)
        lay.addWidget(self._bar)
        self._log = QPlainTextEdit()
        self._log.setReadOnly(True)
        self._log.setMinimumHeight(220)
        mono = QFont("Courier New")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        self._log.setFont(mono)
        lay.addWidget(self._log, 1)
        self._buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self._buttons.rejected.connect(self._on_cancel)
        lay.addWidget(self._buttons)

    def canceled(self) -> bool:
        return self._canceled

    def _on_cancel(self):
        if self._buttons.button(QDialogButtonBox.StandardButton.Close):
            self.accept()
            return
        if not self._canceled:
            self._canceled = True
            self._log.appendPlainText("Stopping after this file…")

    def step(self, i: int, n: int, line: str):
        self._bar.setRange(0, max(n, 1))
        self._bar.setValue(i)
        self._log.appendPlainText(line)

    def finish(self, summary: str, folder: str | None = None):
        self._log.appendPlainText("")
        self._log.appendPlainText(summary)
        self._buttons.clear()
        if folder and os.path.isdir(folder):
            show = self._buttons.addButton(
                "Open Folder", QDialogButtonBox.ButtonRole.ActionRole)
            show.setToolTip(folder)
            show.clicked.connect(lambda: QDesktopServices.openUrl(
                QUrl.fromLocalFile(folder)))
        self._buttons.addButton(QDialogButtonBox.StandardButton.Close)
        self._buttons.button(QDialogButtonBox.StandardButton.Close).setDefault(True)

    def reject(self):
        # Esc and the title bar's close button are Cancel while the run goes
        # on and Close after it: the window never goes with the run behind it.
        self._on_cancel()
