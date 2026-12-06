"""zh-deai 的验收测试。

用 unittest（stdlib），不依赖 pytest——这样任何人 clone 下来 `python3 -m unittest`
就能跑，验收不依赖环境。

这些测试断言的是「检测器真的能抓到我声称能抓的东西」，不是「代码没崩」。
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from skcheck.rules import lint_text, load_rules, score  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"


class TestRuleTable(unittest.TestCase):
    """规则表本身要先过关，否则检测器的结论没有意义。"""

    def setUp(self):
        self.rules = load_rules()
        self.raw = json.loads(
            (REPO_ROOT / "data" / "ai_flavor_rules.json").read_text(encoding="utf-8")
        )

    def test_rule_table_is_not_empty(self):
        self.assertGreaterEqual(len(self.rules), 20, "规则少于 20 条，覆盖面不足")

    def test_rule_ids_are_unique_and_stable(self):
        ids = [r.id for r in self.rules]
        self.assertEqual(len(ids), len(set(ids)), f"规则 id 重复：{ids}")
        for i in ids:
            self.assertRegex(i, r"^[a-z0-9]+(-[a-z0-9]+)*$", f"id 命名不规范：{i}")

    def test_every_rule_has_actionable_suggestion(self):
        for r in self.rules:
            self.assertTrue(r.suggestion.strip(), f"{r.id} 缺少 suggestion（只报错不给改法=没验收价值）")
            self.assertTrue(r.message.strip(), f"{r.id} 缺少 message")
            self.assertIn(r.severity, ("error", "warn", "info"), f"{r.id} severity 非法")

    def test_there_is_at_least_one_blocking_rule(self):
        self.assertTrue(any(r.severity == "error" for r in self.rules), "没有 error 级规则，闸门拦不住任何东西")


class TestDetectsAiFlavor(unittest.TestCase):
    """检测器必须真的抓到 fixtures/before.md 里的每一类问题。"""

    def setUp(self):
        self.rules = load_rules()
        self.text = (FIXTURES / "before.md").read_text(encoding="utf-8")
        self.findings = lint_text(self.text, self.rules)
        self.hit = {f.rule for f in self.findings}

    def test_hits_a_meaningful_number(self):
        self.assertGreaterEqual(len(self.findings), 8,
                                f"before.md 只命中 {len(self.findings)} 处，检测器可能失效")

    def test_detects_each_expected_rule(self):
        expected = {
            "opener-suizhe",        # 随着……的发展
            "opener-weizhide",      # 值得注意的是
            "opener-zhousuo",       # 众所周知
            "seq-first",            # 首先，
            "redundant-jinxing",    # 进行了……分析
            "redundant-tongguo",    # 通过……的方式
            "empty-adj",            # 强大/丝滑/极致
            "punct-dup-comma",      # ，，
            "struct-bujin",         # 不仅……而且
            "filler-zhizai",        # 旨在
            "opener-summary",       # 总而言之
        }
        missing = expected - self.hit
        self.assertFalse(missing, f"以下规则应在 before.md 命中却没命中：{sorted(missing)}")

    def test_double_comma_is_blocking_error(self):
        errors = [f for f in self.findings if f.severity == "error"]
        self.assertTrue(errors, "「，，」应被判定为 error（阻断级）")
        self.assertIn("punct-dup-comma", {f.rule for f in errors})

    def test_findings_carry_line_and_column(self):
        for f in self.findings:
            self.assertGreaterEqual(f.line, 1)
            self.assertGreaterEqual(f.column, 1)


class TestCleanTextPasses(unittest.TestCase):
    """改好的稿子必须能拿到干净的绿灯——否则闸门会误伤。"""

    def setUp(self):
        self.rules = load_rules()
        self.text = (FIXTURES / "after.md").read_text(encoding="utf-8")
        self.findings = lint_text(self.text, self.rules)
        self.sc = score(self.findings)

    def test_no_error_and_no_warn(self):
        detail = [(f.rule, f.line, f.matched) for f in self.findings
                  if f.severity in ("error", "warn")]
        self.assertEqual(detail, [], f"after.md 仍有阻断级命中：{detail}")

    def test_strict_mode_passes(self):
        self.assertEqual(self.sc["errors"] + self.sc["warnings"], 0,
                         "after.md 在 --strict 下应通过")


class TestFalsePositiveGuards(unittest.TestCase):
    """三条最容易误伤的情况，必须有测试兜住。"""

    def setUp(self):
        self.rules = load_rules()

    def test_code_fence_is_skipped(self):
        text = "# 标题\n\n```python\n# 值得注意的是，这里有「，，」和「丝滑」\nx = 1\n```\n"
        self.assertEqual(lint_text(text, self.rules), [], "围栏代码块内的内容不应被检测")

    def test_inline_code_is_skipped(self):
        text = "命令是 `python3 -m skcheck lint a.md，注意丝滑` 这样跑。\n"
        findings = lint_text(text, self.rules)
        self.assertEqual([f for f in findings if f.severity != "info"], [],
                         "行内代码里的内容不应被判为文风问题")

    def test_ignore_marker_works(self):
        text = "这段引用别人的原话，值得注意的是它确实这么说。 <!-- skcheck:ignore -->\n"
        findings = [f for f in lint_text(text, self.rules) if f.severity != "info"]
        self.assertEqual(findings, [], "带 skcheck:ignore 标记的行应被跳过")

    def test_column_stays_correct_with_inline_code(self):
        text = "前置 `abc` 丝滑后缀\n"
        findings = [f for f in lint_text(text, self.rules) if f.rule == "empty-adj"]
        self.assertEqual(len(findings), 1)
        line = text.splitlines()[0]
        self.assertEqual(line[findings[0].column - 1:findings[0].column + 1], "丝滑",
                         "行内代码掩码后列号必须仍然准确")


if __name__ == "__main__":
    unittest.main()
