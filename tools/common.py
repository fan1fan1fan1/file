# -*- coding: utf-8 -*-
"""工具页通用组件。"""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal


class Task(QThread):
    """在后台线程执行一个函数，避免阻塞界面。

    用法：
        self._task = Task(lambda: do_work(...))
        self._task.done.connect(self._on_ok)
        self._task.error.connect(self._on_err)
        self._task.start()
    """

    done = Signal(object)   # 成功时的返回值
    error = Signal(str)     # 失败时的错误信息

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        try:
            self.done.emit(self._fn())
        except Exception as e:  # noqa: BLE001
            self.error.emit(str(e))
