# -*- coding: utf-8 -*-
"""格式支持表与转换调度中心。

本模块是"格式 -> 可导出格式"的唯一权威来源，也是转换的入口。
新增一种格式转换时：
    1. 在对应分类列表里登记源格式；
    2. 在 *_TARGETS 里登记可导出的目标格式；
    3. 在 convert() 里按分类派发到具体转换器。
"""

from __future__ import annotations

import os

# ---------------------------------------------------------------- 格式分类
IMAGE_FORMATS = ["png", "jpg", "jpeg", "bmp", "gif", "webp", "tiff", "tif", "ico"]
AUDIO_FORMATS = ["mp3", "wav", "m4a", "ogg", "flac", "aac"]
VIDEO_FORMATS = ["mp4", "mov", "avi", "mkv", "webm", "flv", "wmv", "mpg", "mpeg"]
DOCUMENT_FORMATS = ["docx", "doc", "pdf", "txt", "md", "html", "htm", "rtf", "odt"]
SPREADSHEET_FORMATS = ["xlsx", "xls", "csv"]

# ---------------------------------------------------------------- 可导出的目标格式
IMAGE_TARGETS = ["png", "jpg", "jpeg", "bmp", "gif", "webp", "tiff"]
AUDIO_TARGETS = ["mp3", "wav", "m4a", "ogg", "flac", "aac"]
VIDEO_TARGETS = ["mp4", "mov", "avi", "mkv", "webm"]

# 文档：源格式 -> 可导出格式
DOCUMENT_TARGETS = {
    "docx": ["pdf", "doc", "txt", "html", "md", "rtf", "odt"],
    "doc": ["docx", "pdf", "txt", "html", "rtf", "odt"],
    "pdf": ["docx", "doc"],
    "txt": ["docx", "pdf", "doc", "html", "md", "rtf"],
    "md": ["docx", "pdf", "doc", "html", "txt", "rtf"],
    "html": ["docx", "pdf", "doc", "txt", "md", "rtf"],
    "htm": ["docx", "pdf", "doc", "txt", "md", "rtf"],
    "rtf": ["docx", "pdf", "doc", "txt", "html"],
    "odt": ["docx", "pdf", "doc", "txt", "html"],
}

# 表格：源格式 -> 可导出格式
SPREADSHEET_TARGETS = {
    "xlsx": ["csv", "pdf"],
    "xls": ["xlsx", "csv", "pdf"],
    "csv": ["xlsx", "pdf"],
}

# ---------------------------------------------------------------- 展示用
# 界面底部展示的"支持的文件类型"
SUPPORTED_TYPES = [
    ("图片", ["png", "jpg", "jpeg", "bmp", "gif", "webp", "tiff", "ico"]),
    ("音频", ["mp3", "wav", "m4a", "ogg", "flac", "aac"]),
    ("视频", ["mp4", "mov", "avi", "mkv", "webm", "flv", "wmv"]),
    ("文档", ["doc", "docx", "pdf", "txt", "md", "html", "rtf", "odt"]),
    ("表格", ["xlsx", "xls", "csv"]),
]

FILE_FILTERS = {
    "图片": "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif *.webp *.tiff *.ico)",
    "音频": "音频文件 (*.mp3 *.wav *.m4a *.ogg *.flac *.aac)",
    "视频": "视频文件 (*.mp4 *.mov *.avi *.mkv *.webm *.flv *.wmv *.mpg *.mpeg)",
    "文档": "文档文件 (*.doc *.docx *.pdf *.txt *.md *.html *.htm *.rtf *.odt)",
    "表格": "表格文件 (*.xlsx *.xls *.csv)",
}


def _ext(path: str) -> str:
    return os.path.splitext(path)[1].lstrip(".").lower()


def category_of(ext: str) -> str:
    ext = ext.lower()
    if ext in IMAGE_FORMATS:
        return "image"
    if ext in AUDIO_FORMATS:
        return "audio"
    if ext in VIDEO_FORMATS:
        return "video"
    if ext in DOCUMENT_FORMATS:
        return "document"
    if ext in SPREADSHEET_FORMATS:
        return "spreadsheet"
    return "unknown"


def is_supported(path: str) -> bool:
    return category_of(_ext(path)) != "unknown"


def get_targets(src_path: str):
    """根据源文件返回可导出的目标格式列表（不含源自身格式）。"""
    ext = _ext(src_path)
    cat = category_of(ext)
    if cat == "image":
        return [t for t in IMAGE_TARGETS if t != ext]
    if cat == "video":
        return [t for t in VIDEO_TARGETS + AUDIO_TARGETS if t != ext]
    if cat == "audio":
        return [t for t in AUDIO_TARGETS if t != ext]
    if cat == "document":
        return [t for t in DOCUMENT_TARGETS.get(ext, []) if t != ext]
    if cat == "spreadsheet":
        return [t for t in SPREADSHEET_TARGETS.get(ext, []) if t != ext]
    return []


def category_name(ext: str) -> str:
    return {
        "image": "图片",
        "audio": "音频",
        "video": "视频",
        "document": "文档",
        "spreadsheet": "表格",
        "unknown": "未知",
    }[category_of(ext)]


# ---------------------------------------------------------------- 转换调度
def convert(src: str, dst: str, log=None):
    """执行一次格式转换。

    :param src: 源文件绝对路径
    :param dst: 目标文件绝对路径
    :param log: 可选的回调 log(str)，用于输出进度信息
    :return: 目标文件路径
    """
    def _log(msg: str):
        if log:
            log(msg)

    src_ext = _ext(src)
    dst_ext = _ext(dst)
    cat = category_of(src_ext)

    _log(f"开始转换：{os.path.basename(src)} -> {os.path.basename(dst)}")

    if cat == "image":
        from . import image_converter
        image_converter.convert(src, dst, log=_log)
    elif cat == "audio":
        from . import media_converter
        media_converter.convert_audio(src, dst, log=_log)
    elif cat == "video":
        from . import media_converter
        if dst_ext in AUDIO_FORMATS:
            media_converter.extract_audio(src, dst, log=_log)
        else:
            media_converter.convert_video(src, dst, log=_log)
    elif cat == "document":
        from . import document_converter
        document_converter.convert(src, dst, log=_log)
    elif cat == "spreadsheet":
        from . import spreadsheet_converter
        spreadsheet_converter.convert(src, dst, log=_log)
    else:
        raise ValueError(f"不支持的源文件格式：{src_ext}")

    _log(f"转换完成：{dst}")
    return dst
