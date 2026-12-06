#!/usr/bin/env bash
# 一键发布：建仓 + 推送。
#
# 为什么需要这个脚本：OpenBot 当前存的 GitHub 凭证可以 push 到已有仓库，
# 但没有「创建仓库」权限（POST /user/repos 返回 403 Resource not accessible
# by integration）。所以要么用户先手建空仓库，要么换一个有 repo 权限的 token。
#
# 用法：
#   GITHUB_TOKEN=*** ./tools/publish.sh            # 自动建仓 + 推送
#   ./tools/publish.sh --no-create                # 仓库已手动建好，只推送
#
# token 从环境变量读，不写进文件、不打印。

set -euo pipefail

REPO_NAME="${REPO_NAME:-zh-agent-skills}"
OWNER="${OWNER:-AlanConstantine}"
DESC="${DESC:-中文 Agent Skills 工具箱 —— 每个 skill 都带一个能真跑的验收脚本}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CREATE=1
[[ "${1:-}" == "--no-create" ]] && CREATE=0

cd "$ROOT"

if [[ "$CREATE" == "1" && -z "${GITHUB_TOKEN:-}" ]]; then
  echo "✗ 需要 GITHUB_TOKEN 环境变量才能自动建仓。" >&2
  echo "  或者仓库已手建好，跑：$0 --no-create" >&2
  exit 1
fi

# 发布前必须全绿
echo "▶ 验收闸门"
python3 -m skcheck all --strict
echo "▶ 文档结构"
python3 skills/zh-tech-doc/struct_check.py README.md README.en.md CONTRIBUTING.md docs/*.md skills/*/SKILL.md
echo "▶ 全部测试"
for d in skills/*/proofs; do
  python3 -m unittest discover -s "$d" -p 'test_*.py' | tail -1
done

if [[ "$CREATE" == "1" ]]; then
  echo "▶ 创建仓库 $OWNER/$REPO_NAME"
  code=$(curl -s -o /tmp/publish.json -w '%{http_code}' -X POST \
    -H "Authorization: Bearer ${GITHUB_TOKEN:?需要 GITHUB_TOKEN 环境变量}" \
    -H 'Accept: application/vnd.github+json' \
    https://api.github.com/user/repos \
    -d "{\"name\":\"$REPO_NAME\",\"description\":\"$DESC\",\"private\":false,\"has_issues\":true,\"has_wiki\":false}")
  if [[ "$code" == "403" ]]; then
    echo "✗ 建仓被拒（403）。当前凭证能 push 但不能建仓。" >&2
    echo "  两条路：" >&2
    echo "    1) 在 github.com/new 手建空仓库 $REPO_NAME（不要勾选任何初始化文件），然后跑：$0 --no-create" >&2
    echo "    2) 换一个有 repo 权限的 fine-grained token，再跑一次本脚本" >&2
    exit 1
  elif [[ "$code" != "201" && "$code" != "422" ]]; then
    echo "✗ 建仓失败（HTTP $code）：$(cat /tmp/publish.json)" >&2
    exit 1
  fi
fi

echo "▶ 推送"
git remote remove origin 2>/dev/null || true
git remote add origin "https://x-access-token:***}@github.com/$OWNER/$REPO_NAME.git"
git push -u origin main
git remote set-url origin "https://github.com/$OWNER/$REPO_NAME.git"

echo "✓ 已发布：https://github.com/$OWNER/$REPO_NAME"
