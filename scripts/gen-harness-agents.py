#!/usr/bin/env python3
"""把 `harness-matrix.render_agent()` 的渲染结果写盘 / 校验漂移。

为什么生成而不是手写：四份定义文件（claudecode / codex / pi / opencode）描述的是同一批角色，
手写就会各说各话 —— 那时「pi 的子代理没有 Edit」这种事实只存在于某个文件的一句话里，
改一处漏两处没人发现。渲染函数在 `harness-matrix.py`，生成脚本和机检 S22 共用它，
所以「生成物 ≠ 渲染结果」只有一种可能：有人手改了生成物。

漂移判定同样只有一份：`harness-matrix.agent_drift()`。本脚本 `--check` 与
`check-suite.py` 的 S22 都调它，不各写一套「缺文件/漂移/多余」的比较 —— 两份判定
独立演化，正是本套件在文档层反复抓的那种漂移。

用法：
  python3 scripts/gen-harness-agents.py --write   # 写盘
  python3 scripts/gen-harness-agents.py --check    # 只比对，漂移即 rc=1

退出码：0 一致（或写盘成功）；1 漂移 / 缺文件 / 多余文件；2 用法错误。
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_MATRIX_SPEC = importlib.util.spec_from_file_location(
    "pvb_harness_matrix", Path(__file__).with_name("harness-matrix.py")
)
if _MATRIX_SPEC is None or _MATRIX_SPEC.loader is None:
    raise RuntimeError("无法加载 scripts/harness-matrix.py")
M = importlib.util.module_from_spec(_MATRIX_SPEC)
_MATRIX_SPEC.loader.exec_module(M)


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
    """漂移清单。判定在 harness-matrix.agent_drift()，与 S22 共用同一实现。"""
    return M.agent_drift()


def write() -> list[str]:
    want = M.expected_agent_files()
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
    print(f"生成物一致（{len(M.expected_agent_files())} 个文件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
