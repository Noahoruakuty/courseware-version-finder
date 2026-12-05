#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模拟 ug-document / qa 的正文供给部分 —— 只给文本，不做任何判定。

真实能力归属：文档专家。本工具用 macOS 自带 textutil 抽 docx 正文，
并额外读出 Word 页眉，把结果按行号打印，供上层按规则自行判断。

它不判断哪份是当前学案、不判断新旧、不排除答案卷——这些由调用方完成。

用法：
    python3 demo/read.py samples/A.docx
    python3 demo/read.py samples/A.docx samples/B.docx
"""

import os
import re
import subprocess
import sys
import zipfile
from xml.sax.saxutils import unescape


def read_header(path):
    """从 docx 包里取 Word 页眉的纯文本。"""
    try:
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if re.match(r"word/header\d*\.xml$", n)]
            texts = []
            for n in sorted(names):
                xml = z.read(n).decode("utf-8", "ignore")
                for para in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
                    runs = re.findall(r"<w:t[^>]*>(.*?)</w:t>", para, re.S)
                    line = unescape("".join(runs)).strip()
                    if line:
                        texts.append(line)
            return " ｜ ".join(texts)
    except Exception:
        return ""


def read_body(path):
    """textutil 抽正文；返回非空行列表。"""
    r = subprocess.run(["textutil", "-convert", "txt", "-stdout", path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]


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
