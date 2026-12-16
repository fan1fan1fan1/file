# -*- coding: utf-8 -*-
"""文件加密 / 解密页（AES-256-GCM + PBKDF2 密钥派生）。"""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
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

from tools.common import Task

MAGIC = b"FCENC1"
_ITERATIONS = 600_000


# ------------------------------------------------------------------ 核心函数
def _derive_key(password: str, salt: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=_ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_file(src: str, dst: str, password: str):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = _derive_key(password, salt)
    with open(src, "rb") as f:
        data = f.read()
    ct = AESGCM(key).encrypt(nonce, data, None)
    with open(dst, "wb") as f:
        f.write(MAGIC + salt + nonce + ct)


def decrypt_file(src: str, dst: str, password: str):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    with open(src, "rb") as f:
        blob = f.read()
    if not blob.startswith(MAGIC):
        raise ValueError("不是本工具加密的文件，或文件已损坏")
    salt = blob[len(MAGIC):len(MAGIC) + 16]
    nonce = blob[len(MAGIC) + 16:len(MAGIC) + 28]
    ct = blob[len(MAGIC) + 28:]
    key = _derive_key(password, salt)
    try:
        data = AESGCM(key).decrypt(nonce, ct, None)
    except Exception:  # noqa: BLE001
        raise ValueError("密钥错误，解密失败")
    with open(dst, "wb") as f:
        f.write(data)


# ------------------------------------------------------------------ 公共 UI 基类
class _CryptoPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._task = None
        self._src = ""

    def _title(self, root, text):
        lbl = QLabel(text)
        lbl.setObjectName("pageTitle")
        root.addWidget(lbl)

    def _lbl(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("fieldLabel")
        return lbl

    def _build_common(self, action_text, action_slot, title_text):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        self._title(root, title_text)

        card = QFrame()
        card.setObjectName("card")
        c = QVBoxLayout(card)
        c.setContentsMargins(20, 20, 20, 20)
        c.setSpacing(10)

        self.btn_pick = QPushButton(self._pick_text)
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
        g.setVerticalSpacing(10)

        g.addWidget(self._lbl("密钥"), 0, 0)
        self.edt_pwd = QLineEdit()
        self.edt_pwd.setEchoMode(QLineEdit.Password)
        self.edt_pwd.setMinimumHeight(34)
        self.edt_pwd.setPlaceholderText("请输入密钥")
        g.addWidget(self.edt_pwd, 0, 1)

        g.addWidget(self._lbl("确认密钥"), 1, 0)
        self.edt_pwd2 = QLineEdit()
        self.edt_pwd2.setEchoMode(QLineEdit.Password)
        self.edt_pwd2.setMinimumHeight(34)
        self.edt_pwd2.setPlaceholderText("再次输入密钥")
        g.addWidget(self.edt_pwd2, 1, 1)

        g.addWidget(self._lbl("输出位置"), 2, 0)
        loc = QHBoxLayout()
        self.edt_dir = QLineEdit()
        self.edt_dir.setReadOnly(True)
        self.edt_dir.setPlaceholderText("默认与源文件同目录")
        loc.addWidget(self.edt_dir, 1)
        btn_dir = QPushButton("浏览…")
        btn_dir.setCursor(Qt.PointingHandCursor)
        btn_dir.clicked.connect(self._pick_dir)
        loc.addWidget(btn_dir)
        g.addLayout(loc, 2, 1)

        c.addLayout(g)
        root.addWidget(card)

        self.btn_go = QPushButton(action_text)
        self.btn_go.setObjectName("convertBtn")
        self.btn_go.setMinimumHeight(44)
        self.btn_go.setCursor(Qt.PointingHandCursor)
        self.btn_go.setEnabled(False)
        self.btn_go.clicked.connect(action_slot)
        root.addWidget(self.btn_go)

        self.lbl_status = QLabel("")
        self.lbl_status.setObjectName("fileInfo")
        self.lbl_status.setWordWrap(True)
        root.addWidget(self.lbl_status)
        root.addStretch(1)
        return root

    def _pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "选择输出位置", self.edt_dir.text() or "")
        if d:
            self.edt_dir.setText(d)

    def _validate_password(self) -> str:
        p1 = self.edt_pwd.text()
        p2 = self.edt_pwd2.text()
        if not p1:
            QMessageBox.warning(self, "提示", "请输入密钥")
            return ""
        if p1 != p2:
            QMessageBox.warning(self, "提示", "两次输入的密钥不一致")
            return ""
        return p1

    def _out_path(self, target_name: str) -> str:
        out_dir = self.edt_dir.text().strip() or os.path.dirname(self._src)
        return os.path.join(out_dir, target_name)

    def _run(self, fn, ok_msg):
        self.btn_go.setEnabled(False)
        self.lbl_status.setText("正在处理…")
        self._task = Task(fn)
        self._task.done.connect(lambda _r: self._on_ok(ok_msg))
        self._task.error.connect(self._on_err)
        self._task.start()

    def _on_ok(self, msg):
        self.btn_go.setEnabled(True)
        self.lbl_status.setText(msg)
        QMessageBox.information(self, "完成", msg)

    def _on_err(self, err):
        self.btn_go.setEnabled(True)
        self.lbl_status.setText("操作失败")
        QMessageBox.critical(self, "操作失败", str(err))


# ------------------------------------------------------------------ 加密页
class EncryptPage(_CryptoPage):
    _pick_text = "选择要加密的文件"
    _action_text = "加密"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_common("加密", self._encrypt, "文件加密")

    def _pick(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择要加密的文件", "", "所有文件 (*.*)")
        if not path:
            return
        self._src = path
        self.lbl_file.setText(f"{os.path.basename(path)}\n{path}")
        self.btn_go.setEnabled(True)

    def _encrypt(self):
        pwd = self._validate_password()
        if not pwd:
            return
        dst = self._out_path(os.path.basename(self._src) + ".enc")
        if os.path.exists(dst):
            if QMessageBox.question(self, "确认覆盖", f"{dst}\n已存在，是否覆盖？") != QMessageBox.StandardButton.Yes:
                return
        self._run(lambda: encrypt_file(self._src, dst, pwd), f"加密完成：{dst}")


# ------------------------------------------------------------------ 解密页
class DecryptPage(_CryptoPage):
    _pick_text = "选择要解密的文件"
    _action_text = "解密"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_common("解密", self._decrypt, "文件解密")

    def _pick(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择要解密的文件", "", "加密文件 (*.enc);;所有文件 (*.*)")
        if not path:
            return
        self._src = path
        self.lbl_file.setText(f"{os.path.basename(path)}\n{path}")
        self.btn_go.setEnabled(True)

    def _decrypt(self):
        pwd = self._validate_password()
        if not pwd:
            return
        base = self._src[:-4] if self._src.lower().endswith(".enc") else self._src + ".dec"
        dst = self._out_path(os.path.basename(base))
        if os.path.exists(dst):
            if QMessageBox.question(self, "确认覆盖", f"{dst}\n已存在，是否覆盖？") != QMessageBox.StandardButton.Yes:
                return
        self._run(lambda: decrypt_file(self._src, dst, pwd), f"解密完成：{dst}")
