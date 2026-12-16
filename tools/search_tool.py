# -*- coding: utf-8 -*-
"""文件检索页：在指定目录下实时查找所有指定格式的文件。"""

from __future__ import annotations

import os

from PySide6.QtCore import Qt, QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class SearchWorker(QThread):
    """后台检索，每发现一个文件就发出 item_found 信号，实现实时显示。"""

    item_found = Signal(str)
    finished = Signal(int)   # 总数量
    error = Signal(str)

    def __init__(self, directory: str, exts: list):
        super().__init__()
        self.directory = directory
        self.exts = exts

    def run(self):
        count = 0
        try:
            for cur, _dirs, files in os.walk(self.directory):
                for name in files:
                    if not self.exts or os.path.splitext(name)[1].lstrip(".").lower() in self.exts:
                        self.item_found.emit(os.path.join(cur, name))
                        count += 1
            self.finished.emit(count)
        except Exception as e:  # noqa: BLE001
            self.error.emit(str(e))


class SearchToolPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._dir = ""
        self._worker = None
        self._count = 0
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        self._add_title(root, "文件检索")

        card = QFrame()
        card.setObjectName("card")
        c = QVBoxLayout(card)
        c.setContentsMargins(20, 20, 20, 20)
        c.setSpacing(10)

        # 选择目录
        row = QHBoxLayout()
        self.edt_dir = QLineEdit()
        self.edt_dir.setPlaceholderText("要检索的目录")
        self.edt_dir.setReadOnly(True)
        row.addWidget(self.edt_dir, 1)
        btn_dir = QPushButton("选择目录")
        btn_dir.setCursor(Qt.PointingHandCursor)
        btn_dir.clicked.connect(self._pick_dir)
        row.addWidget(btn_dir)
        c.addLayout(row)

        # 格式输入
        row2 = QHBoxLayout()
        lbl = QLabel("文件格式：")
        lbl.setObjectName("fieldLabel")
        row2.addWidget(lbl)
        self.edt_ext = QLineEdit()
        self.edt_ext.setPlaceholderText("如 pdf,docx,txt（逗号分隔，留空表示全部）")
        row2.addWidget(self.edt_ext, 1)
        c.addLayout(row2)

        self.btn_search = QPushButton("开始检索")
        self.btn_search.setObjectName("convertBtn")
        self.btn_search.setMinimumHeight(40)
        self.btn_search.setCursor(Qt.PointingHandCursor)
        self.btn_search.clicked.connect(self._search)
        c.addWidget(self.btn_search)

        root.addWidget(card)

        # 结果统计 + 提示
        self.lbl_stat = QLabel("共找到 0 个文件")
        self.lbl_stat.setObjectName("fieldLabel")
        root.addWidget(self.lbl_stat)

        tip = QLabel("提示：单击结果可打开其所在目录")
        tip.setObjectName("extsLabel")
        root.addWidget(tip)

        self.list = QListWidget()
        self.list.setObjectName("logBox")
        self.list.itemClicked.connect(self._open_dir)
        root.addWidget(self.list, 1)

    def _add_title(self, root, text):
        lbl = QLabel(text)
        lbl.setObjectName("pageTitle")
        root.addWidget(lbl)

    def _pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "选择要检索的目录", self.edt_dir.text() or "")
        if d:
            self.edt_dir.setText(d)
            self._dir = d

    def _search(self):
        d = self.edt_dir.text().strip() or self._dir
        if not d or not os.path.isdir(d):
            QMessageBox.warning(self, "提示", "请先选择有效的目录")
            return
        raw = self.edt_ext.text().strip()
        exts = [e.strip().lower().lstrip(".") for e in raw.split(",") if e.strip()]

        self.btn_search.setEnabled(False)
        self.list.clear()
        self._count = 0
        self.lbl_stat.setText("正在检索…")

        self._worker = SearchWorker(d, exts)
        self._worker.item_found.connect(self._add_item)
        self._worker.finished.connect(self._on_done)
        self._worker.error.connect(self._on_err)
        self._worker.start()

    def _add_item(self, path: str):
        self._count += 1
        item = QListWidgetItem(path)
        item.setToolTip(path)
        self.list.addItem(item)
        self.lbl_stat.setText(f"已找到 {self._count} 个文件")

    def _on_done(self, count: int):
        self.btn_search.setEnabled(True)
        self.lbl_stat.setText(f"共找到 {count} 个文件")

    def _on_err(self, err):
        self.btn_search.setEnabled(True)
        self.lbl_stat.setText("检索失败")
        QMessageBox.critical(self, "检索失败", str(err))

    def _open_dir(self, item):
        p = item.text()
        d = os.path.dirname(p)
        if os.path.isdir(d):
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))
