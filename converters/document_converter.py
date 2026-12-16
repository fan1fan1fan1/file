# -*- coding: utf-8 -*-
"""文档格式转换。

组合两种手段：
    1. python-docx：纯文本类读写（docx -> txt / md / html，txt / md / html -> docx），
       无需安装 Office，速度快；
    2. MS Word COM（pywin32）：doc / pdf / rtf / odt 等需要 Office 引擎的格式，
       doc -> docx/pdf/txt/html/rtf/odt，docx -> pdf/doc/rtf/odt，pdf -> docx/doc 等。

仅当目标需要 Office 引擎时才启动 Word，且用完即退出，避免残留进程。
"""

from __future__ import annotations

import os
import re

# ------------------------------------------------------------------ python-docx 部分
def _read_docx_text(path: str) -> list[str]:
    from docx import Document
    doc = Document(path)
    lines = [p.text for p in doc.paragraphs]
    # 表格内容也一并提取
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            lines.append("\t".join(cells))
    return lines


def _write_docx_from_text(text: str, path: str, log=None):
    from docx import Document
    doc = Document()
    for raw in text.splitlines():
        line = raw.rstrip()
        if line.strip() == "":
            doc.add_paragraph("")
        else:
            doc.add_paragraph(line)
    doc.save(path)
    if log:
        log("已生成 Word 文档")


def _docx_to_text(src: str, dst: str, log=None):
    lines = _read_docx_text(src)
    with open(dst, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def _docx_to_markdown(src: str, dst: str, log=None):
    lines = _read_docx_text(src)
    with open(dst, "w", encoding="utf-8") as f:
        f.write("\n\n".join(lines))


def _docx_to_html(src: str, dst: str, log=None):
    lines = _read_docx_text(src)
    body = "".join(f"<p>{_escape_html(l)}</p>" for l in lines)
    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<title>导出文档</title></head><body>"
        f"{body}</body></html>"
    )
    with open(dst, "w", encoding="utf-8") as f:
        f.write(html)


def _escape_html(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _read_plain_text(path: str, log=None) -> str:
    """读取 txt / md / html 为纯文本。"""
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    if path.lower().endswith((".html", ".htm")):
        content = _html_to_text(content)
    return content


def _html_to_text(html: str) -> str:
    html = re.sub(r"<script.*?</script>", "", html, flags=re.S | re.I)
    html = re.sub(r"<style.*?</style>", "", html, flags=re.S | re.I)
    html = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    html = re.sub(r"</p>", "\n\n", html, flags=re.I)
    html = re.sub(r"<[^>]+>", "", html)
    html = re.sub(r"&nbsp;", " ", html)
    html = re.sub(r"&amp;", "&", html)
    html = re.sub(r"&lt;", "<", html)
    html = re.sub(r"&gt;", ">", html)
    return html


# ------------------------------------------------------------------ Word COM 部分
_WORD_FORMATS = {
    "docx": 16,  # wdFormatXMLDocument
    "doc": 0,    # wdFormatDocument
    "pdf": 17,   # wdFormatPDF
    "txt": 2,    # wdFormatText
    "html": 8,   # wdFormatHTML
    "rtf": 6,    # wdFormatRTF
    "odt": 23,   # wdFormatOpenDocumentText
}


def _word_convert(src: str, dst: str, fmt: int, log=None):
    """用 Word COM 打开源文件并另存为目标格式。"""
    import pythoncom
    import win32com.client as win32

    pythoncom.CoInitialize()
    word = None
    doc = None
    try:
        if log:
            log("正在启动 Microsoft Word 引擎…")
        word = win32.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0

        doc = word.Documents.Open(
            os.path.abspath(src),
            ConfirmConversions=False,
            ReadOnly=True,
            AddToRecentFiles=False,
        )
        doc.SaveAs2(os.path.abspath(dst), FileFormat=fmt)
        if log:
            log("已通过 Word 保存目标文件")
    finally:
        try:
            if doc is not None:
                doc.Close(SaveChanges=False)
        except Exception:
            pass
        try:
            if word is not None:
                word.Quit()
        except Exception:
            pass
        pythoncom.CoUninitialize()


# ------------------------------------------------------------------ 总入口
def convert(src: str, dst: str, log=None):
    src_ext = src.rsplit(".", 1)[-1].lower()
    dst_ext = dst.rsplit(".", 1)[-1].lower()

    # ---- 用 python-docx 处理的部分（无需 Office） ----
    if src_ext == "docx" and dst_ext in ("txt", "md", "html"):
        {
            "txt": _docx_to_text,
            "md": _docx_to_markdown,
            "html": _docx_to_html,
        }[dst_ext](src, dst, log=log)
        return

    if src_ext in ("txt", "md", "html", "htm") and dst_ext == "docx":
        text = _read_plain_text(src, log=log)
        _write_docx_from_text(text, dst, log=log)
        return

    # ---- 其余交给 Word COM ----
    if src_ext in ("docx", "doc", "pdf", "rtf", "odt", "txt", "md", "html", "htm"):
        fmt = _WORD_FORMATS.get(dst_ext)
        if fmt is None:
            raise ValueError(f"不支持的目标格式：{dst_ext}")
        _word_convert(src, dst, fmt, log=log)
        return

    raise ValueError(f"不支持的文档转换：{src_ext} -> {dst_ext}")


def extract_pdf_text(src: str, log=None) -> str:
    """提取 PDF 中的纯文本。

    策略：先用 PyMuPDF 提取（最完整、最快）；若结果疑似乱码
    （中文字体缺 ToUnicode 映射时会出现私有区/替换字符），
    自动回退到 Word 引擎重新提取，保证中文正确。
    """
    text = _pdf_text_by_pymupdf(src, log)
    if text.strip() and not _looks_garbled(text):
        return text

    if log:
        log("检测到文字编码异常，改用 Word 引擎重新提取…")
    try:
        word_text = _pdf_text_by_word(src, log)
        if word_text.strip():
            return word_text
    except Exception:  # noqa: BLE001
        pass
    return text


def _pdf_text_by_pymupdf(src: str, log=None) -> str:
    try:
        import pymupdf
    except ImportError:  # 兼容旧版
        import fitz as pymupdf

    if log:
        log("正在解析 PDF…")
    doc = pymupdf.open(src)
    try:
        parts = [page.get_text() for page in doc]
        return "\n\n".join(parts)
    finally:
        doc.close()


def _pdf_text_by_word(src: str, log=None) -> str:
    import pythoncom
    import win32com.client as win32

    pythoncom.CoInitialize()
    word = None
    doc = None
    try:
        if log:
            log("正在启动 Microsoft Word 引擎…")
        word = win32.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        doc = word.Documents.Open(
            os.path.abspath(src), ConfirmConversions=False, ReadOnly=True
        )
        return doc.Content.Text
    finally:
        try:
            if doc is not None:
                doc.Close(SaveChanges=False)
        except Exception:
            pass
        try:
            if word is not None:
                word.Quit()
        except Exception:
            pass
        pythoncom.CoUninitialize()


def _looks_garbled(text: str) -> bool:
    """检测文本是否疑似乱码。

    CID 字体缺 ToUnicode 映射时，PyMuPDF 提取的结果会落入
    私有区(U+E000-U+F8FF)或替换字符(U+FFFD)，据此判定。
    """
    if not text:
        return False
    total = len(text)
    bad = sum(1 for ch in text if 0xE000 <= ord(ch) <= 0xF8FF) + text.count("\ufffd")
    return bad > 0 and (bad / total) > 0.05
