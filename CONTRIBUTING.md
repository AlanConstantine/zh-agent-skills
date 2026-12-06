# 贡献指南

## 最短路径

```bash
git clone https://github.com/AlanConstantine/zh-agent-skills.git
cd zh-agent-skills
python3 -m skcheck all --strict   # 必须先跑一次，确认基线是绿的
```

**基线不绿就不要提 PR。**先确认问题在你手上，不在 main 上。

## 三类贡献

### 1. 加一条检测规则

编辑 `data/ai_flavor_rules.json`：

```json
{
  "id": "my-rule",
  "category": "类别名",
  "severity": "warn",
  "pattern": "正则",
  "message": "为什么要改",
  "suggestion": "怎么改",
  "example": "可选例子"
}
```

要求：

- `id` 用 `类别-名称` 的小写连字符形式，**一旦发布不要改**（会被测试和豁免引用）
- `suggestion` 必须给出可执行的改法。只说「不好」不说「怎么改」的规则不收
- `severity` 三选一：`error`（阻断）/ `warn`（需处理）/ `info`（提示）

**然后必须补一个用例**，放进对应 skill 的 `proofs/` 下。没有用例的规则等于没验收，
CI 的测试数门限也会拦住你。

### 2. 报一个误报

误报比漏报更伤——用户遇到两次误报就会绕过整个工具。请提供：

- 触发误报的原句（可以是一行）
- 命中的规则 id
- 为什么这句不该被判

最小复现：

```bash
echo '你的原句' | python3 -m skcheck lint -
```

### 3. 加一个 skill

新 skill 目录必须长这样，缺一样 CI 会红：

```text
skills/<name>/
├── SKILL.md          # front matter 要有 name 和 description
├── references/       # 可选
├── <checker>.py      # 可运行的检查器（这个 skill 凭什么有用的证据）
└── proofs/
    ├── test_*.py
    └── fixtures/
```

`SKILL.md` 里必须写清三件事，缺一不可：

1. **什么时候用**
2. **什么时候不要用**（这条最常被省，也最有用）
3. **边界**：这个工具不能做什么

## 提交前自查

```bash
python3 -m skcheck all --strict                                   # 验收闸门
python3 skills/zh-tech-doc/struct_check.py README.md docs/*.md skills/*/SKILL.md
for d in skills/*/proofs; do python3 -m unittest discover -s "$d" -p 'test_*.py'; done
```

三条都要绿。

## 约定

- **不要为了让检查通过而给整篇加 `skcheck:ignore`**。那是拆闸门，不是解决问题。
  单行引用可以豁免，整篇不行。
- 规则的正则要有边界，不要写成会命中正常表达的样子。宁可漏报，不要误报。
- 中文文档遵守本仓库自己的规范——我们要求别人的，自己先做到。
