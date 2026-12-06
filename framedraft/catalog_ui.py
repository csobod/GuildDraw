"""File ▸ Catalog… (2.3.2): the catalog as a folder of PDFs, managed in one
window. The folder, its pages in order, the cover and the back, and the
export of the whole as one PDF. The engine is ``export/catalog_book.py``
(what the folder holds, the order, the combining) and
``export/catalog_cover.py`` (the cover and back GuildDraw draws); the page
of a design is PDF for Catalog's own (``export/catalog_pdf.py``).

Nothing here keeps a file of its own in the maker's folder: the order of the
pages, the ones left out and the cover's wording are preferences
(``prefs["catalog"]``), and the folder holds PDFs only.
"""
from __future__ import annotations

import copy
import os
import re

from PySide6.QtCore import QEvent, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QFileDialog, QFormLayout, QFrame, QGroupBox, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget,
)

from . import prefs as _prefs_mod
from .busy import busy_cursor
from .export import catalog_book as book
from .export.catalog_pdf import PAPER_MM

_NAME = Qt.ItemDataRole.UserRole          # an item's file name

#: How many files a report names before it counts the rest.
_REPORT_NAMES = 5

_EMPTY_STATE = {"order": [], "left_out": [], "export_path": ""}

_SCHEMES = (("dark", "Dark: gray ground, yellow lettering"),
            ("light", "Light: yellow ground, gray lettering"))


def catalog_prefs(prefs: dict) -> dict:
    """The catalog's preferences, every key present: a copy, so that the
    window's per-folder table is never the shipped defaults' own (a
    preferences dict without the table, or sharing the defaults' through a
    shallow copy, wrote each folder's order into them)."""
    return copy.deepcopy({**_prefs_mod.DEFAULTS["catalog"], **(prefs.get("catalog") or {})})


def folder_state(prefs: dict, folder) -> dict:
    """A catalog folder's own settings, every key present and of its kind:
    the order of its pages (``[]`` = by name), the pages left out, and where
    its catalog was last exported. A copy; the window keeps the live one."""
    folders = catalog_prefs(prefs).get("folders")
    saved = folders.get(book.folder_key(folder)) if isinstance(folders, dict) else None
    return _valid_state(saved)


def _valid_state(saved) -> dict:
    out = copy.deepcopy(_prefs_mod.CATALOG_FOLDER_STATE)
    if isinstance(saved, dict):
        for key in ("order", "left_out"):
            if isinstance(saved.get(key), list):
                out[key] = [n for n in saved[key] if isinstance(n, str)]
        if isinstance(saved.get("export_path"), str):
            out["export_path"] = saved["export_path"]
    return out


#: Characters a file name cannot hold on one system or another.
_NOT_IN_A_NAME = re.compile(r'[\\/:*?"<>|\x00-\x1f]+')


def file_name_from(title: str) -> str:
    """*title* as a file name: a slash, a colon, a question mark and the
    rest a file system refuses become a space ("Spring/Summer 2027" had
    suggested a subfolder), and the ends are trimmed of spaces and dots.
    '' when nothing is left."""
    return " ".join(_NOT_IN_A_NAME.sub(" ", title).split()).strip(" .")


def catalog_folder(prefs: dict) -> str:
    """The catalog folder when one is set and is there, else ''."""
    folder = catalog_prefs(prefs).get("folder") or ""
    return folder if isinstance(folder, str) and os.path.isdir(folder) else ""


def paper_mm(prefs: dict) -> tuple[float, float]:
    """The catalog page's paper as read, landscape: (width, height) mm."""
    key = (prefs.get("catalog_pdf") or {}).get("paper", "a5")
    short, long = PAPER_MM.get(key, PAPER_MM["a5"])
    return (long, short)


