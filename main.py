# -*- coding: utf-8 -*-
"""文件转换器 —— 程序入口。

运行方式（二选一）：
    1. 命令行：python main.py
    2. 双击 run.bat
"""

import sys

if __name__ == "__main__":
    from converter_app import run
    sys.exit(run())
