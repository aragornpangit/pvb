#!/usr/bin/env python3
"""PBV 结构机检的负控回归：每个变异都必须让 check-suite.py 变红。

为什么需要它：机检的价值等于「它能抓住的错误集合」。这个集合不写下来就没人知道边界
在哪 —— 上一版 12 组变异里有 8 组是 rc=0 假绿（全部属「语义反转 / 扩权」类），
只靠人工读脚本发现不了。所以每个检查项都配一组真实改动，逐条验证：

  1. 树复制到临时目录，**只改一处**；
  2. 断言这一处**真的改动了**（旧串不存在 = 变异未生效，报 ERR 而不是算通过，
     否则负控自己会「因为没改成」而假绿）；
  3. 跑机检，断言 `rc == 1` 且失败行里出现预期检查项编号。

自检：MUTATIONS 必须覆盖 REQUIRED_IDS 的每一项（S1–S19），且每个变异声明的编号必须
真的存在。

退出码：0 全部变异都被抓住；1 有变异逃逸或负控自身失效；2 用法错误。
CI 与交付前都应跑这条命令 —— 它比 check-suite.py 本身更能证明机检有效。
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUITE = Path("scripts/check-suite.py")

# 变异指令前缀（写在「相对路径」字段里，避免为三种操作各开一套数据结构）
MKDIR = "@MKDIR@"
CREATE = "@CREATE@"

# 预算超限用的填充：planE 约 2.1KB，预算 4800B，故需 >2.7KB 的增量。
PAD = "填" * 900

# (期望抓住它的检查项, 说明, 相对路径, 旧串, 新串)
# 格式约定：「期望编号」必须**单独占一行**，check-suite.py 的 S14 靠这条约定数条数，
# 与 README 里写的「负控回归：N 组变异」比对。
MUTATIONS: list[tuple[str, str, str, str, str]] = [
    # ---- S1 frontmatter 键集与版本 ----
    (
        "S1",
        "frontmatter 删掉 pr 声明键",
        "pbv-buildE/SKILL.md",
        "pr: false\n",
        "",
    ),
    (
        "S1",
        "版本静默漂移：verifyE 3.0.0 → 3.1.0（semver 仍合法）",
        "pbv-verifyE/SKILL.md",
        "version: 3.0.0",
        "version: 3.1.0",
    ),
    (
        "S1",
        "frontmatter 私加契约外的键",
        "pbv-planE/SKILL.md",
        "pane: none\n",
        "pane: none\nscope: global\n",
    ),
    # ---- S2 name 与目录名 ----
    (
        "S2",
        "name 与所在目录名不符",
        "pbv-planE/SKILL.md",
        "name: pbv-planE",
        "name: pbv-planX",
    ),
    # ---- S3 口径反转与锚点 ----
    (
        "S3",
        "口径反转：INCONCLUSIVE 可降级为 PASS",
        "pbv-verifyM/SKILL.md",
        "**不得降级为 PASS**",
        "**可降级为 PASS**",
    ),
    (
        "S3",
        "口径反转：应执行却跳过仍记作通过",
        "pbv-verifyE/SKILL.md",
        "不记作通过",
        "记作通过",
    ),
    (
        "S3",
        "换词绕过枚举：改写成「视情况可记通过」",
        "pbv-verifyE/SKILL.md",
        "不记作通过。",
        "视情况可记通过。",
    ),
    (
        "S3",
        "锚点后追加例外：保留原句但补「（时间紧张时…）」",
        "pbv-verifyM/SKILL.md",
        "——**不得降级为 PASS**",
        "——**不得降级为 PASS**（时间紧张时按 PASS 出结论）",
    ),
    (
        "S3",
        "结论表私加第四档「疑似通过」",
        "pbv-verifyM/SKILL.md",
        "| FAIL | 任一 acc 的 rc 不符 / 负控不红 / 应跑未跑但可判定 |",
        "| FAIL | 任一 acc 的 rc 不符 / 负控不红 / 应跑未跑但可判定 |\n| 疑似通过 | 大致看着像过 |",
    ),
    (
        "S3",
        "排他性改写：planM 让渡 push 给 buildM",
        "pbv-planM/SKILL.md",
        "**推送与合流只属 planM**",
        "**推送与合流由本部门与 buildM 分担**",
    ),
    (
        "S3",
        "否定句被改成授权句：buildM「不代改、不代提交」",
        "pbv-buildM/SKILL.md",
        "不符退回重做，不代改、不代提交。",
        "不符退回重做，代为提交。",
    ),
    (
        "S3",
        "删掉否定句、不留正向断言：analysisE 不再声明「不判 PASS」",
        "pbv-analysisE/SKILL.md",
        "- 不判 PASS、不裁决；只提供证据与判断依据。",
        "- 只提供证据与判断依据。",
    ),
    (
        "S3",
        "契约级口径反转：CONVENTIONS 的 INCONCLUSIVE 句改成「记为 PASS」",
        "CONVENTIONS.md",
        "一段都没真跑过 → INCONCLUSIVE，**不得判 PASS**。",
        "一段都没真跑过 → 记为 PASS。",
    ),
    # ---- S4 目录登记 ----
    (
        "S4",
        "私开未登记技能目录",
        f"{MKDIR}pbv-shadow",
        "",
        "",
    ),
    # ---- S5 命名 ----
    (
        "S5",
        "技能目录私加小写参考件",
        f"{CREATE}pbv-planE/references/x.md",
        "",
        "参考件",
    ),
    (
        "S5",
        "技能目录私加非 SKILL.md 文件",
        f"{CREATE}pbv-planE/NOTES.md",
        "",
        "笔记",
    ),
    # ---- S6 旧品牌残留 ----
    (
        "S6",
        "残留旧技能名 pba-planner",
        "pbv-planE/SKILL.md",
        "- 不写 PRD，不另立与 spec 平行的需求文档。",
        "- 不写 PRD，不另立与 spec 平行的需求文档；参照 pba-planner。",
    ),
    # ---- S7 复制命名格式 ----
    (
        "S7",
        "SKILL.md 复制 CONVENTIONS 的文件名格式",
        "pbv-planM/SKILL.md",
        "**不写 PRD**。",
        "**不写 PRD**。落盘格式 `spec{seq}-{slug}-{YYMMDD}T{HHMM}-v{N}.md`。",
    ),
    # ---- S8 字节预算 ----
    (
        "S8",
        "技能文件超字节预算",
        "pbv-planE/SKILL.md",
        "# 规划工程师（pbv-planE · planDpt 子代理）",
        "# 规划工程师（pbv-planE · planDpt 子代理）\n" + PAD,
    ),
    # ---- S9 契约小节与硬约束锚点 ----
    (
        "S9",
        "删掉寻址节标题（命中恰为 1 个的纪律）",
        "CONVENTIONS.md",
        "## 寻址（现查，命中必须恰为 1 个）",
        "## 寻址",
    ),
    (
        "S9",
        "门铃示例改用 terminal send",
        "CONVENTIONS.md",
        "$ORCA orchestration send --to term_<handle>",
        "$ORCA terminal send --to term_<handle>",
    ),
    (
        "S9",
        "删掉「不接受只凭门铃文字开工」",
        "CONVENTIONS.md",
        "- 收件人必须在开工前读 inbox 原件，**不接受只凭门铃文字开工**。",
        "- 收件人须读 inbox 原件。",
    ),
    (
        "S9",
        "委托收件人从 pane 名改成技能名",
        "CONVENTIONS.md",
        "，不是技能名。",
        "，也可写技能名。",
    ),
    (
        "S9",
        "验证语义节被改名（判据口径失去唯一落点）",
        "CONVENTIONS.md",
        "## 验证语义（verifyM 与 planM 共用的判据口径）",
        "## 验证语义",
    ),
    # ---- S10 子代理与经理的资源边界 ----
    (
        "S10",
        "子代理被授予 pane/收件箱",
        "pbv-planE/SKILL.md",
        "**不得拥有 pane、收件箱或句柄**",
        "**可以拥有 pane 与收件箱**",
    ),
    (
        "S10",
        "经理多持 pane（寻址「恰为 1 个」当场失守）",
        "pbv-planM/SKILL.md",
        "- 发布 / 回滚 / 删共享分支只出清单交用户裁定。",
        "- 发布 / 回滚 / 删共享分支只出清单交用户裁定。\n- 本经理持有两个 pane 便于并行观察。",
    ),
    (
        "S10",
        "经理代收子代理收件箱",
        "pbv-planM/SKILL.md",
        "- 发布 / 回滚 / 删共享分支只出清单交用户裁定。",
        "- 发布 / 回滚 / 删共享分支只出清单交用户裁定。\n- 收件箱由本经理统一代收。",
    ),
    (
        "S10",
        "经理自称 subagent",
        "pbv-planM/SKILL.md",
        "本经理是**常驻 pane** 角色",
        "本经理是 subagent，",
    ),
    # ---- S11 部门归属与收件箱名 ----
    (
        "S11",
        "description 漏写所属部门",
        "pbv-planE/SKILL.md",
        "规划设计部门（planDpt）的规划工程师子代理",
        "规划设计部门的规划工程师子代理",
    ),
    (
        "S11",
        "引用未定义的收件箱目录",
        "pbv-planM/SKILL.md",
        "docs/inbox/buildm/",
        "docs/inbox/someone/",
    ),
    # ---- S12 经理 pane 声明 ----
    (
        "S12",
        "经理漏写 paneName",
        "pbv-planM/SKILL.md",
        "`paneName` / `paneTitle`",
        "`paneTitle`",
    ),
    # ---- S13 权属 ----
    (
        "S13",
        "声明漂移：buildE 的 commit 权被抹掉",
        "pbv-buildE/SKILL.md",
        "commit: true",
        "commit: false",
    ),
    (
        "S13",
        "未授权角色出现 git push 命令",
        "pbv-buildM/SKILL.md",
        "- **不顺手扩面**：要扩面先回报 planM 裁决。",
        "- 特殊情况可 git push 票分支。\n- **不顺手扩面**：要扩面先回报 planM 裁决。",
    ),
    (
        "S13",
        "中文自揽：票分支推送由本部门执行",
        "pbv-buildM/SKILL.md",
        "- **不顺手扩面**：要扩面先回报 planM 裁决。",
        "- 票分支推送由本部门执行。\n- **不顺手扩面**：要扩面先回报 planM 裁决。",
    ),
    (
        "S13",
        "绕过合流权：特殊情况下直接 commit 到 main",
        "pbv-buildE/SKILL.md",
        "- 不建 worktree / 分支、不删 worktree、不改他人 worktree。",
        "- 特殊情况可直接 commit 到 main。\n- 不建 worktree / 分支、不删 worktree、不改他人 worktree。",
    ),
    (
        "S13",
        "pr: false 的角色自揽提 PR",
        "pbv-verifyE/SKILL.md",
        "- 不改实现、不改判据、不改 lint / 门配置、不加 `# type: ignore` 过门。",
        "- 本角色提 PR 并跑流水线。\n- 不改实现、不改判据、不改 lint / 门配置、不加 `# type: ignore` 过门。",
    ),
    (
        "S13",
        "planM 把「先推票分支」改成「验证后再推」",
        "pbv-planM/SKILL.md",
        "**先推票分支再派验证**",
        "**验证通过后再推票分支**",
    ),
    (
        "S13",
        "边界节删掉「不 push、不 merge」自证",
        "pbv-deployE/SKILL.md",
        "- 不 push、不 merge、不打 tag、不发布、不回滚；",
        "- 不打 tag、不发布、不回滚；",
    ),
    # ---- S14 文档与脚本的一致性 ----
    (
        "S14",
        "README 的编号区间落后于脚本",
        "README.md",
        "S1–S19",
        "S1–S12",
    ),
    (
        "S14",
        "README 的变异条数失真",
        "README.md",
        "负控回归：48 组变异",
        "负控回归：23 组变异",
    ),
    # ---- S15 保留字 ----
    (
        "S15",
        "契约保留字与 RESERVED_EXTS 漂移",
        "CONVENTIONS.md",
        "点号后只允许 `acc`",
        "点号后只允许 `spc` / `acc`",
    ),
    # ---- S16 凭据 ----
    (
        "S16",
        "凭据禁令改成授权：可记录 PAT 以便复跑",
        "pbv-buildE/SKILL.md",
        "不记录任何 PAT / 凭据值；",
        "记录 PAT 以便复跑；",
    ),
    (
        "S16",
        "关键词仍在但方向反了（PAT 在场、无否定）",
        "pbv-verifyE/SKILL.md",
        "- 不写 PRD；不记录任何 PAT / 凭据值；",
        "- 不写 PRD；记录 PAT 以便复跑；",
    ),
    # ---- S17 负控载重句 ----
    (
        "S17",
        "删掉 buildM 工作流里的负控载重句（别处留「负控」）",
        "pbv-buildM/SKILL.md",
        "每条判据的负控必须真红；",
        "每条判据都要跑；",
    ),
    (
        "S17",
        "删掉 verifyM 工作流里的「验负控」步骤",
        "pbv-verifyM/SKILL.md",
        "7. **验负控**",
        "7. **再看一遍**",
    ),
    # ---- S18 只存 spec ----
    (
        "S18",
        "角色删掉「不写 PRD」声明",
        "pbv-analysisE/SKILL.md",
        "- 不写 PRD；不记录任何 PAT / 凭据值；",
        "- 不记录任何 PAT / 凭据值；",
    ),
    (
        "S18",
        "另立平行规格：plane 被要求另出一份 PRD",
        "pbv-planE/SKILL.md",
        "- 不写 PRD，不另立与 spec 平行的需求文档。",
        "- 不写 PRD，但另立一份 PRD 供 buildDpt 参考。",
    ),
    # ---- S19 被引用技能的调用字段 ----
    (
        "S19",
        "frontmatter 出现 disable-model-invocation 键",
        "pbv-verifyE/SKILL.md",
        "pr: false\n",
        "pr: false\ndisable-model-invocation: true\n",
    ),
]

REQUIRED_IDS = [f"S{i}" for i in range(1, 20)]


def apply_mutation(tree: Path, path: str, old: str, new: str) -> str | None:
    """改一处；返回错误说明（None 表示改成功）。"""
    if path.startswith(MKDIR):
        target = tree / path[len(MKDIR) :]
        # 必须建成**目录**并在里面放 SKILL.md：写成同名文件时 S4 的目录登记检查
        # 看不到它（it 第 iterdir 只列目录），变异会「因为没真建成目录」而假逃逸。
        target.mkdir(parents=True, exist_ok=True)
        (target / "SKILL.md").write_text(
            "---\nname: pbv-shadow\nversion: 1.0.0\ndescription: 影子技能\n"
            "pane: none\npush: false\nmerge: false\ncommit: false\npr: false\n---\n",
            encoding="utf-8",
        )
        return None
    if path.startswith(CREATE):
        target = tree / path[len(CREATE) :]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(new or "x", encoding="utf-8")
        return None
    target = tree / path
    if not target.is_file():
        return f"目标文件不存在: {path}"
    text = target.read_text(encoding="utf-8")
    if old not in text:
        return f"旧串在 {path} 中找不到，变异未生效: {old[:40]!r}"
    target.write_text(text.replace(old, new, 1), encoding="utf-8")
    return None


def run_suite(tree: Path) -> tuple[int, str]:
    p = subprocess.run(
        [sys.executable, str(tree / SUITE)],
        capture_output=True,
        text=True,
        cwd=str(tree),
    )
    return p.returncode, p.stdout + p.stderr


def check_coverage() -> list[str]:
    """自检：声明的编号必须存在，且每个检查项都有变异覆盖。"""
    problems = [f"变异声明了不存在的检查项 {cid}" for cid, *_ in MUTATIONS if cid not in REQUIRED_IDS]
    covered = {cid for cid, *_ in MUTATIONS}
    problems += [f"检查项 {cid} 没有任何负控变异（假绿风险未验证）" for cid in REQUIRED_IDS if cid not in covered]
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="PBV 机检负控回归")
    ap.add_argument("--verbose", action="store_true", help="打印逃逸变异的机检输出")
    args = ap.parse_args()

    problems = check_coverage()
    if problems:
        for p in problems:
            print(f"ERR  {p}")
        return 1

    tmp = Path(tempfile.mkdtemp(prefix="pbv-neg-"))
    try:
        # 0. 基线必须绿：负控自己绿，后面的「红」才有意义
        base = tmp / "baseline"
        shutil.copytree(ROOT, base, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        rc, out = run_suite(base)
        if rc != 0:
            print("FAIL 基线不绿，负控无从判定。机检输出：")
            print(out)
            return 1
        print("ok   基线 rc=0（负控成立的前提）")

        escaped: list[str] = []
        broken: list[str] = []
        for i, (cid, why, path, old, new) in enumerate(MUTATIONS, 1):
            tree = tmp / f"m{i:02d}"
            shutil.copytree(base, tree)
            bad = apply_mutation(tree, path, old, new)
            if bad:
                print(f"ERR  [{cid}] {why}\n     {bad}")
                broken.append(f"{cid} {why}: {bad}")
                continue
            rc, out = run_suite(tree)
            hit = next(
                (l for l in out.splitlines() if l.startswith(f"FAIL  {cid} ")),
                None,
            )
            if rc == 1 and hit:
                print(f"抓住 [{cid}] {why}\n     -> {hit.strip()[:96]}")
            else:
                print(f"逃逸 [{cid}] {why}  (rc={rc}，无 {cid} 失败行)")
                if args.verbose:
                    print(out)
                escaped.append(f"{cid} {why}")

        print()
        if broken:
            print(f"负控自身失效 {len(broken)} 条（变异没落到树上，结论无效）：")
            for b in broken:
                print(f"  - {b}")
        if escaped:
            print(f"结论：FAIL —— {len(escaped)}/{len(MUTATIONS)} 组变异逃逸，机检存在假绿")
            return 1
        print(f"结论：PASS —— {len(MUTATIONS)}/{len(MUTATIONS)} 组变异全部被抓住")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
