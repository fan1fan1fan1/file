# -*- coding: utf-8 -*-
"""二维码生成页：把网址/文本生成二维码图片（默认 png）。"""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class QrCodeToolPage(QWidget):
    FORMATS = ["png", "jpg", "webp", "bmp"]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        title = QLabel("生成二维码")
        title.setObjectName("pageTitle")
        root.addWidget(title)

        card = QFrame()
        card.setObjectName("card")
        g = QGridLayout(card)
        g.setContentsMargins(20, 20, 20, 20)
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(12)

        # 内容
        g.addWidget(self._lbl("网址 / 文本"), 0, 0)
        self.edt_text = QLineEdit()
        self.edt_text.setPlaceholderText("输入网址，例如 https://www.example.com")
        self.edt_text.setMinimumHeight(34)
        g.addWidget(self.edt_text, 0, 1)

        # 格式
        g.addWidget(self._lbl("图片格式"), 1, 0)
        self.cmb_fmt = QComboBox()
        self.cmb_fmt.addItems(self.FORMATS)
        self.cmb_fmt.setCurrentText("png")
        self.cmb_fmt.setMinimumHeight(34)
        self.cmb_fmt.currentTextChanged.connect(self._update_name)
        g.addWidget(self.cmb_fmt, 1, 1)

        # 保存位置 + 文件名
        g.addWidget(self._lbl("保存位置"), 2, 0)
        loc = QHBoxLayout()
        self.edt_dir = QLineEdit()
        self.edt_dir.setReadOnly(True)
        self.edt_dir.setMinimumHeight(34)
        self.edt_dir.setPlaceholderText("默认保存在桌面")
        loc.addWidget(self.edt_dir, 1)
        btn_dir = QPushButton("浏览…")
        btn_dir.setCursor(Qt.PointingHandCursor)
        btn_dir.clicked.connect(self._pick_dir)
        loc.addWidget(btn_dir)
        g.addLayout(loc, 2, 1)

        g.addWidget(self._lbl("文件名"), 3, 0)
        self.edt_name = QLineEdit("qrcode.png")
        self.edt_name.setMinimumHeight(34)
        g.addWidget(self.edt_name, 3, 1)

        root.addWidget(card)

        self.btn_gen = QPushButton("生成二维码")
        self.btn_gen.setObjectName("convertBtn")
        self.btn_gen.setMinimumHeight(44)
        self.btn_gen.setCursor(Qt.PointingHandCursor)
        self.btn_gen.clicked.connect(self._generate)
        root.addWidget(self.btn_gen)

        # 预览
        self.lbl_preview = QLabel("二维码预览")
        self.lbl_preview.setObjectName("qrPreview")
        self.lbl_preview.setAlignment(Qt.AlignCenter)
        self.lbl_preview.setMinimumHeight(260)
        root.addWidget(self.lbl_preview, 1)

    def _lbl(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("fieldLabel")
        return lbl

    def _update_name(self, _):
        base = "qrcode"
        self.edt_name.setText(f"{base}.{self.cmb_fmt.currentText()}")

    def _pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "选择保存位置", self.edt_dir.text() or "")
        if d:
            self.edt_dir.setText(d)

    def _generate(self):
        text = self.edt_text.text().strip()
        if not text:
            QMessageBox.warning(self, "提示", "请输入要生成二维码的网址或文本")
            return
        fmt = self.cmb_fmt.currentText()
        name = self.edt_name.text().strip()
        if not name.lower().endswith("." + fmt):
            name = f"{os.path.splitext(name)[0]}.{fmt}"
            self.edt_name.setText(name)
        out_dir = self.edt_dir.text().strip() or os.path.expanduser("~/Desktop")
        dst = os.path.join(out_dir, name)
        try:
            os.makedirs(out_dir, exist_ok=True)
            _make_qr(text, dst, fmt)
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "生成失败", str(e))
            return
        pm = QPixmap(dst)
        if not pm.isNull():
            self.lbl_preview.setPixmap(pm.scaled(240, 240, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.lbl_preview.setText(f"二维码已生成：\n{dst}")
        QMessageBox.information(self, "生成成功", f"二维码已保存到：\n{dst}")


def _make_qr(text: str, dst: str, fmt: str):
    import qrcode

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(dst, format=fmt.upper())
