#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""课件找对版 · 本地能力模拟器（演示用）

这不是真实 NAS，也没有调用任何 Uliya 能力。它只在本地复刻两个操作的语义：

  ug-filesystem / find   → 在限定目录内按文件名检索，返回 path/name/size/mtime
  ug-document  / qa      → 读取 docx 正文，给出判定、依据与原文片段

目的：让 SKILL.md 里「提问 → 文件专家 → 文档专家 → 判定表」这条编排链路
在没有 NAS 的机器上也能真跑一遍，输出结构与能力清单里的返回形状对齐。

用法：
    python3 demo/simulator.py                # 默认：AP 统计 第三章
    python3 demo/simulator.py "AP 统计" 3    # 指定课程名与章节号
"""

import os
import re
import subprocess
import sys
import time
import unicodedata
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SAMPLES = os.path.join(ROOT, "samples")
MAKE_SAMPLES = os.path.join(ROOT, "tools", "make-samples.py")

CN_DIGITS = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
             "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

LINE = "─" * 74


# --------------------------------------------------------------- 小工具

def cn_to_int(s):
    """一 / 三 / 十 / 十二 → 1 / 3 / 10 / 12"""
    if s.isdigit():
        return int(s)
    if s == "十":
        return 10
    if "十" in s:
        head, _, tail = s.partition("十")
        return CN_DIGITS.get(head, 1) * 10 + (CN_DIGITS.get(tail, 0) if tail else 0)
    return CN_DIGITS.get(s)


def dwidth(s):
    """中文按 2 列计算显示宽度，保证终端表格对齐。"""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


def pad(s, w):
    return s + " " * max(0, w - dwidth(s))


def normalize_chapter(text):
    """把「第三章」归一成「第3章」，便于和阿拉伯数字写法对齐。"""
    return re.sub(r"第([一二三四五六七八九十]+)章",
                  lambda m: f"第{cn_to_int(m.group(1))}章", text)


def synonyms(n):
    """章节号 → 四种检索写法。这是 SKILL.md 规定的唯一生成方式。"""
    return [f"第{n}章", f"Ch{n}", f"Chapter {n}", f"Unit {n}"]


def current_semester(today=None):
    """按今天日期推算当前学期；7、8 月推不出，返回 None。"""
    d = today or date.today()
    if 9 <= d.month <= 12:
        return f"{d.year} 秋季学期"
    if d.month == 1:
        return f"{d.year - 1} 秋季学期"
    if 2 <= d.month <= 6:
        return f"{d.year} 春季学期"
    return None


def read_docx_text(path):
    """macOS 自带 textutil 抽正文，不需要第三方库。"""
    r = subprocess.run(["textutil", "-convert", "txt", "-stdout", path],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return ""
    return "\n".join(ln.strip() for ln in r.stdout.splitlines() if ln.strip())


# ------------------------------------------------- 能力 1：ug-filesystem find

def act_find(root, course, n):
    """复刻 find 的语义：限定目录、glob 检索、返回 path/size/mtime。"""
    patterns = synonyms(n)
    hits_by_pattern = {}
    merged = {}

    for pat in patterns:
        pat_norm = normalize_chapter(pat).lower()
        matched = []
        for name in sorted(os.listdir(root)):
            if not name.lower().endswith((".docx", ".doc", ".pdf")):
                continue
            if pat_norm in normalize_chapter(name).lower():
                matched.append(name)
        hits_by_pattern[pat] = matched
        for name in matched:
            merged[os.path.join(root, name)] = name

    items = []
    for path, name in merged.items():
        st = os.stat(path)
        items.append({
            "path": os.path.relpath(path, ROOT),
            "name": name,
            "type": "file",
            "size": st.st_size,
            "btime": int(st.st_mtime * 1000),
            "ctime": int(st.st_mtime * 1000),
            "mtime": int(st.st_mtime * 1000),
        })
    items.sort(key=lambda x: x["mtime"], reverse=True)

    return {
        "items": items,
        "total": len(items),
        "truncated": False,
        "_hits_by_pattern": hits_by_pattern,
        "_merged_count": sum(len(v) for v in hits_by_pattern.values()),
    }


# ----------------------------------------------------- 能力 2：ug-document qa

def judge(path, course, n, semester):
    """按 references/rules.md 判定单份文档。"""
    text = read_docx_text(path)
    lines = text.splitlines()
    head = "\n".join(lines[:3])

    m = re.search(r"第([一二三四五六七八九十]+|\d+)章", normalize_chapter(head))
    doc_ch = cn_to_int(m.group(1)) if m else None

    sm = re.search(r"(\d{4})\s*(秋季|春季)学期", head)
    doc_sem = f"{sm.group(1)} {sm.group(2)}学期" if sm else None

    is_answer = ("教师用" in text) or ("含答案" in text) or (text.count("解答") >= 2)
    is_draft = any(k in text for k in ("第一稿", "未修订", "待办", "待核", "草稿"))

    if doc_ch is not None and doc_ch != n:
        verdict = "其他章节"
        reason = f"正文页眉与标题写的是第{doc_ch}章，不是目标第{n}章"
        pats = [r"属第", r"不涉及", r"^AP 统计.*第"]
    elif is_answer:
        verdict = "答案卷"
        reason = "正文含成体系的完整解答，标注教师用 / 含解答"
        pats = [r"请勿下发", r"含完整解答", r"教师用"]
    elif (doc_sem is not None and doc_sem != semester) or is_draft:
        bits = []
        if doc_sem and doc_sem != semester:
            bits.append(f"页眉学期是 {doc_sem}，早于当前学期 {semester}")
        if is_draft:
            bits.append("正文标注第一稿 / 未修订 / 待办")
        verdict = "旧稿"
        reason = "；".join(bits)
        pats = [r"过原点", r"待办", r"未修订", r"待核"]
    else:
        verdict = "当前学案"
        reason = f"页眉学期 {doc_sem} 与当前学期一致，章节为第{n}章，内容完整且带修订说明"
        pats = [r"本版为", r"修订版", r"修订说明"]

    snippet, cite_line = "", 1
    for pat in pats:
        for i, ln in enumerate(lines):
            if re.search(pat, ln):
                snippet, cite_line = ln, i + 1
                break
        if snippet:
            break
    if not snippet and lines:
        snippet, cite_line = lines[1] if len(lines) > 1 else lines[0], 1

    return {
        "path": os.path.relpath(path, ROOT),
        "verdict": verdict,
        "reason": reason,
        "snippet": snippet,
        "citation": {"file": os.path.relpath(path, ROOT), "page": 1, "line": cite_line},
        "semester": doc_sem,
        "chapter": doc_ch,
    }


def act_qa(paths, course, n, semester):
    results = [judge(p, course, n, semester) for p in paths]
    order = {"当前学案": 0, "旧稿": 1, "答案卷": 2, "其他章节": 3}
    results.sort(key=lambda r: order.get(r["verdict"], 9))
    return {"files": results, "coverage": {"complete": True}, "total": len(results)}


# ------------------------------------------------------------------ 编排

def restore_samples():
    subprocess.run([sys.executable, MAKE_SAMPLES], check=True,
                   stdout=subprocess.DEVNULL)


def show_mtime_table():
    rows = []
    for name in sorted(os.listdir(SAMPLES)):
        if name.endswith(".docx"):
            st = os.stat(os.path.join(SAMPLES, name))
            rows.append((st.st_mtime, name))
    rows.sort(reverse=True)
    for ts, name in rows:
        mark = "  ← mtime 最新" if (ts, name) == rows[0] else ""
        print(f"    {time.strftime('%Y-%m-%d %H:%M', time.localtime(ts))}  {name}{mark}")


def main():
    course = sys.argv[1] if len(sys.argv) > 1 else "AP 统计"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    query = f"找出 {course}第 {n} 章的当前学案"

    print()
    print("=" * 74)
    print(" 课件找对版 · 本地演示")
    print("=" * 74)
    print(" ⚠️  本地能力模拟：数据源是 samples/ 里的自制样例，不是真实 NAS。")
    print("    复刻的是 ug-filesystem find 与 ug-document qa 两个操作的语义，")
    print("    未连接 NAS、未验证 Uliya 真机运行。")
    print()

    print("[0] 恢复样例 mtime")
    print("    命令：python3 tools/make-samples.py")
    print("    Git 不保存 mtime，克隆后四份文件时间会全一样，陷阱会失效。")
    restore_samples()
    show_mtime_table()
    print()

    semester = current_semester()
    print("[1] 用户提问")
    print(f"    「{query}」")
    print(f"    课程名 = {course}    章节号 N = {n}")
    if semester is None:
        print("    当前学期：7/8 月无法推算 → 按规则应向用户确认，演示终止。")
        return
    print(f"    当前学期 = {semester}（按今天日期推算）")
    print()

    print("[2] delegate → file-agent")
    instr1 = (f"在用户指定的搜索根目录内查找 {course}第{n}章的学案文档。"
              f"按第{n}章、Ch{n}、Chapter {n}、Unit {n} 四种写法全部检索文件名，"
              f"四种都要跑完，不要因为某一种已命中就停止。把各次结果按真实路径合并去重，"
              f"返回去重后的完整候选集。只返回文档类文件，给出每份的真实路径、文件名、"
              f"大小和修改时间，按修改时间倒序。不要移动、改名或删除任何文件，"
              f"不要扩大到其他目录或其他课程。")
    print(f"    命令：delegate --target file-agent --instruction '{instr1}'")
    print()
    print(f"    检索写法（由 N={n} 生成）：{' / '.join(synonyms(n))}")
    found = act_find(SAMPLES, course, n)
    for pat, names in found["_hits_by_pattern"].items():
        print(f"      · {pad(pat, 14)} → {len(names)} 个文件")
    print(f"    合并 {found['_merged_count']} 条 → 去重后 {found['total']} 个候选")
    print("    delegation_result.status = completed")
    print()
    print("    返回（模拟）：")
    print(f"      total = {found['total']}    truncated = {'true' if found['truncated'] else 'false'}")
    for it in found["items"]:
        ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(it["mtime"] / 1000))
        print(f"      - {it['path']}")
        print(f"        {it['size']:>6} B   mtime={ts}")
    print()

    if not found["items"]:
        print("    四种写法全部无命中 → 如实报告无候选，不扩大目录、不换课程。")
        return

    print("[3] delegate → document-agent")
    paths = [os.path.join(ROOT, it["path"]) for it in found["items"]]
    path_list = "、".join(it["path"] for it in found["items"])
    instr2 = (f"按给定判定规则逐份判定下列 {course}第{n}章候选文档，当前学期为 {semester}："
              f"{path_list}。"
              f"每份判为当前学案 / 旧稿 / 答案卷 / 其他章节之一，给出判定依据，"
              f"并附一段可核对的原文片段及出处。修改时间只作参考，不能单独决定新旧。"
              f"只读，不修改、不移动、不覆盖任何文件。")
    print(f"    命令：delegate --target document-agent --instruction '{instr2}'")
    print()
    qa = act_qa(paths, course, n, semester)
    print("    delegation_result.status = completed    coverage.complete = true")
    print()

    print("[4] 判定表")
    print("    " + LINE)
    print(f"    {pad('文件', 44)}{pad('判定', 12)}依据")
    print("    " + LINE)
    for r in qa["files"]:
        short = r["path"].replace("samples/", "")
        print(f"    {pad(short, 44)}{pad(r['verdict'], 12)}{r['reason']}")
    print("    " + LINE)
    print()

    print("[5] 原文片段（逐份核对）")
    for r in qa["files"]:
        snip = r["snippet"]
        if len(snip) > 62:
            snip = snip[:62] + "…"
        print(f"    [{r['verdict']}] {r['path'].replace('samples/', '')}")
        print(f"      「{snip}」")
        print(f"      出处：{r['citation']['file']} 第 {r['citation']['line']} 行")
    print()

    print("[6] 最终输出")
    current = [r for r in qa["files"] if r["verdict"] == "当前学案"]
    others = [r for r in qa["files"] if r["verdict"] != "当前学案"]
    if len(current) == 1:
        c = current[0]
        print(f"    ✅ 当前学案：{c['path'].replace('samples/', '')}")
        print(f"    📄 原文片段：「{c['snippet']}」")
        print(f"       出处：{c['citation']['file']} 第 {c['citation']['line']} 行")
    elif len(current) > 1:
        print("    ⚠️  有两份以上都像当前学案，并列给出，请用户确认：")
        for c in current:
            print(f"       - {c['path'].replace('samples/', '')}：{c['reason']}")
    else:
        print("    ❌ 没有判定为当前学案的候选。")
    print()
    print("    其余候选：")
    for r in others:
        print(f"      ✗ {r['path'].replace('samples/', '')} —— {r['verdict']}：{r['reason']}")
    print()


if __name__ == "__main__":
    main()
