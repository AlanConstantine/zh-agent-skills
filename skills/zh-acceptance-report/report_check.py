"""验收报告检查器：报告里的每个「已完成」都必须挂可复现证据。

用法：
    python3 report_check.py <report.md> [--strict] [--json]

退出码：0=通过，1=有 error，2=文件/参数错误。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REQUIRED_SECTIONS = ("结论", "证据", "边界")

# 正面完成主张：出现这些词的句子，必须挂证据
CLAIM_PATTERNS = [
    r"已(经)?完成", r"测试(全部|均)?通过", r"验证(全部|均)?通过", r"验收通过",
    r"已修复", r"没问题", r"符合预期", r"运行正常", r"一切正常", r"全部通过",
    r"已完成开发", r"可以上线", r"已交付",
]

# 模糊措辞：让读者自己承担判断成本
VAGUE_PATTERNS = [
    r"基本(完成|符合|正常|可用)", r"大体(上)?(完成|符合|正常)", r"差不多",
    r"应该没(有)?问题", r"稍微调优", r"总体良好", r"性能良好", r"效果良好",
    r"(大幅|显著|明显)(提升|改善|优化|降低|下降)", r"(极大|大大)(提升|改善|优化)",
]

PLACEHOLDER_PATTERNS = [r"\bTODO\b", r"\bTBD\b", r"\bFIXME\b", r"待补充", r"待完善", r"XXX"]

PROOF_RE = re.compile(
    r"(`[^`]+`"                    # 行内代码（命令）
    r"|https?://[^\s)\]]+"          # 链接
    r"|[\w./\-]+\.\w{1,6}:\d+"      # file.py:42
    r"|(?:^|\s)[\w./\-]+/[\w./\-]+)"  # path/to/thing
)

_heading_re = re.compile(r"^(#{1,6})\s+(.*)$")
_fence_re = re.compile(r"^\s*(```|~~~)")


@dataclass
class Issue:
    severity: str  # error / warn
    kind: str
    line: int
    detail: str
    fix: str

    def to_dict(self) -> dict:
        return {"severity": self.severity, "kind": self.kind,
                "line": self.line, "detail": self.detail, "fix": self.fix}


def _has_proof(line: str) -> bool:
    return bool(PROOF_RE.search(line))


def validate(text: str) -> list[Issue]:
    issues: list[Issue] = []
    lines = text.splitlines()
    found_sections: dict[str, int] = {}
    claim_re = re.compile("|".join(f"(?:{p})" for p in CLAIM_PATTERNS))
    vague_re = re.compile("|".join(f"(?:{p})" for p in VAGUE_PATTERNS))
    placeholder_re = re.compile("|".join(f"(?:{p})" for p in PLACEHOLDER_PATTERNS))

    in_fence = False
    for i, raw in enumerate(lines, start=1):
        if _fence_re.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        m = _heading_re.match(raw)
        if m:
            title = m.group(2).strip()
            for sec in REQUIRED_SECTIONS:
                if sec in title:
                    found_sections.setdefault(sec, i)
            continue

        # 未完成的占位符：出现在正文里就是红灯
        for pm in placeholder_re.finditer(raw):
            issues.append(Issue(
                "error", "unresolved-placeholder", i,
                f"「{pm.group(0)}」是未完成的占位",
                "填完再交；确实要留空则写明原因和负责人",
            ))

        # 模糊措辞
        for vm in vague_re.finditer(raw):
            issues.append(Issue(
                "warn", "vague-wording", i,
                f"「{vm.group(0)}」让读者自己承担判断成本",
                "换成带对照的数字：如「P99 从 800ms 降到 210ms」",
            ))

        # 完成主张必须挂证据
        for cm in claim_re.finditer(raw):
            window = raw + ("\n" + lines[i] if i < len(lines) else "")
            if not _has_proof(window):
                issues.append(Issue(
                    "error", "claim-without-proof", i,
                    f"「{cm.group(0)}」没有可复现证据",
                    "补一个命令、链接或 file.py:42 形式的引用",
                ))

    for sec in REQUIRED_SECTIONS:
        if sec not in found_sections:
            issues.append(Issue(
                "error", "missing-section", 0,
                f"缺少「{sec}」段",
                f"加一个包含「{sec}」的标题段落",
            ))

    order = [found_sections[s] for s in REQUIRED_SECTIONS if s in found_sections]
    if order != sorted(order):
        issues.append(Issue(
            "warn", "section-order", 0,
            "结论 / 证据 / 边界 的顺序不对",
            "按「结论 → 证据 → 边界」排，读者先要结论",
        ))

    issues.sort(key=lambda x: (x.line, x.kind))
    return issues


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="验收报告检查器")
    ap.add_argument("path")
    ap.add_argument("--strict", action="store_true", help="warn 也算不通过")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    p = Path(args.path)
    if not p.is_file():
        print(f"找不到文件：{p}", file=sys.stderr)
        return 2

    issues = validate(p.read_text(encoding="utf-8"))
    errors = [i for i in issues if i.severity == "error"]
    warns = [i for i in issues if i.severity == "warn"]
    ok = not errors and not (args.strict and warns)

    if args.json:
        print(json.dumps({"source": str(p), "ok": ok, "errors": len(errors),
                          "warnings": len(warns),
                          "issues": [i.to_dict() for i in issues]},
                         ensure_ascii=False, indent=2))
    else:
        print(f"{p}: {'PASS' if ok else 'FAIL'}"
              f"（error={len(errors)} warn={len(warns)}）")
        for i in issues:
            print(f"  L{i.line} [{i.severity}] {i.kind}  {i.detail} → {i.fix}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
