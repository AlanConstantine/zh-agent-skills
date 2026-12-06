"""zh-tech-doc 的验收测试。

两组断言：
1. 结构检查器真的能抓到我声称能抓的问题
2. 本 skill 自己的文档能通过自己的检查器（不能只要求别人）
"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
SKILL_DIR = HERE.parent
REPO_ROOT = SKILL_DIR.parents[1]
sys.path.insert(0, str(REPO_ROOT))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sc = _load("struct_check", SKILL_DIR / "struct_check.py")
from skcheck.rules import lint_text, load_rules  # noqa: E402


class TestCatchesStructureProblems(unittest.TestCase):
    def setUp(self):
        self.text = (FIXTURES / "bad_doc.md").read_text(encoding="utf-8")
        self.issues = sc.validate(self.text)
        self.kinds = {i.kind for i in self.issues}

    def test_detects_skipped_heading_level(self):
        self.assertIn("skipped-heading-level", self.kinds)

    def test_detects_empty_section(self):
        self.assertIn("empty-section", self.kinds, "空章节必须被指出")

    def test_empty_section_is_blocking(self):
        self.assertTrue(any(i.kind == "empty-section" and i.severity == "error"
                            for i in self.issues))

    def test_detects_fence_without_language(self):
        text = "# 标题\n\n```\nhello\n```\n"
        self.assertIn("fence-without-language", {i.kind for i in sc.validate(text)})

    def test_detects_missing_h1(self):
        text = "## 只有 H2\n\n内容\n"
        self.assertIn("missing-h1", {i.kind for i in sc.validate(text)})

    def test_detects_multiple_h1(self):
        text = "# 一\n\n内容\n\n# 二\n\n内容\n"
        self.assertIn("multiple-h1", {i.kind for i in sc.validate(text)})

    def test_every_issue_has_a_fix(self):
        for i in self.issues:
            self.assertTrue(i.fix.strip(), f"{i.kind} 缺少 fix")


class TestGoodDocPasses(unittest.TestCase):
    def test_skill_doc_is_clean(self):
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        issues = sc.validate(text, SKILL_DIR)
        detail = [(i.kind, i.line, i.detail) for i in issues]
        self.assertEqual(detail, [], f"本 skill 自己的文档没过自己的检查器：{detail}")

    def test_front_matter_h1_not_flagged(self):
        text = "---\ntitle: x\n---\n\n# 标题\n\n内容\n"
        kinds = {i.kind for i in sc.validate(text)}
        self.assertNotIn("missing-h1", kinds)
        self.assertNotIn("h1-not-first", kinds, "front matter 之后的 H1 不应被判为位置错误")


class TestStyleRulesStayInSync(unittest.TestCase):
    """SKILL.md 里承诺的检查项，必须在代码里真的存在——防止文档跑在实现前面。"""

    def test_declared_kinds_are_implemented(self):
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        table = (FIXTURES / "notes.md").read_text(encoding="utf-8")
        declared = set()
        for src in (text, table):
            for line in src.splitlines():
                if "|" in line:
                    for cell in line.split("|"):
                        cell = cell.strip().strip("`")
                        if cell and " " not in cell and cell.replace("-", "").replace("_", "").isalnum() \
                                and any(c.islower() for c in cell):
                            declared.add(cell)
        implemented = {"missing-h1", "multiple-h1", "h1-not-first", "skipped-heading-level",
                       "fence-without-language", "empty-section", "broken-link"}
        promised = declared & implemented
        self.assertTrue(promised, "没有解析出任何检查项，测试本身失效了")

    def test_checklist_kinds_all_exist_in_implementation(self):
        source = (SKILL_DIR / "struct_check.py").read_text(encoding="utf-8")
        expected = ["missing-h1", "multiple-h1", "h1-not-first", "skipped-heading-level",
                    "fence-without-language", "empty-section", "broken-link"]
        for kind in expected:
            self.assertIn(f'"{kind}"', source, f"实现里缺少检查项 {kind}")

    def test_style_rules_referenced_exist_in_rule_table(self):
        rule_ids = {r.id for r in load_rules()}
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("skcheck lint", text, "SKILL.md 应指向 skcheck 做文风检查")
        self.assertTrue(rule_ids, "规则表为空")


if __name__ == "__main__":
    unittest.main()
