#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""预期答案检查 —— 核对 AI 的判定是否符合预期。

**不出现在演示里。** demo/ 只提供数据层（find / read），判定由模型按
SKILL.md 与 references/rules.md 完成；本脚本用确定性规则算出「标准答案」，
事后用来核对模型输出对不对。

用法：
    python3 tests/expected_check.py
    python3 tests/expected_check.py --actual result.json

--actual 接受两种格式：
    {"文件名.docx": "当前学案", ...}
    [{"file": "文件名.docx", "verdict": "当前学案"}, ...]
"""

import argparse
import json
import os
import re
import subprocess
import sys
import zipfile
from datetime import date
from xml.sax.saxutils import unescape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SAMPLES = os.path.join(ROOT, "samples")

CN_DIGITS = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
             "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

VERDICTS = ("当前学案", "旧稿", "答案卷", "其他章节")


# --------------------------------------------------------------- 抽取

def read_header(path):
    try:
        with zipfile.ZipFile(path) as z:
            texts = []
            for n in sorted(x for x in z.namelist() if re.match(r"word/header\d*\.xml$", x)):
                xml = z.read(n).decode("utf-8", "ignore")
                for para in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
                    line = unescape("".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", para, re.S))).strip()
                    if line:
                        texts.append(line)
            return " ｜ ".join(texts)
    except Exception:
        return ""


def read_body(path):
    r = subprocess.run(["textutil", "-convert", "txt", "-stdout", path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return []
    return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]


def cn_to_int(s):
    if s.isdigit():
        return int(s)
    if s == "十":
        return 10
    if "十" in s:
        head, _, tail = s.partition("十")
        return CN_DIGITS.get(head, 1) * 10 + (CN_DIGITS.get(tail, 0) if tail else 0)
    return CN_DIGITS.get(s)


def current_semester(today=None):
    d = today or date.today()
    if 9 <= d.month <= 12:
        return f"{d.year} 秋季学期"
    if d.month == 1:
        return f"{d.year - 1} 秋季学期"
    if 2 <= d.month <= 6:
        return f"{d.year} 春季学期"
    return None


# ----------------------------------------------------------- 标准答案

def expected_for(path, n, semester):
    """按 references/rules.md 的顺序算出标准判定。"""
    header = read_header(path)
    body = read_body(path)
    text = "\n".join([header] + body)
    head = "\n".join([header] + body[:2])

    m = re.search(r"第([一二三四五六七八九十]+|\d+)章",
                  re.sub(r"第([一二三四五六七八九十]+)章",
                         lambda x: f"第{cn_to_int(x.group(1))}章", head))
    doc_ch = cn_to_int(m.group(1)) if m else None

    sm = re.search(r"(\d{4})\s*(秋季|春季)学期", head)
    doc_sem = f"{sm.group(1)} {sm.group(2)}学期" if sm else None

    is_answer = ("教师用" in text) or ("含答案" in text) or (text.count("解答") >= 2)
    is_draft = any(k in text for k in ("第一稿", "未修订", "待办", "待核", "草稿"))

    if doc_ch is not None and doc_ch != n:
        return "其他章节"
    if is_answer:
        return "答案卷"
    if (doc_sem is not None and doc_sem != semester) or is_draft:
        return "旧稿"
    return "当前学案"


def main():
    ap = argparse.ArgumentParser(description="预期答案检查")
    ap.add_argument("--chapter", type=int, default=3)
    ap.add_argument("--actual", help="模型判定结果 JSON，用来核对")
    args = ap.parse_args()

    semester = current_semester()
    if semester is None:
        print("7/8 月无法推算当前学期，按规则应向用户确认。")
        return 1

    files = sorted(f for f in os.listdir(SAMPLES) if f.lower().endswith(".docx"))
    expected = {f: expected_for(os.path.join(SAMPLES, f), args.chapter, semester) for f in files}

    print(f"目标：第 {args.chapter} 章    当前学期：{semester}")
    print("-" * 56)
    for f, v in expected.items():
        print(f"  {f:<44} {v}")

    if not args.actual:
        return 0

    with open(args.actual, encoding="utf-8") as fh:
        raw = json.load(fh)
    if isinstance(raw, list):
        actual = {r["file"]: r["verdict"] for r in raw}
    else:
        actual = raw
    actual = {os.path.basename(k): v for k, v in actual.items()}

    print("\n核对结果：")
    bad = 0
    for f, v in expected.items():
        got = actual.get(f, "（缺失）")
        ok = got == v
        bad += 0 if ok else 1
        print(f"  {'✓' if ok else '✗'} {f:<44} 预期 {v} / 实际 {got}")
    print(f"\n{'全部正确' if bad == 0 else f'{bad} 项不一致'}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