class _PageList(QTreeWidget):
    """The pages: a tick to keep a page in, a drag to move it. A flat list;
    a drop lands between rows, never inside one."""

    reordered = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setColumnCount(3)
        self.setHeaderLabels(["Page", "Pages", "Size"])
        self.setRootIsDecorated(False)
        self.setUniformRowHeights(True)
        self.setAlternatingRowColors(False)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDropIndicatorShown(True)
        head = self.header()
        head.setStretchLastSection(False)
        head.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        head.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        head.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.setMinimumHeight(160)

    def names(self) -> list[str]:
        return [self.topLevelItem(i).data(0, _NAME)
                for i in range(self.topLevelItemCount())]

    def move_row(self, src: int, dst: int) -> bool:
        """Move the row at *src* to sit at *dst* (its index afterwards)."""
        n = self.topLevelItemCount()
        dst = max(0, min(dst, n - 1))
        if not (0 <= src < n) or src == dst:
            return False
        item = self.takeTopLevelItem(src)
        self.insertTopLevelItem(dst, item)
        self.setCurrentItem(item)
        self.reordered.emit()
        return True

    def dropEvent(self, event):
        """The row is moved here, by hand. Left to Qt, a moved row comes back
        as a new item with every flag set, one that takes drops, and the
        next drag could put a page inside a page."""
        item = self.currentItem()
        if event.source() is not self or item is None:
            event.ignore()
            return
        pos = event.position().toPoint()
        src = self.indexOfTopLevelItem(item)
        target = self.itemAt(pos)
        if target is None:
            dst = self.topLevelItemCount() - 1
        else:
            dst = self.indexOfTopLevelItem(target)
            if pos.y() > self.visualItemRect(target).center().y():
                dst += 1
            if src < dst:
                dst -= 1
        self.move_row(src, dst)
        # the move is done: Qt must not remove the source row after it
        event.setDropAction(Qt.DropAction.IgnoreAction)
        event.accept()

    def left_out(self) -> list[str]:
        out = []
        for i in range(self.topLevelItemCount()):
            it = self.topLevelItem(i)
            if (it.flags() & Qt.ItemFlag.ItemIsUserCheckable
                    and it.checkState(0) != Qt.CheckState.Checked):
                out.append(it.data(0, _NAME))
        return out


