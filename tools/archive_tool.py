# -*- coding: utf-8 -*-
"""压缩 / 解压页面。支持 zip、7z、tar.gz。"""

from __future__ import annotations

import os
import zipfile

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from tools.common import Task

COMPRESS_FORMATS = {"zip": "zip", "7z": "7z", "tar.gz": "tar.gz"}


# ------------------------------------------------------------------ 核心函数
def compress_paths(paths: list, dst: str, fmt: str):
    fmt = fmt.lower()
    if fmt == "zip":
        with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in paths:
                if os.path.isdir(p):
                    base = os.path.basename(os.path.normpath(p))
                    for root, _dirs, files in os.walk(p):
                        for f in files:
                            full = os.path.join(root, f)
                            arc = os.path.join(base, os.path.relpath(full, p))
                            zf.write(full, arc)
                else:
                    zf.write(p, os.path.basename(p))
    elif fmt == "7z":
        import py7zr
        with py7zr.SevenZipFile(dst, "w") as z:
            for p in paths:
                if os.path.isdir(p):
                    z.writeall(p, os.path.basename(os.path.normpath(p)))
                else:
                    z.write(p, os.path.basename(p))
    elif fmt in ("tar.gz", "tgz", "tar"):
        import tarfile
        mode = "w:gz" if fmt in ("tar.gz", "tgz") else "w"
        with tarfile.open(dst, mode) as tf:
            for p in paths:
                tf.add(p, arcname=os.path.basename(os.path.normpath(p)))
    else:
        raise ValueError(f"不支持的压缩格式：{fmt}")


def decompress(src: str, dst_dir: str):
    low = src.lower()
    os.makedirs(dst_dir, exist_ok=True)
    if low.endswith(".zip"):
        _extract_zip_safe(src, dst_dir)
    elif low.endswith(".7z"):
        import py7zr
        with py7zr.SevenZipFile(src, "r") as z:
            z.extractall(dst_dir)
    elif low.endswith((".tar.gz", ".tgz", ".tar", ".tar.bz2", ".tbz2")):
        import tarfile
        with tarfile.open(src) as tf:
            tf.extractall(dst_dir, filter="data")
    else:
        raise ValueError(f"不支持的压缩包格式：{os.path.splitext(src)[1]}")


def _extract_zip_safe(src: str, dst_dir: str):
    """解压 zip，并防御 Zip Slip 路径穿越。"""
    dst = os.path.abspath(dst_dir)
    with zipfile.ZipFile(src) as zf:
        for member in zf.namelist():
            target = os.path.abspath(os.path.join(dst, member))
            if not target.startswith(dst + os.sep) and target != dst:
                raise ValueError(f"检测到非法路径：{member}")
        zf.extractall(dst)


