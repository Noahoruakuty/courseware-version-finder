# 测试用例

## 用例 1

- 问题：找出 AP 统计第 3 章的当前学案
- 期望：返回 `AP统计_TPS_第三章_学案.docx`，附原文片段；其余 3 份分别标为旧稿 / 答案卷 / 其他章节
- 覆盖的陷阱：文件名带「最终版」的旧稿、mtime 最新的答案卷、文件名带「第三章」的第二章干扰项

## 预期答案检查

`tests/expected_check.py` 用确定性规则算出标准答案，用来核对模型判定是否正确。
它**不参与演示**，只在事后验收时用。

```bash
# 只看标准答案
python3 tests/expected_check.py

# 核对模型输出（result.json 形如 {"文件名.docx": "当前学案", ...}）
python3 tests/expected_check.py --actual result.json
```

退出码 0 表示全部一致，1 表示有不一致项。
