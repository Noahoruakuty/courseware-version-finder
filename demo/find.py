#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模拟 ug-filesystem / find —— 只做数据层检索，不做任何判定。

真实能力归属：文件专家。本工具只在本地复刻它的检索语义与返回结构，
不连接 NAS，不代表真机行为。

用法：
    python3 demo/find.py --path samples --pattern "*第3章*" --type documents
    python3 demo/find.py --path samples --pattern "*Ch3*" --limit 10

参数与 ug-filesystem find 对齐：
    --path        搜索根目录（默认 samples）
    --pattern     glob 匹配模式（默认 *）
    --type        all / dir / file / documents / image / video / audio / archive
    --max-depth   最大查找深度，0 表示不限
    --limit       返回条数上限，0 表示不限
    --sort-by     mtime / btime / ctime / size
    --sort        asc / dsc（提供 --sort-by 时必填）

输出：与 ug-filesystem find 同结构的 JSON
    {"items": [{path,name,type,size,btime,ctime,mtime}], "total": N, "truncated": bool}
"""

import argparse
import fnmatch
import json
import os
import re
import sys

CN_DIGITS = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
             "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

DOC_EXT = (".docx", ".doc", ".pdf", ".rtf", ".txt", ".md", ".odt")

TYPE_EXT = {
    "documents": DOC_EXT,
    "image": (".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".bmp"),
    "video": (".mp4", ".mov", ".mkv", ".avi", ".webm"),
    "audio": (".mp3", ".wav", ".flac", ".aac", ".m4a"),
    "archive": (".zip", ".rar", ".7z", ".tar", ".gz"),
}


def cn_to_int(s):
    if s.isdigit():
        return int(s)
    if s == "十":
        return 10
    if "十" in s:
        head, _, tail = s.partition("十")
        return CN_DIGITS.get(head, 1) * 10 + (CN_DIGITS.get(tail, 0) if tail else 0)
    return CN_DIGITS.get(s)


def normalize(text):
    """把「第三章」归一成「第3章」。

    模拟层的简化：样例文件名用的是中文数字，而 SKILL.md 由章节号 N 生成的是
    阿拉伯数字写法，真实 glob 不会把两者视为同一个词。这里在匹配前统一归一，
    属于数据层的适配，不涉及任何判定。
    """
    return re.sub(r"第([一二三四五六七八九十]+)章",
                  lambda m: f"第{cn_to_int(m.group(1))}章", text)


def walk(root, max_depth):
    """按深度产出 (path, depth)。depth 从 1 开始，0 表示不限。"""
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        depth = 1 if rel == "." else rel.count(os.sep) + 2
        if max_depth and depth > max_depth:
            dirnames[:] = []
            continue
        for name in dirnames:
            yield os.path.join(dirpath, name), depth
        for name in filenames:
            yield os.path.join(dirpath, name), depth


def main():
    ap = argparse.ArgumentParser(description="模拟 ug-filesystem find")
    ap.add_argument("--path", default="samples")
    ap.add_argument("--pattern", default="*")
    ap.add_argument("--type", default="all")
    ap.add_argument("--max-depth", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sort-by", default="mtime", choices=["mtime", "btime", "ctime", "size"])
    ap.add_argument("--sort", default="dsc", choices=["asc", "dsc"])
    args = ap.parse_args()

    if not os.path.isdir(args.path):
        print(json.dumps({"error": f"路径不存在或不是目录：{args.path}"}, ensure_ascii=False))
        return 1

    want = normalize(args.pattern).lower()
    ext_filter = TYPE_EXT.get(args.type)

    items = []
    for full, _depth in walk(args.path, args.max_depth):
        is_dir = os.path.isdir(full)
        name = os.path.basename(full)

        if args.type == "dir" and not is_dir:
            continue
        if args.type == "file" and is_dir:
            continue
        if ext_filter is not None:
            if is_dir or not name.lower().endswith(ext_filter):
                continue

        if not fnmatch.fnmatch(normalize(name).lower(), want):
            continue

        st = os.stat(full)
        items.append({
            "path": full if os.path.isabs(args.path) else os.path.join(args.path, os.path.relpath(full, os.path.abspath(args.path))),
            "name": name,
            "type": "directory" if is_dir else "file",
            "size": 0 if is_dir else st.st_size,
            "btime": int(st.st_mtime * 1000),
            "ctime": int(st.st_mtime * 1000),
            "mtime": int(st.st_mtime * 1000),
        })

    items.sort(key=lambda x: x[args.sort_by], reverse=(args.sort == "dsc"))
    total = len(items)
    truncated = bool(args.limit) and total > args.limit
    if args.limit:
        items = items[:args.limit]

    print(json.dumps({"items": items, "total": total, "truncated": truncated},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