class CatalogDialog(QDialog):
    """The catalog folder and what is made of it. *win* is the main window:
    its preferences hold the folder and the wording, and its open design is
    what Add Current Design writes."""

    def __init__(self, win):
        super().__init__(win)
        self._win = win
        self._cfg = catalog_prefs(win._prefs)
        self._cat: book.CatalogFolder | None = None
        self._stamp: tuple = ()             # the folder as last read (folder_stamp)
        self._filling = False
        self.setWindowTitle("Catalog")
        self.setMinimumWidth(620)

        # The body scrolls and the buttons stay below it: the window as laid
        # out is about 700 px tall, more than a 1366 × 768 screen has room
        # for, and far more than one at 150 % scaling (512 px).
        outer = QVBoxLayout(self)
        body = QWidget()
        root = QVBoxLayout(body)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)
        scroll = QScrollArea()
        scroll.setWidget(body)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumHeight(260)
        self._scroll = scroll
        outer.addWidget(scroll, 1)

        # ── the folder ──────────────────────────────────────────────────
        row = QHBoxLayout()
        self._folder_edit = QLineEdit()
        self._folder_edit.setReadOnly(True)
        self._folder_edit.setPlaceholderText("No folder chosen")
        self._folder_edit.setToolTip(
            "The catalog folder. Every PDF in it is a page of the catalog; "
            "cover.pdf and back.pdf are its covers. Subfolders are left alone.")
        choose = QPushButton("Choose…")
        choose.setToolTip("Point the catalog at a folder, or make a new one.")
        choose.clicked.connect(self._choose_folder)
        self._open_btn = QPushButton("Open Folder")
        self._open_btn.setToolTip("Show the folder in the computer's file manager.")
        self._open_btn.clicked.connect(self._open_folder)
        row.addWidget(QLabel("Folder:"))
        row.addWidget(self._folder_edit, 1)
        row.addWidget(choose)
        row.addWidget(self._open_btn)
        root.addLayout(row)
        root.addWidget(self._hint(
            "Export ▸ PDF for Catalog… saves into this folder, and Add Current "
            "Design writes the open design's page there in one step."))

        # ── the pages ───────────────────────────────────────────────────
        self._list = _PageList()
        self._list.setToolTip(
            "The catalog's pages, in the order they are bound. Untick a page "
            "to leave it out of the export; drag a page to move it. New PDFs "
            "join by name.")
        self._list.itemChanged.connect(self._on_item_changed)
        self._list.reordered.connect(self._on_reordered)
        root.addWidget(self._list, 1)

        self._count_lbl = QLabel("")
        self._count_lbl.setObjectName("hintLabel")
        self._count_lbl.setWordWrap(True)
        root.addWidget(self._count_lbl)

        row = QHBoxLayout()
        self._add_btn = QPushButton("Add Current Design")
        self._add_btn.clicked.connect(self._add_current)
        self._by_name_btn = QPushButton("Sort by Name")
        self._by_name_btn.setToolTip(
            "Put the pages back in the order of their names, which is how "
            "new pages join.")
        self._by_name_btn.clicked.connect(self._sort_by_name)
        refresh = QPushButton("Refresh")
        refresh.setToolTip("Read the folder again, after adding or removing "
                           "PDFs outside GuildDraw.")
        refresh.clicked.connect(self.refresh)
        row.addWidget(self._add_btn)
        row.addStretch(1)
        row.addWidget(self._by_name_btn)
        row.addWidget(refresh)
        root.addLayout(row)

        # ── the cover and the back ──────────────────────────────────────
        box = QGroupBox("Cover and Back")
        box.setToolTip(
            "Leave your own cover.pdf and back.pdf in the folder, or have "
            "GuildDraw draw them: the Guild seal with a title on the cover, "
            "the seal and one line on the back.")
        form = QFormLayout(box)
        form.setSpacing(6)
        self._title_edit = QLineEdit(str(self._cfg.get("title", "")))
        self._title_edit.setPlaceholderText("Spring Collection")
        self._title_edit.setToolTip("The cover's title, under the seal. Empty: "
                                    "the seal stands alone.")
        self._subtitle_edit = QLineEdit(str(self._cfg.get("subtitle", "")))
        self._subtitle_edit.setPlaceholderText("Handmade spectacles, 2027")
        self._subtitle_edit.setToolTip("A smaller line under the title.")
        self._back_edit = QLineEdit(str(self._cfg.get("back_line", "")))
        self._back_edit.setPlaceholderText("A name, a town, a web address")
        self._back_edit.setToolTip("One line on the back, under the seal.")
        self._scheme_combo = QComboBox()
        for key, label in _SCHEMES:
            self._scheme_combo.addItem(label, key)
        self._scheme_combo.setCurrentIndex(
            max(0, self._scheme_combo.findData(self._cfg.get("scheme", "dark"))))
        self._scheme_combo.setToolTip(
            "The colors of the cover and the back GuildDraw draws: the "
            "interface's own two schemes.")
        form.addRow("Title:", self._title_edit)
        form.addRow("Subtitle:", self._subtitle_edit)
        form.addRow("Back line:", self._back_edit)
        form.addRow("Colors:", self._scheme_combo)

        self._cover_lbl, self._cover_btn = QLabel(""), QPushButton("Generate")
        self._back_lbl, self._back_btn = QLabel(""), QPushButton("Generate")
        self._cover_btn.clicked.connect(lambda: self._generate("cover"))
        self._back_btn.clicked.connect(lambda: self._generate("back"))
        for label, state, btn in (("Cover:", self._cover_lbl, self._cover_btn),
                                  ("Back:", self._back_lbl, self._back_btn)):
            line = QHBoxLayout()
            line.addWidget(state, 1)
            line.addWidget(btn)
            form.addRow(label, line)
        root.addWidget(box)

        # ── the export ──────────────────────────────────────────────────
        self._fit_chk = QCheckBox("Fit pages of another size onto the catalog's paper")
        self._fit_chk.setChecked(bool(self._cfg.get("fit_pages", True)))
        self._fit_chk.setToolTip(
            "A page whose paper differs from the catalog page's (Preferences ▸ "
            "Print & PDF ▸ Paper size) is placed on that paper, centered and "
            "whole. Off: every page keeps its own size.")
        root.addWidget(self._fit_chk)

        self._status_lbl = QLabel("")
        self._status_lbl.setObjectName("hintLabel")
        self._status_lbl.setWordWrap(True)
        self._status_lbl.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse)
        root.addWidget(self._status_lbl)

        buttons = QDialogButtonBox()
        self._export_btn = buttons.addButton(
            "Export Catalog…", QDialogButtonBox.ButtonRole.ActionRole)
        self._export_btn.setToolTip(
            "Write one PDF: the cover, the ticked pages in this order, the back.")
        self._export_btn.clicked.connect(self._export)
        close = buttons.addButton(QDialogButtonBox.StandardButton.Close)
        close.clicked.connect(self.accept)
        outer.addWidget(buttons)
        self.resize(self.width(), min(body.sizeHint().height()
                                      + buttons.sizeHint().height() + 30, 760))
        # No default button: Enter in the Title field would open the export.
        for btn in self.findChildren(QPushButton):
            btn.setAutoDefault(False)
            btn.setDefault(False)

        self.refresh()

    # ── small parts ─────────────────────────────────────────────────────

    @staticmethod
    def _hint(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("hintLabel")
        lbl.setWordWrap(True)
        return lbl

    def folder(self) -> str:
        """The folder in use, '' when none is chosen or it is gone."""
        f = self._cfg.get("folder") or ""
        return f if isinstance(f, str) and os.path.isdir(f) else ""

    def _say(self, text: str):
        self._status_lbl.setText(text)

    def _state(self) -> dict:
        """This folder's own settings (``folder_state``), the live copy that
        :meth:`_store` writes."""
        folders = self._cfg.get("folders")
        if not isinstance(folders, dict):
            folders = self._cfg["folders"] = {}
        key = book.folder_key(self._cfg.get("folder") or "")
        state = folders.get(key)
        if not (isinstance(state, dict) and state == _valid_state(state)):
            state = folders[key] = _valid_state(state)
        return state

    def _left_out_kept(self) -> list[str]:
        """The pages left out, as the preferences keep them: those unticked
        in the list, and every name left out before whose file is not there
        or cannot be read now. A file being written again by another
        program is away or half written for a moment, and it was ticked
        again by the refresh that caught it so."""
        unticked = self._list.left_out()
        readable = {self._list.topLevelItem(i).data(0, _NAME)
                    for i in range(self._list.topLevelItemCount())
                    if self._list.topLevelItem(i).flags()
                    & Qt.ItemFlag.ItemIsUserCheckable}
        before = [n for n in self._state()["left_out"] if n not in readable]
        return list(dict.fromkeys(before + unticked))

    def _order_kept(self) -> list[str]:
        """The pages' order as the preferences keep it: the list's, with each
        name of the order before whose file is away for now put back after
        the name it followed, so it returns to its place."""
        out = self._list.names()
        before = self._state()["order"]
        for i, name in enumerate(before):
            if name in out:
                continue
            at = 0
            for prev in reversed(before[:i]):
                if prev in out:
                    at = out.index(prev) + 1
                    break
            out.insert(at, name)
        return out

    # ── the folder ──────────────────────────────────────────────────────

    def _choose_folder(self):
        start = self.folder() or self._win._dialog_dir()
        folder = QFileDialog.getExistingDirectory(self, "Catalog Folder", start)
        if not folder:
            return
        if self._cat is not None:           # the folder being left keeps its own
            self._store()
        self._cfg["folder"] = folder
        self._say("")
        self.refresh()
        self._store()

    def _open_folder(self):
        if self.folder():
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder()))

    # ── the list ────────────────────────────────────────────────────────

    def refresh(self):
        """Read the folder and show it."""
        folder = self.folder()
        self._folder_edit.setText(folder)
        self._folder_edit.setCursorPosition(len(folder))   # the folder's own name in view
        # the stamp first: a file that lands during the read is seen next time
        self._stamp = (folder, book.folder_stamp(folder)) if folder else ()
        self._cat = book.scan(folder) if folder else None
        cat = self._cat
        self._filling = True
        try:
            self._list.clear()
            if cat is not None:
                state = self._state()
                left_out = set(state["left_out"])
                by_name = {p.name: p for p in cat.pages}
                for name in book.arrange(by_name, state["order"]):
                    self._list.addTopLevelItem(self._item(by_name[name], left_out))
        finally:
            self._filling = False
        self._show_covers()
        self._show_count()
        have = cat is not None
        for w in (self._open_btn, self._add_btn, self._cover_btn, self._back_btn,
                  self._by_name_btn):
            w.setEnabled(have)
        self._add_btn.setToolTip(
            "Write the open design's catalog page into the folder, with the "
            "settings of Preferences ▸ Print & PDF. Its file name is the "
            "page's caption." if have else "Choose a folder first.")
        self._export_btn.setEnabled(have)

    def _refresh_if_changed(self) -> bool:
        """Read the folder again if what it holds has changed since the last
        read (a PDF added, removed or written again outside this window),
        keeping the page that was selected. A glance at names, sizes and
        times decides; no PDF is opened for it."""
        folder = self.folder()
        now = (folder, book.folder_stamp(folder)) if folder else ()
        if now == self._stamp:
            return False
        item = self._list.currentItem()
        selected = item.data(0, _NAME) if item is not None else None
        self.refresh()
        if selected:
            self._select(selected)
        return True

    def event(self, ev):
        # Back at the front, from the file manager as likely as not: show
        # what the folder holds now, so no button acts on an old reading.
        if ev.type() == QEvent.Type.WindowActivate:
            self._refresh_if_changed()
        return super().event(ev)

    def _item(self, pdf: book.PdfFile, left_out) -> QTreeWidgetItem:
        it = QTreeWidgetItem()
        it.setData(0, _NAME, pdf.name)
        it.setText(0, pdf.path.stem)
        # a drop goes between rows, never into one
        flags = (Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                 | Qt.ItemFlag.ItemIsDragEnabled | Qt.ItemFlag.ItemNeverHasChildren)
        if pdf.ok:
            flags |= Qt.ItemFlag.ItemIsUserCheckable
            it.setCheckState(0, Qt.CheckState.Unchecked if pdf.name in left_out
                             else Qt.CheckState.Checked)
            it.setText(1, str(pdf.pages))
            it.setText(2, book.size_label(pdf.size_mm))
            if self._off_size(pdf):
                it.setToolTip(2, "Not the catalog page's paper: fitted onto it "
                                 "at export while the option below is on.")
        else:
            it.setText(1, "⚠")
            it.setText(2, "cannot be read")
            for col in range(3):
                it.setToolTip(col, f"{pdf.name}: {pdf.problem}. It is left "
                                   "out of the catalog.")
        it.setFlags(flags)
        it.setTextAlignment(1, Qt.AlignmentFlag.AlignRight
                            | Qt.AlignmentFlag.AlignVCenter)
        return it

    def _off_size(self, pdf: book.PdfFile) -> bool:
        if not pdf.size_mm:
            return False
        w, h = paper_mm(self._win._prefs)
        return abs(pdf.size_mm[0] - w) > 1.0 or abs(pdf.size_mm[1] - h) > 1.0

    def _show_covers(self):
        cat = self._cat
        for kind, lbl, btn in (("cover", self._cover_lbl, self._cover_btn),
                               ("back", self._back_lbl, self._back_btn)):
            pdf = getattr(cat, kind) if cat is not None else None
            if pdf is None:
                lbl.setText("none")
                btn.setToolTip(f"Draw {kind}.pdf into the folder from the "
                               "wording and colors above.")
            elif pdf.ok:
                size = book.size_label(pdf.size_mm)
                lbl.setText(f"{pdf.name} in the folder"
                            + (f" ({size})" if size else ""))
                btn.setToolTip(f"Draw {kind}.pdf again from the wording and "
                               "colors above; asks before replacing the one "
                               "in the folder.")
            else:
                lbl.setText(f"{pdf.name} cannot be read")
                lbl.setToolTip(pdf.problem)
                btn.setToolTip(f"Draw {kind}.pdf again; asks before replacing "
                               "the one in the folder.")

    def _show_count(self):
        cat = self._cat
        if cat is None:
            self._count_lbl.setText("Choose a folder to start a catalog.")
            return
        kept = [p for p in cat.pages
                if p.ok and p.name not in set(self._list.left_out())]
        pages = sum(p.pages for p in kept)
        covers = sum(p.pages for p in (cat.cover, cat.back) if p is not None and p.ok)
        if not cat.pages:
            text = "No pages yet."
        else:
            text = (f"{pages} page{'' if pages == 1 else 's'} from "
                    f"{len(kept)} of {len(cat.pages)} PDF"
                    f"{'' if len(cat.pages) == 1 else 's'}")
            text += (f"; {pages + covers} with the cover"
                     f"{' and back' if cat.cover and cat.back else ''}."
                     if covers and cat.cover else
                     f"; {pages + covers} with the back." if covers else ".")
        if cat.skipped:
            text += ("  Not a page: " + ", ".join(p.name for p in cat.skipped)
                     + " (an exported catalog).")
        for pdf in cat.unused:
            kind = "cover" if pdf.name.lower() == book.COVER_NAME else "back"
            used = getattr(cat, kind)
            text += (f"  Not used: {pdf.name} (a second {kind}; "
                     f"{used.name if used else kind + '.pdf'} is the one bound).")
        self._count_lbl.setText(text)

    def _on_item_changed(self, _item, _col):
        if self._filling:
            return
        self._show_count()
        self._store()

    def _on_reordered(self):
        if self._filling:
            return
        self._store()

    def _sort_by_name(self):
        self._state()["order"] = []
        self.refresh()
        self._store()

    # ── adding the open design ──────────────────────────────────────────

    def _add_current(self):
        folder = self.folder()
        if not folder:
            return
        path = self._win._add_design_to_catalog(folder, parent=self)
        if path:
            self.refresh()
            self._select(os.path.basename(path))
            self._say(f"Added: {os.path.basename(path)}")

    def _select(self, name: str):
        for i in range(self._list.topLevelItemCount()):
            it = self._list.topLevelItem(i)
            if it.data(0, _NAME) == name:
                self._list.setCurrentItem(it)
                self._list.scrollToItem(it)
                return

    # ── the cover and the back ──────────────────────────────────────────

    def _wording(self) -> dict:
        return {"title": self._title_edit.text().strip(),
                "subtitle": self._subtitle_edit.text().strip(),
                "back_line": self._back_edit.text().strip(),
                "scheme": self._scheme_combo.currentData()}

    def _generate(self, kind: str):
        from .export import catalog_cover as cover
        folder = self.folder()
        if not folder:
            return
        # The folder as it is now, not as it was last read: a cover the maker
        # has put there since is asked about like any other.
        self.refresh()
        there = getattr(self._cat, kind) if self._cat is not None else None
        # the file already there keeps its own spelling (Cover.PDF), so a
        # folder never ends up with two
        path = str(there.path) if there is not None else os.path.join(
            folder, book.COVER_NAME if kind == "cover" else book.BACK_NAME)
        if there is not None:
            r = QMessageBox.question(
                self, f"Replace the {kind.capitalize()}?",
                f"{os.path.basename(path)} is already in the folder. Replace "
                f"it with the {kind} GuildDraw draws?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel)
            if r != QMessageBox.StandardButton.Yes:
                return
        w = self._wording()
        paper = (self._win._prefs.get("catalog_pdf") or {}).get("paper", "a5")
        from .app import _atomic_write
        try:
            # beside its place, then moved there whole: a write that fails
            # half-way leaves the cover that was there
            if kind == "cover":
                _atomic_write(path, lambda tmp: cover.export_cover_pdf(
                    tmp, paper, w["title"], w["subtitle"], w["scheme"]))
            else:
                _atomic_write(path, lambda tmp: cover.export_back_pdf(
                    tmp, paper, w["back_line"], w["scheme"]))
        except Exception as exc:                    # noqa: BLE001
            QMessageBox.critical(
                self, f"Could Not Write the {kind.capitalize()}",
                f"{os.path.basename(path)} could not be written to "
                f"{folder}.\n\n{exc}")
            return
        self._store()
        self.refresh()
        self._say(f"{os.path.basename(path)} written.")

    # ── the export ──────────────────────────────────────────────────────

    def _export(self):
        if self._cat is not None and not os.path.isdir(self._cat.folder):
            # every page would be named as unreadable, one line each
            QMessageBox.warning(
                self, "Export Catalog",
                f"The catalog folder {self._cat.folder} is no longer there. "
                "Choose the folder again if it was moved.")
            self.refresh()
            return
        self._refresh_if_changed()          # what the folder holds now
        cat = self._cat
        if cat is None:
            return
        files = book.catalog_files(cat, self._list.names(), self._list.left_out())
        if not files:
            QMessageBox.information(
                self, "Export Catalog",
                "The folder holds no PDF to bind yet. Add a design's page with "
                "Add Current Design, or Export ▸ PDF for Catalog… into the "
                "folder.")
            return
        w = self._wording()
        last = self._state()["export_path"]
        if last and os.path.isdir(os.path.dirname(last)):
            suggested = last
        else:
            # beside the folder, not in it: outside the page list
            name = file_name_from(w["title"]) or cat.folder.name
            suggested = os.path.join(os.path.dirname(os.path.abspath(cat.folder)),
                                     f"{name}.pdf")
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Catalog", suggested, "PDF Files (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        clash = self._clash(path)
        if clash:
            QMessageBox.warning(self, "Export Catalog", clash)
            return
        from framedraft import __version__
        try:
            with busy_cursor():             # every page is read and written
                report = book.combine(
                    path, files, paper_mm=paper_mm(self._win._prefs),
                    fit=self._fit_chk.isChecked(), title=w["title"],
                    producer=f"GuildDraw {__version__}")
        except Exception as exc:                    # noqa: BLE001
            QMessageBox.critical(
                self, "Could Not Export the Catalog",
                f"{os.path.basename(path)} could not be written.\n\n{exc}")
            return
        self._state()["export_path"] = path if report.pages else last
        self._store()
        self._say(report.summary(limit=_REPORT_NAMES))
        if report.problems or not report.pages:
            self._warn_report(report)
        self.refresh()                    # a catalog saved into the folder shows

    def _warn_report(self, report: book.CombineReport):
        """The export's report in a message box: a few names in the text, and
        when there are more, the whole list in the box's details."""
        text = report.summary(limit=_REPORT_NAMES)
        if len(report.problems) <= _REPORT_NAMES and len(report.fitted) <= _REPORT_NAMES:
            QMessageBox.warning(self, "Export Catalog", text)
            return
        box = QMessageBox(QMessageBox.Icon.Warning, "Export Catalog", text,
                          QMessageBox.StandardButton.Ok, self)
        box.setDetailedText(report.summary())
        box.exec()

    def _clash(self, path: str) -> str:
        """Why the catalog cannot be exported to *path*, or ''. It is never
        written over one of its own pages, ticked or not, or over a cover,
        by whatever spelling the path reaches the file (``same_file``); and
        in its own folder it never takes a cover's name, where it would be
        bound into the next catalog as that cover and grow at every export."""
        cat = self._cat
        if cat is None:
            return ""
        name = os.path.basename(path)
        again = " Choose another name for the catalog."
        own = [(pdf, "one of this catalog's own pages") for pdf in cat.pages]
        own += [(pdf, f"this catalog's {kind}")
                for kind, pdf in (("cover", cat.cover), ("back", cat.back))
                if pdf is not None]
        for pdf, what in own:
            if book.same_file(path, pdf.path):
                return f"{name} is {what}." + again
        if book.same_file(os.path.dirname(os.path.abspath(path)), cat.folder):
            lower = name.lower()
            if lower in (book.COVER_NAME, book.BACK_NAME):
                kind = "cover" if lower == book.COVER_NAME else "back"
                return (f"{name} is the name of the catalog's {kind} in this "
                        f"folder: a catalog saved under it would be bound "
                        f"into the next one as its {kind}." + again)
            # a PDF that has arrived since the folder was last read: a page,
            # unless it is a catalog exported earlier (which may be replaced)
            if os.path.exists(path) and not book.read_pdf(path).combined:
                return f"{name} is one of this catalog's own pages." + again
        return ""

    # ── remembering ─────────────────────────────────────────────────────

    def _store(self):
        """Write the dialog's state into the preferences: the wording, and
        this folder's own order, pages left out and export path. A folder
        with nothing of its own to keep is not written."""
        self._cfg.update(self._wording())
        self._cfg["fit_pages"] = self._fit_chk.isChecked()
        if self._cat is not None:
            state = self._state()
            state["order"] = self._order_kept()
            state["left_out"] = self._left_out_kept()
        folders = self._cfg.get("folders")
        if isinstance(folders, dict):
            for key in [k for k, v in folders.items() if v == _EMPTY_STATE]:
                del folders[key]
        self._win._prefs["catalog"] = copy.deepcopy(self._cfg)
        _prefs_mod.save(self._win._prefs)

    def done(self, result: int):
        self._store()
        super().done(result)
