"""skcheck —— 给中文 Agent Skills 做验收的零依赖检查器。"""

__version__ = "0.1.0"

from .rules import Finding, Rule, lint_text, load_rules, render_text, score  # noqa: F401
