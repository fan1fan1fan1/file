# -*- coding: utf-8 -*-
"""音视频格式转换（基于 subprocess 调用 ffmpeg）。

    - 视频 -> 视频：重新封装/转码为 mp4 / mov / avi / mkv / webm；
    - 视频 -> 音频：提取音轨，导出 mp3 / wav / m4a / ogg / flac / aac；
    - 音频 -> 音频：转码为其它音频格式。

ffmpeg 查找顺序：
    1. imageio_ffmpeg 内置的 ffmpeg（随 exe 打包，无需用户额外安装）
    2. 系统 PATH 中的 ffmpeg
"""

from __future__ import annotations

import os
import shutil
import subprocess

# 目标视频格式 -> (视频编码, 音频编码)
_VIDEO_CODECS = {
    "mp4": ("libx264", "aac"),
    "mov": ("libx264", "aac"),
    "mkv": ("libx264", "aac"),
    "avi": ("libxvid", "libmp3lame"),
    "webm": ("libvpx", "libvorbis"),
}

# 目标音频格式 -> 编码器
_AUDIO_CODECS = {
    "mp3": "libmp3lame",
    "wav": "pcm_s16le",
    "m4a": "aac",
    "ogg": "libvorbis",
    "flac": "flac",
    "aac": "aac",
}

# ffmpeg 可执行文件路径（缓存）
_ffmpeg_exe: str | None = None


def _get_ffmpeg() -> str:
    """定位 ffmpeg 可执行文件。优先使用 imageio_ffmpeg 内置版本。"""
    global _ffmpeg_exe
    if _ffmpeg_exe and os.path.isfile(_ffmpeg_exe):
        return _ffmpeg_exe

    # 1. 尝试 imageio_ffmpeg 内置的 ffmpeg
    try:
        import imageio_ffmpeg

        path = imageio_ffmpeg.get_ffmpeg_exe()
        if path and os.path.isfile(path):
            _ffmpeg_exe = path
            return path
    except Exception:
        pass

    # 2. 系统 PATH 中的 ffmpeg
    sys_path = shutil.which("ffmpeg")
    if sys_path:
        _ffmpeg_exe = sys_path
        return sys_path

    raise FileNotFoundError(
        "未找到 ffmpeg，无法转换音视频。请安装 imageio-ffmpeg 或将 ffmpeg 加入系统 PATH。"
    )


def _run_ffmpeg(args: list[str], log=None) -> None:
    """执行 ffmpeg 命令，失败时抛出包含 stderr 的异常。"""
    ffmpeg = _get_ffmpeg()
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"] + args

    if log:
        log(f"执行：{' '.join(cmd)}")

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        # ffmpeg 错误信息通常在 stderr 最后几行
        err_lines = result.stderr.strip().splitlines()
        tail = "\n".join(err_lines[-6:]) if err_lines else "未知错误"
        raise RuntimeError(f"ffmpeg 执行失败：{tail}")


def convert_video(src: str, dst: str, log=None):
    """视频 -> 视频 转码。"""
    dst_ext = dst.rsplit(".", 1)[-1].lower()
    vcodec, acodec = _VIDEO_CODECS.get(dst_ext, ("libx264", "aac"))

    if log:
        log(f"视频转码：{os.path.basename(src)} -> {dst_ext}（{vcodec}/{acodec}）")

    _run_ffmpeg(
        [
            "-i", src,
            "-c:v", vcodec,
            "-c:a", acodec,
            dst,
        ],
        log=log,
    )


def extract_audio(src: str, dst: str, log=None):
    """视频 -> 音频，提取音轨。"""
    dst_ext = dst.rsplit(".", 1)[-1].lower()
    codec = _AUDIO_CODECS.get(dst_ext)

    if log:
        log(f"提取音轨：{os.path.basename(src)} -> {dst_ext}")

    args = ["-i", src, "-vn"]  # -vn = 去除视频流
    if codec:
        args += ["-c:a", codec]
    args += [dst]

    _run_ffmpeg(args, log=log)


def convert_audio(src: str, dst: str, log=None):
    """音频 -> 音频 转码。"""
    dst_ext = dst.rsplit(".", 1)[-1].lower()
    codec = _AUDIO_CODECS.get(dst_ext)

    if log:
        log(f"音频转码：{os.path.basename(src)} -> {dst_ext}")

    args = ["-i", src]
    if codec:
        args += ["-c:a", codec]
    args += [dst]

    _run_ffmpeg(args, log=log)
