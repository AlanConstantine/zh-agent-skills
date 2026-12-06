"""skcheck —— 中文 Agent Skills 的验收检查器（零第三方依赖）。

用法：
    python3 -m skcheck list                     列出所有 skill 及其验收状态
    python3 -m skcheck lint <file|->            对文本跑 AI 味检测
    python3 -m skcheck check <skill-dir>        跑单个 skill 的验收（proof tests + SKILL.md lint）
    python3 -m skcheck all [--strict]           跑全部，任一红灯则退出码 1（CI 硬闸门）

每条红灯都带 proof command，用户可自己复现——这就是「给证据，不只给建议」。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"

sys.path.insert(0, str(REPO_ROOT))

from skcheck.rules import lint_text, load_rules, render_text, score  # noqa: E402

PROOF_COMMAND = "python3 -m skcheck check {skill} --json"


def _discover_skills() -> list[Path]:
    if not SKILLS_DIR.is_dir():
        return []
    return sorted(p for p in SKILLS_DIR.iterdir() if (p / "SKILL.md").is_file())


def _run_proof_tests(skill_dir: Path) -> tuple[bool, str]:
    """跑 skill 目录下的 proofs/test_*.py（stdlib unittest，无第三方依赖）。"""
    proofs = skill_dir / "proofs"
    if not proofs.is_dir():
        return False, "缺少 proofs/ 目录：该 skill 没有验收证据"
    tests = sorted(proofs.glob("test_*.py"))
    if not tests:
        return False, "proofs/ 下没有 test_*.py"
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(proofs), "-p", "test_*.py", "-v"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    ok = proc.returncode == 0
    output = (proc.stdout + proc.stderr).strip()
    return ok, output


def check_skill(skill_dir: Path, strict: bool = False) -> dict:
    name = skill_dir.name
    result: dict = {
        "skill": name,
        "proof_ok": False,
        "proof_output": "",
        "lint": None,
        "gate": "red",
        "proof_command": PROOF_COMMAND.format(skill=name),
    }

    proof_ok, proof_out = _run_proof_tests(skill_dir)
    result["proof_ok"] = proof_ok
    result["proof_output"] = proof_out

    skill_md = skill_dir / "SKILL.md"
    findings = lint_text(skill_md.read_text(encoding="utf-8")) if skill_md.is_file() else []
    sc = score(findings)
    result["lint"] = {"score": sc, "findings": [f.to_dict() for f in findings]}

    lint_block = strict and sc["errors"] + sc["warnings"] > 0
    result["gate"] = "green" if (proof_ok and not lint_block) else "red"
    return result


def _print_result(r: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return
    mark = "PASS" if r["gate"] == "green" else "FAIL"
    sc = (r.get("lint") or {}).get("score", {})
    print(f"[{mark}] {r['skill']}  proof={'ok' if r['proof_ok'] else 'missing/failed'}  "
          f"lint: error={sc.get('errors', 0)} warn={sc.get('warnings', 0)} info={sc.get('total', 0) - sc.get('errors', 0) - sc.get('warnings', 0)}")
    if r["gate"] == "red":
        if not r["proof_ok"]:
            print("  proof 未通过：\n" + "\n".join("    " + l for l in r["proof_output"].splitlines()[-15:]))
        for f in (r.get("lint") or {}).get("findings", []):
            if f["severity"] in ("error", "warn"):
                print(f"  L{f['line']}:{f['column']} [{f['severity']}] {f['rule']} 命中「{f['matched']}」→ {f['suggestion']}")
        print(f"  复现命令：{r['proof_command']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="skcheck", description="中文 Agent Skills 验收检查器")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="列出所有 skill 及验收状态")

    p_lint = sub.add_parser("lint", help="对文本跑 AI 味检测")
    p_lint.add_argument("path", help="文件路径，或 - 表示 stdin")
    p_lint.add_argument("--json", action="store_true")
    p_lint.add_argument("--strict", action="store_true", help="warn 也算不通过")

    p_check = sub.add_parser("check", help="跑单个 skill 的验收")
    p_check.add_argument("skill", help="skill 名称（skills/ 下的目录名）")
    p_check.add_argument("--json", action="store_true")
    p_check.add_argument("--strict", action="store_true")

    p_all = sub.add_parser("all", help="跑全部 skill（CI 硬闸门）")
    p_all.add_argument("--json", action="store_true")
    p_all.add_argument("--strict", action="store_true")

    args = ap.parse_args(argv)

    if args.cmd == "list":
        skills = _discover_skills()
        if not skills:
            print("skills/ 下没有找到任何 SKILL.md")
            return 1
        for s in skills:
            r = check_skill(s)
            _print_result(r, as_json=False)
        return 0 if all(check_skill(s)["gate"] == "green" for s in skills) else 1

    if args.cmd == "lint":
        if args.path == "-":
            text = sys.stdin.read()
            name = "<stdin>"
        else:
            p = Path(args.path)
            text = p.read_text(encoding="utf-8")
            name = str(p)
        findings = lint_text(text)
        sc = score(findings)
        if args.json:
            print(json.dumps({"source": name, "score": sc,
                              "findings": [f.to_dict() for f in findings]},
                             ensure_ascii=False, indent=2))
        else:
            print(render_text(findings, name))
            print(f"汇总：{sc['total']} 处（error={sc['errors']} warn={sc['warnings']} "
                  f"info={sc['total'] - sc['errors'] - sc['warnings']}）")
        blocked = sc["errors"] + (sc["warnings"] if args.strict else 0)
        return 1 if blocked else 0

    if args.cmd == "check":
        skill_dir = SKILLS_DIR / args.skill
        if not skill_dir.is_dir():
            print(f"找不到 skill：{skill_dir}", file=sys.stderr)
            return 2
        r = check_skill(skill_dir, strict=args.strict)
        _print_result(r, as_json=args.json)
        return 0 if r["gate"] == "green" else 1

    if args.cmd == "all":
        skills = _discover_skills()
        if not skills:
            print("skills/ 下没有找到任何 SKILL.md", file=sys.stderr)
            return 2
        results = [check_skill(s, strict=args.strict) for s in skills]
        for r in results:
            _print_result(r, as_json=args.json)
        failed = [r["skill"] for r in results if r["gate"] == "red"]
        if not args.json:
            print(f"\n闸门：{len(results) - len(failed)}/{len(results)} 通过"
                  + (f"；红灯：{', '.join(failed)}" if failed else ""))
        return 1 if failed else 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
