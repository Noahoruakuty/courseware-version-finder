# 本地能力模拟器（演示用）

**这不是真实 NAS，也没有调用 Uliya 的任何能力。**

它只在本地复刻两个操作的语义，让 `SKILL.md` 里那条编排链路——提问 → 文件专家 → 文档专家 → 判定表——在没有 NAS 的机器上也能真跑一遍：

| 模拟的操作 | 真实归属 | 本模拟器做什么 |
|---|---|---|
| `ug-filesystem` / `find` | 文件专家 | 在 `samples/` 内按文件名检索，返回 path / name / size / mtime，按 mtime 倒序 |
| `ug-document` / `qa` | 文档专家 | 用 macOS 自带 `textutil` 抽 docx 正文，按 `references/rules.md` 判定并给出原文片段与出处 |

## 运行

```bash
python3 demo/simulator.py                # 默认：AP 统计，第 3 章
python3 demo/simulator.py "AP 统计" 3    # 指定课程名与章节号
```

启动时会先执行 `tools/make-samples.py`。原因是 **Git 不保存 mtime**，克隆下来四份样例的修改时间会全变成检出时间，「答案卷 mtime 最新」这个陷阱就失效了。这一步自动完成，不用手动跑。

## 输出分六段

0. 恢复样例 mtime，并打印四份文件的时间分布（答案卷最新）
1. 用户提问，解析出课程名、章节号 N、当前学期（按今天日期推算）
2. `delegate --target file-agent`：四种写法全部检索 → 合并去重 → 返回候选集
3. `delegate --target document-agent`：instruction 里填入第 2 步返回的真实路径
4. 判定表
5. 每份的原文片段与出处
6. 最终输出：当前学案 + 其余候选的排除理由

## 已知简化

- **只认文件名里的章节写法**。样例文件名是中文「第三章」，所以 `Ch3` / `Chapter 3` / `Unit 3` 三种写法检索结果为 0——这是真实情况（中文命名的文件本来就不会被英文写法命中），不是 bug。匹配前会把「第三章」归一成「第3章」，让阿拉伯数字写法也能命中。
- **判定规则是确定性实现**，不是模型推理。真实环境由文档专家按 `references/rules.md` 判断；这里用正则复刻同样的判据，方便复现和核对。
- **`citations` 给的是行号**，不是页码。真实 `ug-document` 返回的是页码。
- 只支持 `.docx` / `.doc` / `.pdf` 扩展名的检索；正文抽取只对 `textutil` 能读的格式有效。

## 边界

未连接 NAS、未上传 SkillHub、未验证 Uliya 真机运行。演示视频里如果要提到这一点，请按实际情况说明是本地能力模拟。
