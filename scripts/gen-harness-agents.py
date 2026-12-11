#!/usr/bin/env python3
"""把 `harness_matrix.render_agent()` 的渲染结果写盘 / 校验漂移。

为什么生成而不是手写：三份定义文件（claudecode / pi / opencode）描述的是同一批角色，
手写就会各说各话 —— 那时「pi 的子代理没有 Edit」这种事实只存在于某个文件的一句话里，
改一处漏两处没人发现。渲染函数在 `harness_matrix.py`，生成脚本和机检 S22 共用它，
所以「生成物 ≠ 渲染结果」只有一种可能：有人手改了生成物。

用法：
  python3 scripts/gen-harness-agents.py --write   # 写盘
  python3 scripts/gen-harness-agents.py --check    # 只比对，漂移即 rc=1

退出码：0 一致（或写盘成功）；1 漂移 / 缺文件 / 多余文件；2 用法错误。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness_matrix as M  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def expected_files() -> dict[str, str]:
    """{相对路径: 内容}。codex 无定义目录，故不产生文件（矩阵里 kind=prompt）。"""
    out: dict[str, str] = {}
    for h in M.HARNESS_ORDER:
        if M.HARNESSES[h]["subagent"]["kind"] != "native":
            continue
        for role in M.AGENT_ROLE_ORDER:
            out[M.agent_path(h, role)] = M.render_agent(h, role)
    return out


def on_disk() -> dict[str, Path]:
    out: dict[str, Path] = {}
    for h in M.HARNESS_ORDER:
        d = ROOT / M.agent_dir(h)
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if p.is_file():
                out[str(p.relative_to(ROOT))] = p
    return out


def check() -> list[str]:
    want = expected_files()
    have = on_disk()
    problems: list[str] = []
    for rel in sorted(want):
        p = have.get(rel)
        if p is None:
            problems.append(f"缺文件 {rel}")
            continue
        got = p.read_text(encoding="utf-8")
        if got != want[rel]:
            problems.append(f"内容漂移 {rel}（与 harness_matrix.render_agent() 不一致）")
    for rel in sorted(set(have) - set(want)):
        problems.append(f"多余文件 {rel}（矩阵里没有对应角色/harness）")
    return problems


def write() -> list[str]:
    want = expected_files()
    have = on_disk()
    changed: list[str] = []
    for rel, text in sorted(want.items()):
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.is_file() and p.read_text(encoding="utf-8") == text:
            continue
        p.write_text(text, encoding="utf-8")
        changed.append(rel)
    for rel in sorted(set(have) - set(want)):
        (ROOT / rel).unlink()
        changed.append(f"-{rel}")
    return changed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true", help="写盘")
    g.add_argument("--check", action="store_true", help="只比对，漂移 rc=1")
    a = ap.parse_args()

    if a.write:
        changed = write()
        if changed:
            print(f"已更新 {len(changed)} 个文件：")
            for c in changed:
                print(f"  {c}")
        else:
            print("无变化")
        return 0

    problems = check()
    if problems:
        print(f"生成物漂移 {len(problems)} 处：", file=sys.stderr)
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        print("修法：python3 scripts/gen-harness-agents.py --write", file=sys.stderr)
        return 1
    print(f"生成物一致（{len(expected_files())} 个文件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