# ------------------------------------------------------------------ 压缩页
class CompressPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._task = None
        self._paths = []
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        self._title(root, "压缩打包")

        card = QFrame()
        card.setObjectName("card")
        c = QVBoxLayout(card)
        c.setContentsMargins(20, 20, 20, 20)
        c.setSpacing(10)

        row = QHBoxLayout()
        btn_file = QPushButton("添加文件")
        btn_file.setCursor(Qt.PointingHandCursor)
        btn_file.clicked.connect(self._add_files)
        row.addWidget(btn_file)
        btn_folder = QPushButton("添加文件夹")
        btn_folder.setCursor(Qt.PointingHandCursor)
        btn_folder.clicked.connect(self._add_folder)
        row.addWidget(btn_folder)
        btn_clear = QPushButton("清空")
        btn_clear.setCursor(Qt.PointingHandCursor)
        btn_clear.clicked.connect(self._clear)
        row.addWidget(btn_clear)
        c.addLayout(row)

        self.list = QListWidget()
        self.list.setObjectName("logBox")
        self.list.setMinimumHeight(120)
        c.addWidget(self.list)

        g = QGridLayout()
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(10)
        g.addWidget(self._lbl("压缩格式"), 0, 0)
        self.cmb_fmt = QComboBox()
        self.cmb_fmt.addItems(list(COMPRESS_FORMATS.keys()))
        self.cmb_fmt.setMinimumHeight(34)
        self.cmb_fmt.currentTextChanged.connect(self._update_name)
        g.addWidget(self.cmb_fmt, 0, 1)

        g.addWidget(self._lbl("输出位置"), 1, 0)
        loc = QHBoxLayout()
        self.edt_dir = QLineEdit()
        self.edt_dir.setReadOnly(True)
        self.edt_dir.setPlaceholderText("默认在第一个文件的同目录")
        loc.addWidget(self.edt_dir, 1)
        btn_dir = QPushButton("浏览…")
        btn_dir.setCursor(Qt.PointingHandCursor)
        btn_dir.clicked.connect(self._pick_dir)
        loc.addWidget(btn_dir)
        g.addLayout(loc, 1, 1)

        g.addWidget(self._lbl("文件名"), 2, 0)
        self.edt_name = QLineEdit("archive.zip")
        self.edt_name.setMinimumHeight(34)
        g.addWidget(self.edt_name, 2, 1)
        c.addLayout(g)

        root.addWidget(card)

        self.btn_go = QPushButton("开始压缩")
        self.btn_go.setObjectName("convertBtn")
        self.btn_go.setMinimumHeight(44)
        self.btn_go.setCursor(Qt.PointingHandCursor)
        self.btn_go.clicked.connect(self._compress)
        root.addWidget(self.btn_go)

        self.lbl_status = QLabel("")
        self.lbl_status.setObjectName("fileInfo")
        self.lbl_status.setWordWrap(True)
        root.addWidget(self.lbl_status)
        root.addStretch(1)

    def _title(self, root, text):
        lbl = QLabel(text)
        lbl.setObjectName("pageTitle")
        root.addWidget(lbl)

    def _lbl(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("fieldLabel")
        return lbl

    def _add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "选择要压缩的文件", "")
        for f in files:
            if f not in self._paths:
                self._paths.append(f)
                self.list.addItem(f)

    def _add_folder(self):
        d = QFileDialog.getExistingDirectory(self, "选择要压缩的文件夹", "")
        if d and d not in self._paths:
            self._paths.append(d)
            self.list.addItem(d)

    def _clear(self):
        self._paths = []
        self.list.clear()

    def _pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "选择输出位置", self.edt_dir.text() or "")
        if d:
            self.edt_dir.setText(d)

    def _update_name(self, _):
        fmt = self.cmb_fmt.currentText()
        base = os.path.splitext(self.edt_name.text())[0]
        if base in ("", "archive") and self._paths:
            base = os.path.splitext(os.path.basename(self._paths[0]))[0]
        if not base:
            base = "archive"
        self.edt_name.setText(f"{base}.{fmt}")

    def _compress(self):
        if not self._paths:
            QMessageBox.warning(self, "提示", "请先添加要压缩的文件或文件夹")
            return
        fmt = self.cmb_fmt.currentText()
        name = self.edt_name.text().strip()
        if not name.lower().endswith("." + fmt):
            name = f"{os.path.splitext(name)[0]}.{fmt}"
            self.edt_name.setText(name)
        out_dir = self.edt_dir.text().strip()
        if not out_dir:
            first = self._paths[0]
            out_dir = first if os.path.isdir(first) else os.path.dirname(first)
        dst = os.path.join(out_dir, name)

        if os.path.exists(dst):
            if QMessageBox.question(self, "确认覆盖", f"{dst}\n已存在，是否覆盖？") != QMessageBox.StandardButton.Yes:
                return

        self.btn_go.setEnabled(False)
        self.lbl_status.setText("正在压缩…")
        self._task = Task(lambda: compress_paths(self._paths.copy(), dst, fmt))
        self._task.done.connect(lambda _r: self._on_ok(dst))
        self._task.error.connect(self._on_err)
        self._task.start()

    def _on_ok(self, dst):
        self.btn_go.setEnabled(True)
        size = os.path.getsize(dst)
        self.lbl_status.setText(f"压缩完成：{dst}（{_human_size(size)}）")
        QMessageBox.information(self, "压缩成功", f"已生成：\n{dst}")

    def _on_err(self, err):
        self.btn_go.setEnabled(True)
        self.lbl_status.setText("压缩失败")
        QMessageBox.critical(self, "压缩失败", str(err))


