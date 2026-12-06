"""zh-acceptance-report 的验收测试。

断言的是「检查器真的能拦住没有证据的通过」——这正是本仓库的立身之本：
只给建议不给证据的工具，和没有工具一样。
"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
CHECKER = HERE.parent / "report_check.py"


def _load_checker():
    spec = importlib.util.spec_from_file_location("report_check", CHECKER)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["report_check"] = mod
    spec.loader.exec_module(mod)
    return mod


rc = _load_checker()


class TestCatchesEvidenceFreeReports(unittest.TestCase):
    """坏报告必须被判红灯，而且要点名是哪一行、缺什么。"""

    def setUp(self):
        self.text = (FIXTURES / "bad_report.md").read_text(encoding="utf-8")
        self.issues = rc.validate(self.text)
        self.kinds = {i.kind for i in self.issues}

    def test_flags_claim_without_proof(self):
        self.assertIn("claim-without-proof", self.kinds,
                      "「测试全部通过」「已完成开发」这类主张没有证据，必须报错")

    def test_flags_placeholder(self):
        self.assertIn("unresolved-placeholder", self.kinds,
                      "「待补充」是未完成占位，必须报错")

    def test_flags_vague_wording(self):
        self.assertIn("vague-wording", self.kinds,
                      "「大幅提升」这类措辞应被提示")

    def test_errors_exist_so_ci_can_block(self):
        errors = [i for i in self.issues if i.severity == "error"]
        self.assertTrue(errors, "坏报告至少要有 error，否则 CI 拦不住")

    def test_every_issue_has_a_fix(self):
        for i in self.issues:
            self.assertTrue(i.fix.strip(), f"{i.kind} 缺少 fix —— 只报错不给改法等于没验收价值")


class TestAcceptsGoodReport(unittest.TestCase):
    """好报告必须拿到干净的绿灯——否则闸门会误伤真正干完活的人。"""

    def setUp(self):
        self.text = (FIXTURES / "good_report.md").read_text(encoding="utf-8")
        self.issues = rc.validate(self.text)
        self.errors = [i for i in self.issues if i.severity == "error"]

    def test_no_errors(self):
        detail = [(i.kind, i.line, i.detail) for i in self.errors]
        self.assertEqual(detail, [], f"好报告仍被判 error：{detail}")

    def test_section_order_is_enforced(self):
        self.assertNotIn("section-order", {i.kind for i in self.issues},
                         "结论 → 证据 → 边界 的顺序应被接受")


class TestProofRecognition(unittest.TestCase):
    """证据识别的三种形式都要认，且不能把形容词当证据。"""

    def test_command_counts_as_proof(self):
        self.assertTrue(rc._has_proof("已完成后端改造：`pytest -q tests/`"))

    def test_url_counts_as_proof(self):
        self.assertTrue(rc._has_proof("已通过，见 https://ci.example.com/run/123"))

    def test_file_line_counts_as_proof(self):
        self.assertTrue(rc._has_proof("见 app/service.py:88"))

    def test_adjectives_are_not_proof(self):
        for phrase in ["经过充分测试", "多次测试均正常", "性能良好", "已充分验证"]:
            self.assertFalse(rc._has_proof(phrase), f"「{phrase}」不应被当作证据")

    def test_code_fence_is_skipped(self):
        text = "## 结论\n\n通过。\n\n## 证据\n\n```bash\n# 已完成，测试全部通过\n```\n\n## 边界\n\n无。\n"
        kinds = {i.kind for i in rc.validate(text)}
        self.assertNotIn("claim-without-proof", kinds,
                         "代码块里的注释不应被当成报告主张")


class TestTemplateIntegrity(unittest.TestCase):
    """模板必须自带三段结构，否则用户照着写也会被判红灯。"""

    def test_template_has_all_required_sections(self):
        tpl = (HERE.parent / "references" / "report-template.md").read_text(encoding="utf-8")
        for sec in rc.REQUIRED_SECTIONS:
            self.assertIn(sec, tpl, f"模板缺少「{sec}」段")

    def test_template_passes_its_own_checker(self):
        tpl = (HERE.parent / "references" / "report-template.md").read_text(encoding="utf-8")
        errors = [i for i in rc.validate(tpl) if i.severity == "error"]
        # 模板里的尖括号占位是给用户填的，允许存在；但三段结构必须齐
        structural = [e for e in errors if e.kind in ("missing-section", "section-order")]
        self.assertEqual(structural, [], f"模板结构不合格：{structural}")


if __name__ == "__main__":
    unittest.main()
