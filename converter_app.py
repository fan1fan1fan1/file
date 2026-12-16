# -*- coding: utf-8 -*-
"""文件转换器 —— 主程序（PySide6）。

整体结构：
    - 左侧导航栏：文件转换 / 提取PDF文字 / 文件检索 / 生成二维码 /
                  压缩打包 / 解压 / 文件加密 / 文件解密
    - 右侧为各功能页面（QStackedWidget 切换）
"""

from __future__ import annotations

import os
import time

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from converters import registry
from tools.pdf_tool import PdfToolPage
from tools.search_tool import SearchToolPage
from tools.qrcode_tool import QrCodeToolPage
from tools.archive_tool import CompressPage, DecompressPage
from tools.crypto_tool import EncryptPage, DecryptPage

# 应用图标（统一用于窗口 / 按钮等处）
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_PATH = os.path.join(_BASE_DIR, "src", "1.png")
APP_NAME = "文件转换器"


# ------------------------------------------------------------------ 转换工作线程
class ConvertWorker(QThread):
    finished_ok = Signal(str)   # 目标文件路径
    failed = Signal(str)        # 错误信息

    def __init__(self, src: str, dst: str):
        super().__init__()
        self.src = src
        self.dst = dst

    def run(self):
        try:
            registry.convert(self.src, self.dst)
            self.finished_ok.emit(self.dst)
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