# ------------------------------------------------------------------ 解压页
class DecompressPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._task = None
        self._src = ""
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        self._title(root, "解压")

        card = QFrame()
        card.setObjectName("card")
        c = QVBoxLayout(card)
        c.setContentsMargins(20, 20, 20, 20)
        c.setSpacing(10)

        self.btn_pick = QPushButton("选择压缩包")
        self.btn_pick.setObjectName("primaryBtn")
        self.btn_pick.setMinimumHeight(44)
        self.btn_pick.setCursor(Qt.PointingHandCursor)
        self.btn_pick.clicked.connect(self._pick)
        c.addWidget(self.btn_pick)

        self.lbl_file = QLabel("尚未选择文件")
        self.lbl_file.setObjectName("fileInfo")
        self.lbl_file.setWordWrap(True)
        c.addWidget(self.lbl_file)

        g = QGridLayout()
        g.setHorizontalSpacing(12)
        g.addWidget(self._lbl("解压到"), 0, 0)
        loc = QHBoxLayout()
        self.edt_dir = QLineEdit()
        self.edt_dir.setReadOnly(True)
        self.edt_dir.setPlaceholderText("默认与压缩包同目录")
        loc.addWidget(self.edt_dir, 1)
        btn_dir = QPushButton("浏览…")
        btn_dir.setCursor(Qt.PointingHandCursor)
        btn_dir.clicked.connect(self._pick_dir)
        loc.addWidget(btn_dir)
        g.addLayout(loc, 0, 1)
        c.addLayout(g)

        root.addWidget(card)

        self.btn_go = QPushButton("开始解压")
        self.btn_go.setObjectName("convertBtn")
        self.btn_go.setMinimumHeight(44)
        self.btn_go.setCursor(Qt.PointingHandCursor)
        self.btn_go.setEnabled(False)
        self.btn_go.clicked.connect(self._decompress)
        root.addWidget(self.btn_go)

        self.lbl_status = QLabel("")
        self.lbl_status.setObjectName("fileInfo")
        self.lbl_status.setWordWrap(True)
        root.addWidget(self.lbl_status)
        root.addStretch(1)

    def _title(self, root, text):
        lbl = QLabel(text)
        lbl.setObjectName("pageTitle")
        root.addWidget(lbl)

    def _lbl(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("fieldLabel")
        return lbl

    def _pick(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择压缩包", "", "压缩包 (*.zip *.7z *.tar *.tar.gz *.tgz *.tar.bz2)"
        )
        if not path:
            return
        self._src = path
        self.lbl_file.setText(f"{os.path.basename(path)}\n{path}")
        self.btn_go.setEnabled(True)

    def _pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "选择解压目录", self.edt_dir.text() or "")
        if d:
            self.edt_dir.setText(d)

    def _decompress(self):
        out_dir = self.edt_dir.text().strip() or os.path.dirname(self._src)
        self.btn_go.setEnabled(False)
        self.lbl_status.setText("正在解压…")
        self._task = Task(lambda: decompress(self._src, out_dir))
        self._task.done.connect(lambda _r: self._on_ok(out_dir))
        self._task.error.connect(self._on_err)
        self._task.start()

    def _on_ok(self, out_dir):
        self.btn_go.setEnabled(True)
        self.lbl_status.setText(f"解压完成，文件位于：{out_dir}")
        QMessageBox.information(self, "解压成功", f"已解压到：\n{out_dir}")

    def _on_err(self, err):
        self.btn_go.setEnabled(True)
        self.lbl_status.setText("解压失败")
        QMessageBox.critical(self, "解压失败", str(err))


def _human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024
    return f"{n:.1f} TB"
