# -*- coding: utf-8 -*-
"""PDF 提取文字页。"""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from tools.common import Task


class PdfToolPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pdf_path = ""
        self._task = None
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        self._add_title(root, "提取 PDF 文字")

        # 选择 PDF
        card = QFrame()
        card.setObjectName("card")
        c = QVBoxLayout(card)
        c.setContentsMargins(20, 20, 20, 20)
        c.setSpacing(10)

        self.btn_pick = QPushButton("选择 PDF 文件")
        self.btn_pick.setObjectName("primaryBtn")
        self.btn_pick.setMinimumHeight(44)
        self.btn_pick.setCursor(Qt.PointingHandCursor)
        self.btn_pick.clicked.connect(self._pick)
        c.addWidget(self.btn_pick)

        self.lbl_file = QLabel("尚未选择文件")
        self.lbl_file.setObjectName("fileInfo")
        self.lbl_file.setWordWrap(True)
        c.addWidget(self.lbl_file)

        row = QHBoxLayout()
        self.btn_extract = QPushButton("提取文字")
        self.btn_extract.setObjectName("convertBtn")
        self.btn_extract.setMinimumHeight(40)
        self.btn_extract.setCursor(Qt.PointingHandCursor)
        self.btn_extract.setEnabled(False)
        self.btn_extract.clicked.connect(self._extract)
        row.addWidget(self.btn_extract, 1)

        self.btn_save = QPushButton("保存为 txt")
        self.btn_save.setMinimumHeight(40)
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._save)
        row.addWidget(self.btn_save)
        c.addLayout(row)

        root.addWidget(card)

        # 文本展示
        self.txt = QTextEdit()
        self.txt.setObjectName("logBox")
        self.txt.setPlaceholderText("提取的文字将显示在这里")
        root.addWidget(self.txt, 1)

    def _add_title(self, root, text):
        lbl = QLabel(text)
        lbl.setObjectName("pageTitle")
        root.addWidget(lbl)

    def _pick(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择 PDF 文件", "", "PDF 文件 (*.pdf)")
        if not path:
            return
        self._pdf_path = path
        self.lbl_file.setText(f"{os.path.basename(path)}\n{path}")
        self.btn_extract.setEnabled(True)

    def _extract(self):
        self.btn_extract.setEnabled(False)
        self.txt.setPlainText("正在提取，请稍候…")
        self._task = Task(lambda: self._do_extract())
        self._task.done.connect(self._on_done)
        self._task.error.connect(self._on_err)
        self._task.start()

    def _do_extract(self):
        from converters.document_converter import extract_pdf_text
        return extract_pdf_text(self._pdf_path)

    def _on_done(self, text):
        self.btn_extract.setEnabled(True)
        self.btn_save.setEnabled(True)
        self.txt.setPlainText(text if text.strip() else "（未提取到文字）")

    def _on_err(self, err):
        self.btn_extract.setEnabled(True)
        self.txt.setPlainText(f"提取失败：{err}")
        QMessageBox.critical(self, "提取失败", str(err))

    def _save(self):
        text = self.txt.toPlainText()
        if not text.strip():
            QMessageBox.warning(self, "提示", "没有可保存的内容")
            return
        base = os.path.splitext(os.path.basename(self._pdf_path))[0]
        path, _ = QFileDialog.getSaveFileName(
            self, "保存文字", os.path.join(os.path.dirname(self._pdf_path), base + ".txt"),
            "文本文件 (*.txt)",
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        QMessageBox.information(self, "保存成功", f"已保存到：\n{path}")
