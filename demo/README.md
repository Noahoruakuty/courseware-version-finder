# demo —— 只模拟 NAS 数据层

**这不是真实 NAS，也没有调用 Uliya 的任何能力。**

`demo/` 里只有两个命令行工具，负责把数据取出来：`find` 检索文件、`read` 读出正文。
**这里没有任何判定逻辑** —— 哪份是当前学案、哪份是旧稿、哪份是答案卷，全部由
WorkBuddy 按 `SKILL.md` 与 `references/rules.md` 读正文后自己判断。

判定脚本放在 `tests/expected_check.py`，只用来事后核对模型输出对不对，**不出现在演示里**。

## 两个工具

### `demo/find.py` —— 模拟 `ug-filesystem` / `find`（文件专家）

参数与真实能力对齐：`--path`、`--pattern`、`--type`、`--max-depth`、`--limit`、`--sort-by`、`--sort`。

```bash
python3 demo/find.py --path samples --pattern "*第三章*" --type documents
python3 demo/find.py --path samples --pattern "*第3章*" --type documents
python3 demo/find.py --path samples --pattern "*Ch3*" --type documents
```

匹配是**字面 glob**，不做任何归一。中文数字「第三章」和阿拉伯数字「第3章」是两个不同的词，
glob 不会把它们视为同一个，所以 SKILL.md 要求五种写法分别检索。

返回与 `ug-filesystem find` 同结构的 JSON：

```json
{"items": [{"path": "...", "name": "...", "type": "file", "size": 3538,
            "btime": 1762900500000, "ctime": 1762900500000, "mtime": 1762900500000}],
 "total": 1, "truncated": false}
```

### `demo/read.py` —— 模拟 `ug-document` 的正文供给（文档专家）

```bash
python3 demo/read.py samples/AP统计_TPS_第三章_学案.docx
```

输出 Word 页眉 + 带行号的正文：

```
文件：samples/AP统计_TPS_第三章_学案.docx
页眉：2026 秋季学期 ｜ AP 统计（TPS）｜ 第三章 描述关系
正文：（26 行）
   1 | 2026 秋季学期　｜　AP 统计（TPS）｜　第三章 描述关系
   2 | AP 统计（TPS）第三章　描述关系　学案
   ...
```

只给文本，不给结论。行号用于引用原文片段时的出处。

解析用 Python 标准库直接读 docx 包（`zipfile` + `xml.etree.ElementTree`），不依赖任何系统命令或第三方库，macOS / Windows / Linux 行为一致。

## 演示流程

```
① 用户提问
      「找出 AP 统计第 3 章的当前学案」
      ↓
② WorkBuddy 按 SKILL.md 第 1 步，用 find 依次跑五种写法
      第三章 / 第3章 / Ch3 / Chapter 3 / Unit 3，五次调用，全部跑完不提前停
      ↓
③ WorkBuddy 把五次结果按真实路径合并去重，得到完整候选集
      ↓
④ WorkBuddy 按 SKILL.md 第 2 步，用 read 逐份读正文（含页眉）
      ↓
⑤ WorkBuddy 按 references/rules.md 判定：
      先定当前学期（按今天日期推算），再看页眉的学期与章节，
      再看正文是否有完整解答、是否修订版，最后才参考文件名和 mtime
      ↓
⑥ WorkBuddy 输出判定表 + 每份的原文片段与出处 + 最终结论
```

关键点：第 ② 到 ⑥ 步的**判断全部由模型完成**，`demo/` 只提供第 ② 和 ④ 步的数据。
这样演示出来的不是「脚本按关键词分类」，而是「模型读了正文之后做的判断」。

## 运行前：恢复 mtime

Git 不保存 mtime，克隆下来四份样例的修改时间会全变成检出时间，「答案卷 mtime 最新」
这个陷阱就失效了。演示前先跑一次：

```bash
python3 tools/make-samples.py
```

## 已知简化

- **`citations` 用行号**，不是页码。真实 `ug-document` 返回页码。
- **`--type` 只覆盖常见扩展名**，真实能力由服务端判定文件类型。
- **检索范围小**。样例只有 4 份；真实环境的候选量由 `--limit` 控制。

## 边界

未连接 NAS、未上传 SkillHub、未验证 Uliya 真机运行。演示视频里如提到运行环境，
请说明这是本地数据层模拟。
