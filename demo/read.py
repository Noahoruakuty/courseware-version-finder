#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模拟 ug-document / qa 的正文供给部分 —— 只给文本，不做任何判定。

真实能力归属：文档专家。本工具用 Python 标准库直接解析 docx（zipfile + XML），
读出 Word 页眉与正文，按行号打印，供上层按规则自行判断。不依赖 macOS 的
textutil，Windows / Linux 同样可跑。

它不判断哪份是当前学案、不判断新旧、不排除答案卷——这些由调用方完成。

用法：
    python3 demo/read.py samples/A.docx
    python3 demo/read.py samples/A.docx samples/B.docx
"""

import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _para_text(p):
    """取一个 <w:p> 的可见文字，按文档顺序拼接。

    w:t 取文本，w:tab 转制表符，w:br / w:cr 转换行。
    """
    parts = []
    for el in p.iter():
        if el.tag == W + "t":
            parts.append(el.text or "")
        elif el.tag == W + "tab":
            parts.append("\t")
        elif el.tag in (W + "br", W + "cr"):
            parts.append("\n")
    return "".join(parts)


def _part_paragraphs(z, name):
    """解析包内某个 XML 部件，返回按顺序的段落文字列表。"""
    try:
        root = ET.fromstring(z.read(name))
    except (KeyError, ET.ParseError):
        return []
    return [_para_text(p) for p in root.iter(W + "p")]


def read_header(path):
    """从 docx 包里取 Word 页眉的纯文本。"""
    try:
        with zipfile.ZipFile(path) as z:
            names = sorted(n for n in z.namelist() if re.match(r"word/header\d*\.xml$", n))
            texts = []
            for name in names:
                for line in _part_paragraphs(z, name):
                    line = line.strip()
                    if line:
                        texts.append(line)
            return " ｜ ".join(texts)
    except (zipfile.BadZipFile, OSError):
        return ""


def read_body(path):
    """读正文，返回非空行列表；文件不可读时返回 None。"""
    try:
        with zipfile.ZipFile(path) as z:
            paras = _part_paragraphs(z, "word/document.xml")
    except (zipfile.BadZipFile, OSError):
        return None
    lines = []
    for para in paras:
        for line in para.split("\n"):
            line = line.strip()
            if line:
                lines.append(line)
    return lines


def main():
    paths = sys.argv[1:]
    if not paths:
        print("用法：python3 demo/read.py <docx> [docx ...]", file=sys.stderr)
        return 1

    for i, path in enumerate(paths):
        if i:
            print()
        if not os.path.isfile(path):
            print(f"文件：{path}\n  ✗ 不存在")
            continue

        header = read_header(path)
        body = read_body(path)
        print(f"文件：{path}")
        print(f"页眉：{header if header else '（无）'}")
        if body is None:
            print("正文：（读取失败）")
            continue
        print(f"正文：（{len(body)} 行）")
        for n, line in enumerate(body, 1):
            print(f"{n:>4} | {line}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