# ------------------------------------------------------------------ 文件转换页
class ConvertPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._src_path = ""
        self._worker = None
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 16)
        root.setSpacing(14)

        title = QLabel("文件格式转换")
        title.setObjectName("pageTitle")
        root.addWidget(title)

        # ---- 选择文件卡片 ----
        file_card = QFrame()
        file_card.setObjectName("card")
        file_layout = QVBoxLayout(file_card)
        file_layout.setContentsMargins(24, 20, 24, 20)
        file_layout.setSpacing(12)

        self.btn_pick = QPushButton("选择文件")
        self.btn_pick.setObjectName("primaryBtn")
        self.btn_pick.setMinimumHeight(52)
        self.btn_pick.setCursor(Qt.PointingHandCursor)
        self.btn_pick.clicked.connect(self._pick_file)
        file_layout.addWidget(self.btn_pick)

        self.lbl_file = QLabel("尚未选择文件")
        self.lbl_file.setObjectName("fileInfo")
        self.lbl_file.setWordWrap(True)
        self.lbl_file.setAlignment(Qt.AlignCenter)
        file_layout.addWidget(self.lbl_file)

        root.addWidget(file_card)

        # ---- 转换设置卡片 ----
        opt_card = QFrame()
        opt_card.setObjectName("card")
        grid = QGridLayout(opt_card)
        grid.setContentsMargins(24, 16, 24, 16)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)

        grid.addWidget(self._label("导出类型"), 0, 0)
        self.cmb_type = QComboBox()
        self.cmb_type.setMinimumHeight(34)
        self.cmb_type.currentTextChanged.connect(self._on_type_changed)
        grid.addWidget(self.cmb_type, 0, 1)

        grid.addWidget(self._label("导出位置"), 1, 0)
        loc_row = QHBoxLayout()
        self.edt_dir = QLineEdit()
        self.edt_dir.setMinimumHeight(34)
        self.edt_dir.setPlaceholderText("默认与源文件同目录")
        self.edt_dir.setReadOnly(True)
        loc_row.addWidget(self.edt_dir, 1)
        self.btn_dir = QPushButton("浏览…")
        self.btn_dir.setMinimumHeight(34)
        self.btn_dir.setCursor(Qt.PointingHandCursor)
        self.btn_dir.clicked.connect(self._pick_dir)
        loc_row.addWidget(self.btn_dir)
        grid.addLayout(loc_row, 1, 1)

        grid.addWidget(self._label("导出文件名"), 2, 0)
        self.edt_name = QLineEdit()
        self.edt_name.setMinimumHeight(34)
        self.edt_name.setPlaceholderText("选择文件后自动生成")
        grid.addWidget(self.edt_name, 2, 1)

        root.addWidget(opt_card)

        # ---- 转换按钮 ----
        self.btn_convert = QPushButton("开始转换")
        self.btn_convert.setObjectName("convertBtn")
        self.btn_convert.setMinimumHeight(46)
        self.btn_convert.setCursor(Qt.PointingHandCursor)
        self.btn_convert.setEnabled(False)
        self.btn_convert.clicked.connect(self._start_convert)
        root.addWidget(self.btn_convert)

        # ---- 转换记录区 ----
        root.addWidget(self._label("转换记录"))
        self.txt_log = QTextEdit()
        self.txt_log.setObjectName("logBox")
        self.txt_log.setReadOnly(True)
        self.txt_log.setMinimumHeight(100)
        root.addWidget(self.txt_log, 1)

        # ---- 底部支持格式 ----
        foot_card = QFrame()
        foot_card.setObjectName("footCard")
        foot_layout = QVBoxLayout(foot_card)
        foot_layout.setContentsMargins(20, 12, 20, 12)
        foot_layout.setSpacing(6)

        foot_title = QLabel("支持的文件类型")
        foot_title.setObjectName("footTitle")
        foot_layout.addWidget(foot_title)

        for cat_name, exts in registry.SUPPORTED_TYPES:
            row = QHBoxLayout()
            row.setSpacing(8)
            cat_lbl = QLabel(cat_name)
            cat_lbl.setObjectName("catLabel")
            cat_lbl.setFixedWidth(40)
            row.addWidget(cat_lbl)
            exts_lbl = QLabel("  ".join(exts))
            exts_lbl.setObjectName("extsLabel")
            exts_lbl.setWordWrap(True)
            row.addWidget(exts_lbl, 1)
            foot_layout.addLayout(row)

        root.addWidget(foot_card)

    def _label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("fieldLabel")
        return lbl

    # ---------------------------------------------------------- 交互逻辑
    def _pick_file(self):
        all_exts = [e for _cat, exts in registry.SUPPORTED_TYPES for e in exts]
        all_filter = "所有支持的文件 (" + " ".join(f"*.{e}" for e in all_exts) + ")"
        filters = all_filter + ";;" + ";;".join(registry.FILE_FILTERS.values())
        path, _ = QFileDialog.getOpenFileName(self, "选择要转换的文件", "", filters)
        if not path:
            return
        self._set_source(path)

    def _set_source(self, path: str):
        self._src_path = path
        ext = os.path.splitext(path)[1].lstrip(".").lower()
        size = os.path.getsize(path)
        self.lbl_file.setText(
            f"{os.path.basename(path)}\n"
            f"类型：{ext.upper()}（{registry.category_name(ext)}） · 大小：{_human_size(size)}"
        )

        self.cmb_type.blockSignals(True)
        self.cmb_type.clear()
        self.cmb_type.addItems(registry.get_targets(path))
        self.cmb_type.blockSignals(False)

        self.edt_dir.setText(os.path.dirname(path))

        if self.cmb_type.count() > 0:
            self._update_filename()

        self.btn_convert.setEnabled(self.cmb_type.count() > 0)

    def _pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "选择导出位置", self.edt_dir.text() or "")
        if d:
            self.edt_dir.setText(d)

    def _on_type_changed(self, _):
        self._update_filename()

    def _update_filename(self):
        if not self._src_path:
            return
        base = os.path.splitext(os.path.basename(self._src_path))[0]
        ext = self.cmb_type.currentText().strip()
        if ext:
            self.edt_name.setText(f"{base}.{ext}")

    def _start_convert(self):
        if not self._src_path or not os.path.exists(self._src_path):
            QMessageBox.warning(self, "提示", "请先选择有效的源文件")
            return

        out_ext = self.cmb_type.currentText().strip()
        out_name = self.edt_name.text().strip()
        if not out_ext:
            QMessageBox.warning(self, "提示", "请选择导出类型")
            return
        if not out_name:
            self._update_filename()
            out_name = self.edt_name.text().strip()
        if not out_name.lower().endswith("." + out_ext.lower()):
            out_name = f"{os.path.splitext(out_name)[0]}.{out_ext}"
            self.edt_name.setText(out_name)

        out_dir = self.edt_dir.text().strip() or os.path.dirname(self._src_path)
        dst = os.path.join(out_dir, out_name)

        if os.path.abspath(dst).lower() == os.path.abspath(self._src_path).lower():
            QMessageBox.warning(self, "提示", "目标文件与源文件相同，请修改文件名或格式")
            return
        if os.path.exists(dst):
            ret = QMessageBox.question(
                self, "确认覆盖", f"目标文件已存在：\n{dst}\n\n是否覆盖？",
            )
            if ret != QMessageBox.StandardButton.Yes:
                return

        os.makedirs(out_dir, exist_ok=True)

        self._last_src_name = os.path.basename(self._src_path)
        self._last_dst_ext = out_ext
        self.btn_convert.setEnabled(False)
        self.btn_pick.setEnabled(False)
        self.cmb_type.setEnabled(False)
        self.edt_name.setEnabled(False)
        self.btn_dir.setEnabled(False)

        self._worker = ConvertWorker(self._src_path, dst)
        self._worker.finished_ok.connect(self._on_success)
        self._worker.failed.connect(self._on_fail)
        self._worker.start()

    def _on_success(self, dst: str):
        self._enable_controls()
        self._record(True, dst=dst)
        QMessageBox.information(
            self, "转换成功",
            f"文件已导出到：\n{dst}",
        )

    def _on_fail(self, err: str):
        self._enable_controls()
        self._record(False, err=err)
        QMessageBox.critical(self, "转换失败", str(err))

    def _enable_controls(self):
        self.btn_convert.setEnabled(True)
        self.btn_pick.setEnabled(True)
        self.cmb_type.setEnabled(True)
        self.edt_name.setEnabled(True)
        self.btn_dir.setEnabled(True)

    def _record(self, ok: bool, dst: str = "", err: str = ""):
        ts = time.strftime("%H:%M:%S")
        src_name = getattr(self, "_last_src_name", "")
        dst_ext = getattr(self, "_last_dst_ext", "")
        if ok:
            self.txt_log.append(f"[{ts}] {src_name} 转换成 {dst_ext} 成功，转换后文件位于 {dst}")
        else:
            msg = f"[{ts}] {src_name} 转换成 {dst_ext} 失败"
            if err:
                msg += f"（{err}）"
            self.txt_log.append(msg)


