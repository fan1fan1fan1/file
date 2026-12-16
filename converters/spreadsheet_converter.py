# -*- coding: utf-8 -*-
"""表格格式转换（openpyxl + Excel COM）。

    - xlsx -> csv：openpyxl 直接读取，无需 Office；
    - csv -> xlsx：openpyxl 写入，自动识别 utf-8-sig / gbk 编码；
    - xls -> xlsx / csv：Excel COM 打开另存；
    - xlsx / xls / csv -> pdf：Excel COM 导出 PDF。
"""

from __future__ import annotations

import csv
import os


# ------------------------------------------------------------------ openpyxl 部分
def _xlsx_to_csv(src: str, dst: str, log=None):
    from openpyxl import load_workbook
    wb = load_workbook(src, read_only=True, data_only=True)
    ws = wb.active
    with open(dst, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        for row in ws.iter_rows(values_only=True):
            writer.writerow(["" if c is None else str(c) for c in row])
    if log:
        log("已导出 CSV（UTF-8 带 BOM，Excel 可直接打开）")


def _csv_to_xlsx(src: str, dst: str, log=None):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"

    with open(src, "r", encoding="utf-8-sig", errors="ignore") as f:
        content = f.read()
    rows = list(csv.reader(content.splitlines()))
    for row in rows:
        ws.append(row)
    wb.save(dst)
    if log:
        log("已生成 Excel 工作簿")


# ------------------------------------------------------------------ Excel COM 部分
def _export_pdf_with_printer(wb, dst, log=None):
    """Excel 导出 PDF 需要一个可用的默认打印机。

    部分机器的默认打印机（如 OneNote 虚拟打印机）无法用于 PDF 导出，
    这里临时切换到 "Microsoft Print to PDF"，导出后还原原默认打印机。
    """
    import win32print

    original = None
    switched = False
    try:
        try:
            original = win32print.GetDefaultPrinter()
        except Exception:
            original = None

        target_printer = None
        try:
            for p in win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL, None, 1):
                if "Microsoft Print to PDF" in p[2]:
                    target_printer = p[2]
                    break
        except Exception:
            target_printer = None

        if target_printer and target_printer != original:
            if log:
                log("正在切换默认打印机以导出 PDF…")
            win32print.SetDefaultPrinter(target_printer)
            switched = True

        wb.ExportAsFixedFormat(0, os.path.abspath(dst))
    finally:
        if switched and original:
            try:
                win32print.SetDefaultPrinter(original)
            except Exception:
                pass


def _excel_convert(src: str, dst: str, target: str, log=None):
    """用 Excel COM 打开源文件并另存为 xlsx / csv，或导出为 pdf。"""
    import pythoncom
    import win32com.client as win32

    pythoncom.CoInitialize()
    excel = None
    wb = None
    try:
        if log:
            log("正在启动 Microsoft Excel 引擎…")
        excel = win32.DispatchEx("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False

        wb = excel.Workbooks.Open(os.path.abspath(src), ReadOnly=True)

        if target == "pdf":
            _export_pdf_with_printer(wb, dst, log=log)
        elif target == "xlsx":
            # 51 = xlOpenXMLWorkbook
            wb.SaveAs(os.path.abspath(dst), FileFormat=51)
        elif target == "csv":
            # 62 = xlCSVUTF8
            wb.SaveAs(os.path.abspath(dst), FileFormat=62)
        else:
            raise ValueError(f"不支持的表格目标：{target}")
        if log:
            log("已通过 Excel 保存目标文件")
    finally:
        try:
            if wb is not None:
                wb.Close(SaveChanges=False)
        except Exception:
            pass
        try:
            if excel is not None:
                excel.Quit()
        except Exception:
            pass
        pythoncom.CoUninitialize()


# ------------------------------------------------------------------ 总入口
def convert(src: str, dst: str, log=None):
    src_ext = src.rsplit(".", 1)[-1].lower()
    dst_ext = dst.rsplit(".", 1)[-1].lower()

    if src_ext == "xlsx" and dst_ext == "csv":
        _xlsx_to_csv(src, dst, log=log)
        return

    if src_ext == "csv" and dst_ext == "xlsx":
        _csv_to_xlsx(src, dst, log=log)
        return

    # xls 源、以及所有 pdf 目标都交给 Excel COM
    if src_ext in ("xlsx", "xls", "csv"):
        _excel_convert(src, dst, dst_ext, log=log)
        return

    raise ValueError(f"不支持的表格转换：{src_ext} -> {dst_ext}")
