# zh-agent-skills

Chinese Agent Skills toolbox — **every skill ships with a checker you can actually run**.

[中文](README.md)

## Why this exists

Most Chinese skill repositories are *collections*: hundreds of entries, and no way to tell
whether any of them works. **A list cannot be verified.** You can only say a skill looks
useful, never that it is.

This repo takes the opposite stance: every rule and every skill comes with an executable
checker and a test suite. You get red/green, and every red line tells you what to change
and how to reproduce it.

It never says "this skill will make your writing more natural." It gives you a command
and an exit code.

## Quick start

No third-party dependencies. Python 3.10+.

```bash
git clone https://github.com/AlanConstantine/zh-agent-skills.git
cd zh-agent-skills

python3 -m skcheck all          # acceptance status of every skill
python3 -m skcheck lint draft.md
python3 -m skcheck lint draft.md --strict
python3 skills/zh-acceptance-report/report_check.py report.md
python3 skills/zh-tech-doc/struct_check.py README.md docs/*.md
```

## What is inside

| Skill | Problem it solves | Checker | Tests |
|---|---|---|---|
| `zh-deai` | Find and remove the tells of machine-written Chinese: filler openers, jargon, empty adjectives, CJK/Latin spacing | `skcheck lint` (24 rules) | 14 |
| `zh-acceptance-report` | Write an acceptance report where every "done" carries reproducible evidence | `report_check.py` | 14 |
| `zh-tech-doc` | Hard rules for Chinese technical docs: skipped heading levels, unlabelled code fences, empty sections, dead links | `struct_check.py` | 12 |

40 tests in total, all runnable with `python3 -m unittest`. No pytest required.

## Real output, not a mock-up

```text
draft.md: 15 findings
  L3:1  [warn]  opener-suizhe      "随着大模型技术的快速发展" -> state who, when, what changed
  L7:44 [error] punct-dup-comma   "，，" -> drop the duplicate punctuation
  L12:10 [warn] redundant-jinxing "进行了深入的分析" -> use the verb directly
  L18:26 [warn] empty-adj         "丝滑" -> replace with a number or a reproducible behaviour
Total: 15 (error=1 warn=11 info=3)
```

A report claiming "all tests passed, development complete, ready to ship":

```text
report.md: FAIL (error=6 warn=1)
  L5  [error] claim-without-proof   "all tests passed" has no reproducible evidence
  L9  [warn]  vague-wording         "significantly improved" -> give a before/after number
  L13 [error] unresolved-placeholder "to be filled" is an unfinished placeholder
```

Add the commands, links and file references, and the same report returns
`PASS (error=0 warn=0)`.

## Boundaries, stated up front

- The rule table covers **high-frequency, decidable** patterns only. It is not "all of AI
  flavour". More findings does not mean worse writing; the score is only meaningful when
  comparing one draft against itself.
- Checkers verify **that an evidence field exists**, not that the evidence holds. A command
  that is written down but does not run is invisible to them.
- They do not judge whether an idea has value, only whether expression and structure pass.
- **Passing the checks does not mean ship-ready.** A human still decides.
- Rules target Chinese; running them on English produces meaningless results.

To add a rule, edit `data/ai_flavor_rules.json` and add a case under the skill's `proofs/`.
**A rule without a test is an unverified rule.**

## Project goal

See [docs/GOAL.md](docs/GOAL.md). In one line:

> Within 3 months: ≥50 external stars, ≥5 real issues/PRs, ≥1 external team running it in CI.
> Miss these and the direction is wrong — pivot instead of pushing on.

Stars only prove people found it worth bookmarking. Issues, PRs and CI adoption are the
harder signals, which is why all three are in the target.

## License

MIT. See [LICENSE](LICENSE).