# ------------------------------------------------------------------ 主窗口
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(ICON_PATH))
        self.resize(920, 720)

        self._build_ui()
        self._apply_style()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        h = QHBoxLayout(central)
        h.setContentsMargins(10, 10, 10, 10)
        h.setSpacing(10)

        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(6)
        h.addLayout(left)

        self.nav = QListWidget()
        self.nav.setObjectName("navList")
        self.nav.setFixedWidth(170)
        left.addWidget(self.nav, 1)

        # 左下角作者署名
        self.lbl_author = QLabel("作者2282090729@qq.com")
        self.lbl_author.setObjectName("authorLabel")
        self.lbl_author.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lbl_author.setContentsMargins(4, 0, 0, 0)
        self.lbl_author.setTextInteractionFlags(Qt.TextSelectableByMouse)
        left.addWidget(self.lbl_author)

        self.stack = QStackedWidget()
        h.addWidget(self.stack, 1)

        pages = [
            ("文件转换", ConvertPage()),
            ("提取PDF文字", PdfToolPage()),
            ("文件检索", SearchToolPage()),
            ("生成二维码", QrCodeToolPage()),
            ("压缩打包", CompressPage()),
            ("解压", DecompressPage()),
            ("文件加密", EncryptPage()),
            ("文件解密", DecryptPage()),
        ]
        for name, page in pages:
            self.nav.addItem(name)
            self.stack.addWidget(page)

        self.nav.setCurrentRow(0)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)

    def _apply_style(self):
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background: #ffffff; color: #1a1a1a; }
            QLabel { color: #1a1a1a; }
            #pageTitle { font-size: 22px; font-weight: 700; color: #000000; }
            #card {
                background: #ffffff; border-radius: 12px;
                border: 1px solid #d9d9d9;
            }
            #footCard {
                background: #f5f5f5; border-radius: 12px;
                border: 1px solid #d9d9d9;
            }
            #fieldLabel { font-size: 14px; color: #555555; }
            #authorLabel { font-size: 11px; color: #999999; background: transparent; }
            #fileInfo { font-size: 14px; color: #000000; }
            #footTitle { font-size: 13px; color: #000000; font-weight: 600; }
            #catLabel { font-size: 13px; color: #000000; font-weight: 600; }
            #extsLabel { font-size: 12px; color: #666666; }
            #qrPreview {
                background: #fafafa; border: 1px dashed #cccccc;
                border-radius: 8px; color: #888888;
            }
            QPushButton {
                background: #000000; color: #ffffff;
                border: 1px solid #000000; border-radius: 8px;
                font-size: 14px; padding: 8px 16px;
            }
            QPushButton:hover { background: #333333; border-color: #333333; }
            QPushButton:disabled { background: #cccccc; color: #888888; border-color: #cccccc; }
            #primaryBtn {
                background: #000000; color: #ffffff; border: none;
                font-size: 16px; font-weight: 600;
            }
            #primaryBtn:hover { background: #333333; }
            #primaryBtn:disabled { background: #cccccc; color: #888888; }
            #convertBtn {
                background: #000000; color: #ffffff; border: none;
                font-size: 16px; font-weight: 600;
            }
            #convertBtn:hover { background: #333333; }
            #convertBtn:disabled { background: #cccccc; color: #888888; }
            QComboBox, QLineEdit {
                background: #ffffff; color: #1a1a1a;
                border: 1px solid #cccccc; border-radius: 8px;
                padding: 4px 10px; font-size: 14px;
            }
            QComboBox:disabled, QLineEdit:disabled { color: #aaaaaa; }
            QComboBox QAbstractItemView {
                background: #ffffff; color: #1a1a1a;
                selection-background-color: #000000; selection-color: #ffffff;
            }
            #logBox {
                background: #fafafa; color: #1a1a1a;
                border: 1px solid #d9d9d9; border-radius: 8px;
                font-family: Consolas, monospace; font-size: 12px;
            }
            #navList {
                background: #f5f5f5; color: #1a1a1a;
                border: 1px solid #e0e0e0; border-radius: 14px;
                font-size: 14px; outline: none; padding: 8px;
            }
            #navList::item {
                padding: 12px 10px; margin: 3px 4px;
                border-radius: 10px;
            }
            #navList::item:selected { background: #000000; color: #ffffff; }
            #navList::item:hover { background: #e4e4e4; }
            QMessageBox { background: #ffffff; }
            """
        )


def _human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024
    return f"{n:.1f} TB"


def run():
    app = QApplication.instance() or QApplication([])
    app.setFont(QFont("Microsoft YaHei UI", 10))
    win = MainWindow()
    win.show()
    return app.exec()
