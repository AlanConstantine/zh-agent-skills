# zh-agent-skills

中文 Agent Skills 工具箱 —— **每个 skill 都带一个能真跑的验收脚本**。

[![CI](https://github.com/AlanConstantine/zh-agent-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/AlanConstantine/zh-agent-skills/actions)
[![proofgate](https://github.com/AlanConstantine/zh-agent-skills/actions/workflows/proofgate.yml/badge.svg)](https://github.com/AlanConstantine/zh-agent-skills/actions)

这个仓库的 PR 也过 [proofgate](https://github.com/AlanConstantine/proofgate) 的闸门（查 AI 改动有没有证据），判决书在 Actions 里。

[English](README.en.md)

## 为什么做这个

市面上的中文 skill 仓库多数是「合集」：几百条清单，装完也不知道好不好用。
**清单不能验收**——你没法证明一个 skill 真的有用，只能说它看起来有用。

所以这里每条规则、每个 skill 都配一个可执行的检查器和一组测试。
跑完给红/绿，每条红灯都带「怎么改」和「怎么复现」。

> 判断一份稿子好不好，看的是能不能复跑，不是读起来顺不顺。

## 快速开始

零第三方依赖，Python 3.10+ 即可。

```bash
git clone https://github.com/AlanConstantine/zh-agent-skills.git
cd zh-agent-skills

# 看看验收状态
python3 -m skcheck all

# 检测一段中文的「AI 味」
python3 -m skcheck lint your-draft.md
python3 -m skcheck lint your-draft.md --strict   # warn 也算不通过

# 检查一份验收报告有没有证据
python3 skills/zh-acceptance-report/report_check.py report.md

# 检查文档结构
python3 skills/zh-tech-doc/struct_check.py README.md docs/*.md
```

## 里面有什么

| Skill | 解决什么 | 验收脚本 | 测试 |
|---|---|---|---|
| `zh-deai` | 找出并改掉中文里「一眼看出是 AI 写的」部分：套话开场、黑话、空洞形容、**结构癖**、中英排版 | `skcheck lint`（31 条规则） | 19 |
| `zh-acceptance-report` | 写中文验收报告，保证每个「已完成」都挂着可复现证据 | `report_check.py` | 14 |
| `zh-tech-doc` | 中文技术文档的硬规则：标题跳级、代码块没标语言、空章节、死链 | `struct_check.py` | 12 |

合计 45 项测试，全部 `python3 -m unittest` 可跑，不需要 pytest。

规则分两类。一类查**用词**（套话、黑话、空洞形容）；另一类查**写法**：
使命式宣言、给「我很客观」单独开一节、「不是 A 是 B」的对仗、
口号式短行、表格里拿 emoji 当状态标签。后一类是补上的：早期版本只查用词，
结果把自己的 README 评为 0 命中，而人一眼能看出问题。

## 一条命令看全部

```bash
python3 -m skcheck all
```

```text
[PASS] zh-acceptance-report  proof=ok  lint: error=0 warn=0 info=0
[PASS] zh-deai  proof=ok  lint: error=0 warn=0 info=0
[PASS] zh-tech-doc  proof=ok  lint: error=0 warn=0 info=0

闸门：3/3 通过
```

任一红灯退出码为 1，可直接接进 CI 当硬闸门。

## 实际效果（真跑出来的，不是示意）

`skcheck lint` 对一个故意写差的稿子：

```text
draft.md: 15 处命中
  L3:1  [warn]  opener-suizhe      命中「随着大模型技术的快速发展」→ 写具体变化：谁、什么时候、变成什么样
  L7:44 [error] punct-dup-comma   命中「，，」→ 删掉多余标点
  L12:10 [warn] redundant-jinxing 命中「进行了深入的分析」→ 直接用动词：检查、优化、评估
  L18:26 [warn] empty-adj         命中「丝滑」→ 换成数字或可复现的行为描述
汇总：15 处（error=1 warn=11 info=3）
```

`report_check.py` 对一份「测试全部通过，已完成开发，可以上线」的报告：

```text
report.md: FAIL（error=6 warn=1）
  L5  [error] claim-without-proof  「测试全部通过」没有可复现证据 → 补一个命令、链接或 file.py:42 形式的引用
  L9  [warn]  vague-wording        「大幅提升」→ 换成带对照的数字：如「P99 从 800ms 降到 210ms」
  L13 [error] unresolved-placeholder 「待补充」是未完成的占位 → 填完再交
```

同样的报告补上命令、链接和文件位置后：`PASS（error=0 warn=0）`。

## 目录结构

```text
zh-agent-skills/
├── skcheck/                    # 验收检查器 + CLI（零依赖）
├── data/ai_flavor_rules.json   # 31 条中文 AI 味规则（机器可读）
├── skills/
│   ├── zh-deai/                # SKILL.md + references/ + proofs/
│   ├── zh-acceptance-report/
│   └── zh-tech-doc/
├── docs/GOAL.md                # 项目目标与验收口径
└── .github/workflows/ci.yml    # 每次 push 跑全部测试与闸门
```

每个 skill 目录结构一致，可以整个拷进你自己的 `.claude/skills/` 或 `.agents/skills/`：

```text
skills/<name>/
├── SKILL.md          # 给 agent 读的说明（含何时用、何时不用、边界）
├── references/       # 细则、模板
├── <checker>.py      # 可运行的检查器
└── proofs/           # 验收测试 + fixtures
    ├── test_*.py
    └── fixtures/
```

## 限制

- **规则表只覆盖高频、可判定的特征**，不是「AI 味」的全部。命中多 ≠ 差，命中少 ≠ 好；
  分数只用于同一篇稿子的前后对比。
- **检查器只判断「有没有证据字段」，不判断证据本身是否成立**。一条写了但跑不通的假命令，它看不出来。
- **它不判断观点是否有价值**，只判断表达和结构是否合格。
- **通过检查 ≠ 可以上线**。上线判断仍然需要人。
- 规则表面向中文；英文文本跑了会得到无意义的结果。

加自己的规则：编辑 `data/ai_flavor_rules.json`，然后在对应 skill 的 `proofs/` 下补一个用例。
**没有用例的规则等于没验收。**

## 项目目标（挂在真实反馈上）

见 [docs/GOAL.md](docs/GOAL.md)。一句话：

> 3 个月内拿到 ≥50 个外部 star、≥5 个真实 issue/PR、≥1 个外部团队把它接进 CI。
> 拿不到就说明方向错了，转向，不硬撑。

star 只证明「有人觉得有用想收藏」，不证明有人愿意付费——所以目标里同时挂了
issue/PR 和「接进 CI」这两个更硬的信号。

## 贡献

欢迎 issue 和 PR。开始前请读 [CONTRIBUTING.md](CONTRIBUTING.md)。
提规则请先跑 `python3 -m skcheck all`，绿的才收。

## 许可

MIT，见 [LICENSE](LICENSE)。
