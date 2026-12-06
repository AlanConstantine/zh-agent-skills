"""中文技术文档结构检查器：查那些机器一眼能看出、人却懒得看的问题。

用法：
    python3 struct_check.py <doc.md> [...] [--json]

退出码：0=通过，1=有问题，2=文件错误。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)")
_FENCE = re.compile(r"^\s*(```+|~~~+)\s*(\S*)")
_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


@dataclass
class Issue:
    severity: str
    kind: str
    line: int
    detail: str
    fix: str

    def to_dict(self) -> dict:
        return {"severity": self.severity, "kind": self.kind,
                "line": self.line, "detail": self.detail, "fix": self.fix}


def _skip_front_matter(lines: list[str]) -> int:
    """返回正文起始的行下标（0-based），跳过 YAML front matter。"""
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                return i + 1
    return 0


def validate(text: str, base_dir: Path | None = None) -> list[Issue]:
    issues: list[Issue] = []
    lines = text.splitlines()
    headings: list[tuple[int, int, str]] = []  # (line_no, level, title)
    in_fence = False

    for i, raw in enumerate(lines, start=1):
        fm = _FENCE.match(raw)
        if fm:
            if not in_fence:
                in_fence = True
                if not fm.group(2):
                    issues.append(Issue(
                        "warn", "fence-without-language", i,
                        "代码块没有标注语言",
                        "在 ``` 后写语言名（bash / python / json / text），否则不会高亮，读者也猜不出这是什么",
                    ))
            else:
                in_fence = False
            continue
        if in_fence:
            continue

        hm = _HEADING.match(raw)
        if hm:
            headings.append((i, len(hm.group(1)), hm.group(2).strip()))

    # 1. 有且仅有一个 H1，且在正文开头（front matter / 空行 / 注释之后）
    body_start = _skip_front_matter(lines)
    first_content = None
    for idx in range(body_start, len(lines)):
        s = lines[idx].strip()
        if not s or s.startswith(("<!--", "-->", "!", ">")):
            continue
        first_content = idx + 1
        break

    h1s = [h for h in headings if h[1] == 1]
    if not h1s:
        issues.append(Issue("error", "missing-h1", 0, "文档没有 H1 标题",
                            "在文件第一行加一个 `# 标题`"))
    elif len(h1s) > 1:
        issues.append(Issue("error", "multiple-h1", h1s[1][0],
                            f"文档有 {len(h1s)} 个 H1 标题",
                            "只保留一个 H1，其余降为 H2"))
    elif first_content is not None and h1s[0][0] != first_content:
        issues.append(Issue("warn", "h1-not-first", h1s[0][0],
                            f"H1 在第 {h1s[0][0]} 行，但正文第一个内容在第 {first_content} 行",
                            "把 H1 移到正文最前面（front matter 之后）"))

    # 2. 标题层级不跳级
    for idx in range(1, len(headings)):
        prev_level = headings[idx - 1][1]
        line, level, title = headings[idx]
        if level > prev_level + 1:
            issues.append(Issue("warn", "skipped-heading-level", line,
                                f"「{title}」从 H{prev_level} 跳到 H{level}",
                                f"改成 H{prev_level + 1}，或补上中间层级"))

    # 3. 没有空章节
    for idx, (line, level, title) in enumerate(headings):
        end = len(lines)
        for j in range(idx + 1, len(headings)):
            if headings[j][1] <= level:
                end = headings[j][0] - 1
                break
        body = [l for l in lines[line:end] if l.strip()]
        if not body:
            issues.append(Issue("error", "empty-section", line,
                                f"章节「{title}」是空的",
                                "补内容，或删掉这个标题——空标题会让读者以为内容丢了"))

    # 4. 相对链接指向的文件必须存在
    if base_dir is not None:
        for i, raw in enumerate(lines, start=1):
            if _FENCE.match(raw):
                continue
            for lm in _LINK.finditer(raw):
                target = lm.group(1).split("#")[0].strip()
                if not target or target.startswith(("http://", "https://", "mailto:")):
                    continue
                if not (base_dir / target).exists():
                    issues.append(Issue("error", "broken-link", i,
                                        f"链接目标不存在：{target}",
                                        "修正路径，或删掉这个链接"))

    issues.sort(key=lambda x: (x.line, x.kind))
    return issues


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="中文技术文档结构检查器")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    all_issues: dict[str, list[Issue]] = {}
    bad_file = False
    for p in args.paths:
        path = Path(p)
        if not path.is_file():
            print(f"找不到文件：{path}", file=sys.stderr)
            bad_file = True
            continue
        all_issues[str(path)] = validate(path.read_text(encoding="utf-8"), path.parent)

    if bad_file:
        return 2

    total = sum(len(v) for v in all_issues.values())
    errors = sum(1 for v in all_issues.values() for i in v if i.severity == "error")

    if args.json:
        print(json.dumps({f: {"issues": [i.to_dict() for i in v]}
                          for f, v in all_issues.items()}, ensure_ascii=False, indent=2))
    else:
        for f, issues in all_issues.items():
            print(f"{f}: {'PASS' if not issues else str(len(issues)) + ' 个问题'}")
            for i in issues:
                print(f"  L{i.line} [{i.severity}] {i.kind}  {i.detail} → {i.fix}")
    return 1 if (total or errors) else 0


if __name__ == "__main__":
    raise SystemExit(main())
