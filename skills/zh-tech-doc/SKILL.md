---
title: 中文技术文档怎么写
date: 2026-12-06
---

# 中文技术文档规范（zh-tech-doc）

写给人看、也能被机器检查的中文技术文档。

## 这个 skill 解决什么

中文技术文档的质量问题分两类：

- **表达问题**：套话、黑话、空洞形容 —— 由 `skcheck lint` 负责
- **结构问题**：标题跳级、代码块没标语言、空章节、链接指向不存在的文件 —— 由本 skill 的 `struct_check.py` 负责

两类问题都能被机器判定，所以都能被验收。这篇规范不靠「建议大家注意」，
它给一条命令，跑完就知道合不合格。

## 什么时候用

- 写 README、设计文档、变更记录、API 文档、复盘
- 提交文档类 PR 前自检
- Code review 时快速判断一份文档能不能合

## 五条硬规则

| # | 规则 | 为什么 | 谁检查 |
|---|---|---|---|
| 1 | 一个文档只有一个 H1，且在开头 | 多个 H1 会让目录和锚点乱掉 | `struct_check.py` |
| 2 | 标题不跳级（H2 → H3，不能 H2 → H4） | 跳级说明结构上缺一层 | `struct_check.py` |
| 3 | 代码块必须标语言 | 不标就没高亮，读者也猜不出这是什么 | `struct_check.py` |
| 4 | 不留空章节 | 空标题会让读者以为内容丢了 | `struct_check.py` |
| 5 | 中文与英文、数字之间加空格 | `使用 MCP`、`下降 40%` | `skcheck lint` |

规则 1–4 由 `struct_check.py` 判定，错误级会阻断；规则 5 是提示级，
因为各团队规范不一致，可自行提级。

## 怎么用

### 检查文档结构

```bash
python3 skills/zh-tech-doc/struct_check.py README.md docs/*.md
```

输出形如：

```text
docs/design.md: 2 个问题
  L12 [warn] skipped-heading-level  「实现细节」从 H2 跳到 H4 → 改成 H3，或补上中间层级
  L40 [error] empty-section  章节「风险」是空的 → 补内容，或删掉这个标题
```

退出码 0 = 通过，1 = 有问题，2 = 文件错误。接进 CI 即可当闸门。

### 检查文档文风

```bash
python3 -m skcheck lint docs/design.md --strict
```

见 `zh-deai` skill 的说明。

### 两个一起跑

```bash
python3 skills/zh-tech-doc/struct_check.py README.md && python3 -m skcheck lint README.md --strict
```

## 写作约定

- **先写结论再写过程**。读者第一段就要知道这份文档是关于什么的、结论是什么。
- **数字带对照**。「P99 从 800ms 降到 210ms」优于「性能大幅提升」。
- **写清不做什么**。设计文档里「本次不覆盖 X」比「本次覆盖了很多」有用得多。
- **术语第一次出现给英文原词**。例如「模型上下文协议（Model Context Protocol，MCP）」，
  之后再用缩写。

## 边界（不夸大）

- `struct_check.py` 只查**结构**，不判断内容是否正确、是否有价值。
- 它不校验外链是否可达（只查本地相对路径），也不查图片资源。
- 五条规则是**最低要求**，不是好文档的充分条件。
