"""中文「AI 味」检测规则引擎（零第三方依赖）。

设计原则：
1. 只做**确定性可判定**的检查——正则、词表、格式。不做主观打分。
2. 每条规则有稳定 id，可被测试、可被豁免（行内 `<!-- skcheck:ignore -->`）。
3. 输出带 proof command，用户能自己复现每一条红灯。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

SEVERITY_ORDER = {"error": 2, "warn": 1, "info": 0}

IGNORE_MARK = "skcheck:ignore"


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    severity: str
    pattern: str
    message: str
    suggestion: str
    example: str = ""
    _re: re.Pattern = field(default_factory=lambda: re.compile(""), init=False)

    def __post_init__(self):
        object.__setattr__(self, "_re", re.compile(self.pattern))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "category": self.category,
            "severity": self.severity,
            "pattern": self.pattern,
            "message": self.message,
            "suggestion": self.suggestion,
            "example": self.example,
        }


@dataclass
class Finding:
    rule: str
    category: str
    severity: str
    line: int
    column: int
    matched: str
    message: str
    suggestion: str

    def to_dict(self) -> dict:
        return {
            "rule": self.rule,
            "category": self.category,
            "severity": self.severity,
            "line": self.line,
            "column": self.column,
            "matched": self.matched,
            "message": self.message,
            "suggestion": self.suggestion,
        }


def load_rules(path: Path | None = None) -> list[Rule]:
    p = path or (DATA_DIR / "ai_flavor_rules.json")
    raw = json.loads(Path(p).read_text(encoding="utf-8"))
    rules = []
    for item in raw["rules"]:
        rules.append(
            Rule(
                id=item["id"],
                category=item["category"],
                severity=item["severity"],
                pattern=item["pattern"],
                message=item["message"],
                suggestion=item["suggestion"],
                example=item.get("example", ""),
            )
        )
    return rules


def _is_ignored(line: str) -> bool:
    return IGNORE_MARK in line


def _mask_inline_code(line: str) -> str:
    """把行内代码内容替换成等长空格，保持列号不变。"""
    out = []
    in_code = False
    for ch in line:
        if ch == "`":
            in_code = not in_code
            out.append(ch)
        else:
            out.append(" " if in_code else ch)
    return "".join(out)


def lint_text(text: str, rules: list[Rule] | None = None) -> list[Finding]:
    """对一段中文文本跑规则，返回按出现位置排序的 findings。

    围栏代码块（``` … ```）内的内容会被跳过——代码里的中英文标点不是文风问题。
    """
    rules = rules if rules is not None else load_rules()
    findings: list[Finding] = []
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or _is_ignored(line):
            continue
        line = _mask_inline_code(line)
        for rule in rules:
            for m in rule._re.finditer(line):
                matched = m.group(0)
                if not matched.strip():
                    continue
                findings.append(
                    Finding(
                        rule=rule.id,
                        category=rule.category,
                        severity=rule.severity,
                        line=lineno,
                        column=m.start() + 1,
                        matched=matched.strip(),
                        message=rule.message,
                        suggestion=rule.suggestion,
                    )
                )
    findings.sort(key=lambda f: (f.line, f.column, f.rule))
    return findings


def score(findings: list[Finding]) -> dict:
    """把 findings 收成一个可比较的分数。分数只用于趋势对比，不做绝对评判。"""
    by_sev = {"error": 0, "warn": 0, "info": 0}
    by_cat: dict[str, int] = {}
    for f in findings:
        by_sev[f.severity] = by_sev.get(f.severity, 0) + 1
        by_cat[f.category] = by_cat.get(f.category, 0) + 1
    total = len(findings)
    # 每千字命中数：让长短文本可比
    return {
        "total": total,
        "by_severity": by_sev,
        "by_category": by_cat,
        "errors": by_sev["error"],
        "warnings": by_sev["warn"],
    }


def render_text(findings: list[Finding], source_name: str = "<text>") -> str:
    if not findings:
        return f"{source_name}: PASS（0 处命中）"
    lines = [f"{source_name}: {len(findings)} 处命中"]
    for f in findings:
        lines.append(
            f"  L{f.line}:{f.column} [{f.severity}] {f.rule} ({f.category}) "
            f"命中「{f.matched}」→ {f.suggestion}"
        )
    return "\n".join(lines)
