# -*- coding: utf-8 -*-
"""音视频格式转换（基于 moviepy + 内置 ffmpeg）。

    - 视频 -> 视频：重新封装/转码为 mp4 / mov / avi / mkv / webm；
    - 视频 -> 音频：提取音轨，导出 mp3 / wav / m4a / ogg / flac / aac；
    - 音频 -> 音频：转码为其它音频格式。

moviepy 已通过 imageio-ffmpeg 内置 ffmpeg，无需单独安装 ffmpeg。
"""

from __future__ import annotations

import os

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


def convert_video(src: str, dst: str, log=None):
    from moviepy import VideoFileClip

    dst_ext = dst.rsplit(".", 1)[-1].lower()
    vcodec, acodec = _VIDEO_CODECS.get(dst_ext, ("libx264", "aac"))

    clip = VideoFileClip(src)
    try:
        if log:
            log(f"视频时长 {clip.duration:.1f}s，开始转码（{vcodec}）…")
        clip.write_videofile(
            dst,
            codec=vcodec,
            audio_codec=acodec,
            logger=None,
        )
    finally:
        clip.close()


def extract_audio(src: str, dst: str, log=None):
    from moviepy import VideoFileClip

    clip = VideoFileClip(src)
    try:
        if clip.audio is None:
            raise ValueError("该视频没有音轨")
        if log:
            log("正在提取音轨…")
        clip.audio.write_audiofile(dst, logger=None)
    finally:
        clip.close()


def convert_audio(src: str, dst: str, log=None):
    from moviepy import AudioFileClip

    dst_ext = dst.rsplit(".", 1)[-1].lower()
    codec = _AUDIO_CODECS.get(dst_ext)

    clip = AudioFileClip(src)
    try:
        if log:
            log(f"音频时长 {clip.duration:.1f}s，开始转码…")
        clip.write_audiofile(dst, codec=codec, logger=None)
    finally:
        clip.close()
