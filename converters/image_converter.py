# -*- coding: utf-8 -*-
"""图片格式转换（基于 Pillow）。

支持：png / jpg / jpeg / bmp / gif / webp / tiff 等互转。
注意：
    - 目标为 jpg / bmp 等不支持透明通道时，自动去除 alpha 通道；
    - 目标为 gif 时转为调色板模式；
    - gif 动画仅导出首帧。
"""

from __future__ import annotations

from PIL import Image

# 目标格式 -> 保存参数
_SAVE_PARAMS = {
    "jpg": {"quality": 95},
    "jpeg": {"quality": 95},
    "png": {"optimize": True},
    "webp": {"quality": 95},
}


def convert(src: str, dst: str, log=None):
    dst_ext = dst.rsplit(".", 1)[-1].lower()

    with Image.open(src) as im:
        if log:
            log(f"原始图片：{im.format} {im.size} 模式 {im.mode}")

        # GIF/动图只取首帧
        if getattr(im, "is_animated", False):
            if log:
                log("检测到动图，仅导出首帧")
            im.seek(0)

        im = im.convert(_target_mode(im, dst_ext))

        params = _SAVE_PARAMS.get(dst_ext, {})
        im.save(dst, **params)

    if log:
        log("图片已保存")


def _target_mode(im: Image.Image, dst_ext: str) -> str:
    """根据目标格式选择 Pillow 模式。"""
    if dst_ext in ("jpg", "jpeg", "bmp"):
        # 这些格式不支持 alpha 通道
        if im.mode in ("RGBA", "LA", "P", "PA"):
            return "RGB"
    if dst_ext == "gif":
        return "P"
    return im.mode if im.mode in ("RGB", "RGBA", "L", "P") else "RGB"
