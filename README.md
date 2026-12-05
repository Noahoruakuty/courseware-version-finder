# 课件找对版 (Courseware Version Finder)

一个 Skill：在一堆相似的教学文件里，找出**当前正在用的那一版学案**，给出文件名和原文片段，并把旧稿、答案卷区分开。

> 绿联 AI NAS 黑客松练手作品。初赛截止：北京时间 2026-12-07。

## 它解决什么问题

老师的文件夹里常常同时躺着「学案_v2」「学案_最终」「学案_最终改」「学案答案」……
问 AI「第三章学案在哪」时，它要能分清哪份才是现在用的。

## 演示场景

- 数据：`samples/` 里 4 份自制样例（无真实学生资料，不接学校 Drive）
- 问题：「找出 AP 统计第三章的当前学案」
- 期望输出：文件名 + 原文片段 + 其余文件为什么不是（旧稿 / 答案 / 其他章节）

## 仓库结构

```
skill/        要提交的 Skill 本体（可安装部分只放这里）
  SKILL.md    Skill 说明与指令
  scripts/    辅助脚本（如有）
  references/ 判定规则等参考资料
samples/      4 份自制样例文件
tests/        测试问题与期望结果
submission/   初赛其他材料：演示视频脚本、原创声明
docs/         比赛规则笔记、开发记录
```

## 安装

（待补：按官方工具的 Skill 安装方式填写）

## 原创声明

见 [`submission/originality-statement.md`](submission/originality-statement.md)。
