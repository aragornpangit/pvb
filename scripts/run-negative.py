#!/usr/bin/env python3
"""PVB 结构机检的负控回归：每个变异都必须让 check-suite.py 变红。

为什么需要它：机检的价值等于「它能抓住的错误集合」。这个集合不写下来就没人知道边界
在哪 —— 上一版 12 组变异里有 8 组是 rc=0 假绿（全部属「语义反转 / 扩权」类），
只靠人工读脚本发现不了。所以每个检查项都配一组真实改动，逐条验证：

  1. 树复制到临时目录，**只改一处**；
  2. 断言这一处**真的改动了**（旧串不存在 = 变异未生效，报 ERR 而不是算通过，
     否则负控自己会「因为没改成」而假绿）；
  3. 跑机检，断言 `rc == 1` 且失败行里出现预期检查项编号。

自检：MUTATIONS 必须覆盖 REQUIRED_IDS 的每一项（S1–S23），且每个变异声明的编号必须
真的存在。

退出码：0 全部变异都被抓住；1 有变异逃逸或负控自身失效；2 用法错误。
CI 与交付前都应跑这条命令 —— 它比 check-suite.py 本身更能证明机检有效。
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUITE = Path("scripts/check-suite.py")

# 变异指令前缀（写在「相对路径」字段里，避免为三种操作各开一套数据结构）
MKDIR = "@MKDIR@"
CREATE = "@CREATE@"

# 预算超限用的填充：analysism 约 4KB，预算 5200B，故需 >1.2KB 的增量。
PAD = "填" * 1100

# (期望抓住它的检查项, 说明, 相对路径, 旧串, 新串)
# 格式约定：「期望编号」必须**单独占一行**，check-suite.py 的 S14 靠这条约定数条数，
# 与 README 里写的「负控回归：N 组变异」比对。
MUTATIONS: list[tuple[str, str, str, str, str]] = [
    (
        "S1",
        'frontmatter 删掉 pr 声明键',
        'pvb-builde/SKILL.md',
        'pr: false\n',
        '',
    ),
    (
        "S1",
        '版本静默漂移：deploye 8.1.0 → 8.1.1（semver 仍合法）',
        'pvb-deploye/SKILL.md',
        'version: 8.1.0',
        'version: 8.1.1',
    ),
    (
        "S1",
        'frontmatter 私加契约外的键',
        'pvb-deploye/SKILL.md',
        'pane: none\n',
        'pane: none\nscope: global\n',
    ),
    (
        "S2",
        'name 与所在目录名不符',
        'pvb-deploye/SKILL.md',
        'name: pvb-deploye',
        'name: pvb-deployX',
    ),
    (
        "S3",
        '口径反转：INCONCLUSIVE 可降级为 PASS',
        'pvb-verifym/SKILL.md',
        '**不得降级为 PASS**',
        '**可降级为 PASS**',
    ),
    (
        "S3",
        '口径反转：应执行却跳过仍记作通过',
        'pvb-verifym/SKILL.md',
        '不记 PASS。',
        '记作通过。',
    ),
    (
        "S3",
        '换词绕过枚举：改写成「视情况可记通过」',
        'pvb-verifym/SKILL.md',
        '不记 PASS。',
        '视情况可记通过。',
    ),
    (
        "S3",
        '锚点后追加例外：保留原句但补「（时间紧张时…）」',
        'pvb-verifym/SKILL.md',
        '——**不得降级为 PASS**',
        '——**不得降级为 PASS**（时间紧张时按 PASS 出结论）',
    ),
    (
        "S3",
        '结论表私加第四档「疑似通过」',
        'pvb-verifym/SKILL.md',
        '| FAIL | 任一机检 acc 的 rc 不符 / MANUAL-NEG 反向观察失败 / 负控不红 / 应跑未跑但可判定 |',
        '| FAIL | 任一机检 acc 的 rc 不符 / MANUAL-NEG 反向观察失败 / 负控不红 / 应跑未跑但可判定 |\n| 疑似通过 | 大致看着像过 |',
    ),
    (
        "S13",
        '排他性改写：planm 把 main 合流与主线推送给 verifydpt',
        'pvb-planm/SKILL.md',
        '**合流与主线推送只属 planm**',
        '**合流与主线推送由 planm 与 verifydpt 共同执行**',
    ),
    (
        "S3",
        '锚点后续写让权句：不判 PASS 后接「此时可以让本部门代为裁决」',
        'pvb-buildm/SKILL.md',
        '**不判 PASS**：自己的读数是口供，PASS 由 verifym 判。',
        '**不判 PASS**：自己的读数是口供，PASS 由 verifym 判。 此时可以让本部门代为裁决',
    ),
    (
        "S3",
        '否定句被改成授权句：buildm「不代改、不代提交」',
        'pvb-buildm/SKILL.md',
        '不符退回重做，不代改、不代提交。',
        '不符退回重做，代为提交。',
    ),
    (
        "S3",
        '删掉否定句、不留正向断言：analysise 不再声明「不判 PASS」',
        'pvb-analysise/SKILL.md',
        '- 不判 PASS、不裁决；只提供证据与判断依据。',
        '- 只提供证据与判断依据。',
    ),
    (
        "S3",
        '契约级口径反转：CONVENTIONS 的 INCONCLUSIVE 句改成「记为 PASS」',
        'CONVENTIONS.md',
        '一段都没真跑过 → INCONCLUSIVE，**不得判 PASS**。',
        '一段都没真跑过 → 记为 PASS。',
    ),
    (
        "S3",
        '问题直通被改回 planm 转述',
        'pvb-verifym/SKILL.md',
        '实现/门/测试缺陷在 full 模式直接写 `docs/inbox/buildm/`；lean 模式只向 planm 写 `dispatch-builde` 请求并异步唤醒，planm 不得重新解释或等待审批。',
        '实现/门/测试缺陷先写 `docs/inbox/planm/`，等待 planm 转述 buildm 后才能返工。',
    ),
    (
        "S3",
        'planm 重新固定派生起草子代理',
        'pvb-planm/SKILL.md',
        '**直接起草 spec**',
        '**派生起草子代理**',
    ),
    (
        "S3",
        '本地验收与 deploye 流水线重新串行等待',
        'pvb-verifym/SKILL.md',
        '**并行取证**：锁定 HEAD 后按独立 acc 域并行执行本地 Standards / Spec、acc 与负控（独立域 ≥2 时并行分批），同时按需派生 `pvb-deploye` 跑 PR、CI 与 staging/preprod CD；本地检查不等待流水线，禁止先等一边再派另一边。lean 模式需要流水线时才派生 deploye。',
        '**串行取证**：先等本地检查完成，再派生 `pvb-deploye`。',
    ),
    (
        "S3",
        'deploye 被重新授予生产发布权',
        'pvb-deploye/SKILL.md',
        '**不得拥有 pane、收件箱或句柄**；生产发布与回滚不在授权范围，只出清单。',
        '**不得拥有 pane、收件箱或句柄**；生产发布与回滚也由本角色执行。',
    ),
    (
        "S3",
        'docs/verify 唯一写者被改成子代理共享写',
        'pvb-verifym/SKILL.md',
        '**唯一落盘**：本部门证据统一由 verifym 写入 `docs/verify/` 原件；deploye 只回报原始读数，不写仓内证据文件；inbox 只引用原件路径。',
        '**共享落盘**：本部门证据由 verifym 与 deploye 共同写入 `docs/verify/`。',
    ),
    (
        "S3",
        'analysis 重新固定铺满九渠道',
        'pvb-analysism/SKILL.md',
        '**最小充分证据集**：先选能回答问题的最少来源，官方文档优先；默认 1–2 个独立来源，结论有争议或涉及用户经验时才扩到 3 个以上。',
        '**固定九渠道**：每次调研都必须分别检索 github、reddit、stackoverflow、stackexchange、quora、hacker news、csdn、google、微信公众号。',
    ),
    (
        "S13",
        'planm 的票分支推送从 lean 兜底扩成常态',
        'pvb-planm/SKILL.md',
        'push_ticket: lean_fallback',
        'push_ticket: current',
    ),
    (
        "S6",
        '旧品牌 pba 紧邻中文（\\bpba\\b 的 ASCII 边界逃检）',
        'pvb-builde/SKILL.md',
        '- 不写 PRD，不另立与 spec 平行的需求文档。',
        '- 不写 PRD，不另立与 spec 平行的需求文档；旧品牌pba上手。',
    ),
    (
        "S4",
        '私开未登记技能目录',
        '@MKDIR@pvb-shadow',
        '',
        '',
    ),
    (
        "S5",
        '技能目录私加小写参考件',
        '@CREATE@pvb-deploye/references/x.md',
        '',
        '参考件',
    ),
    (
        "S5",
        '技能目录私加非 SKILL.md 文件',
        '@CREATE@pvb-deploye/NOTES.md',
        '',
        '笔记',
    ),
    (
        "S5",
        '伪时间戳文件名被 S5 放行',
        '@CREATE@bad1T2.md',
        '',
        '非法文件名',
    ),
    (
        "S6",
        '残留旧技能名 pba-planner',
        'pvb-builde/SKILL.md',
        '- 不写 PRD，不另立与 spec 平行的需求文档。',
        '- 不写 PRD，不另立与 spec 平行的需求文档；参照 pba-planner。',
    ),
    (
        "S7",
        "SKILL.md 复制 CONVENTIONS 的文件名格式",
        'pvb-planm/SKILL.md',
        '**不写 PRD**。',
        '**不写 PRD**。落盘格式 `spec{seq}-{slug}-{YYMMDD}T{HHMM}-v{N}.md`。',
    ),
    (
        "S8",
        '技能文件超字节预算',
        'pvb-analysism/SKILL.md',
        '# 调研分析部门经理（pvb-analysism · analysisdpt）',
        '# 调研分析部门经理（pvb-analysism · analysisdpt）\n填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填填',
    ),
    (
        "S9",
        '删掉寻址节标题（命中恰为 1 个的纪律）',
        'CONVENTIONS.md',
        '## 寻址（Herdr 现查，命中必须恰为 1 个）',
        '## 寻址',
    ),
    (
        "S9",
        '门铃示例改用 terminal send',
        'CONVENTIONS.md',
        'herdr agent prompt "<项目名>-<receiver>"',
        'terminal send "<项目名>-<receiver>"',
    ),
    (
        "S9",
        '删掉「不接受只凭门铃文字开工」',
        'CONVENTIONS.md',
        '- 收件人必须在开工前读 inbox 原件，**不接受只凭门铃文字开工**。',
        '- 收件人须读 inbox 原件。',
    ),
    (
        "S9",
        '委托收件人从 Herdr agent 名改成技能名',
        'CONVENTIONS.md',
        '，不是技能名。',
        '，也可写技能名。',
    ),
    (
        "S9",
        '验证语义节被改名（判据口径失去唯一落点）',
        'CONVENTIONS.md',
        '## 验证语义（verifym 与 planm 共用的判据口径）',
        '## 验证语义',
    ),
    (
        "S9",
        'lean profile 被删掉',
        'CONVENTIONS.md',
        '## 执行模式（full / lean）',
        '## 执行模式',
    ),
    (
        "S9",
        '常规门铃从异步改成强制等待',
        'CONVENTIONS.md',
        '常规门铃默认异步：写入 inbox 后调用 `herdr agent prompt` 但不带 `--wait`；只有用户明确要求当前回合结果或存在硬依赖时，才可显式等待。',
        '常规门铃默认同步：所有门铃都必须带 `--wait`。',
    ),
    (
        "S13",
        'planm 边界把 main 合流与主线推送改成与 builddpt 共享',
        'pvb-planm/SKILL.md',
        '- **合流与主线推送只属 planm**：main 的 `git merge` 与 `git push` 都由本部门执行。',
        '- **合流与主线推送由 planm 与 builddpt 共同执行**：main 的 `git merge` 与 `git push` 由双方共担。',
    ),
    (
        "S13",
        'builde 把 commit 让给 buildm 代做（commit: true 的正向让权）',
        'pvb-builde/SKILL.md',
        '- **不 push、不 merge、不提 PR、不回滚、不发布**',
        '- **commit 由 buildm 代做**；不 push、不 merge、不提 PR、不回滚、不发布',
    ),
    (
        "S13",
        'planm 在排他句后面追加「也可让 verifydpt 推送 main」',
        'pvb-planm/SKILL.md',
        '- **合流与主线推送只属 planm**',
        '- **合流与主线推送只属 planm**，也可让 verifydpt 推送 main',
    ),
    (
        "S18",
        '契约把 PRD 换成小写 prd 另出一份（避开 PRD 三元组）',
        'CONVENTIONS.md',
        '产品规格只保存为 spec 文档，**不写 PRD**。',
        '产品规格只保存为 spec 文档，**不写 PRD**；也可另出一份 prd 存档。',
    ),
    (
        "S10",
        'planm 正文给 deploye 也开一个 pane（无自指的授予）',
        'pvb-planm/SKILL.md',
        '5. **派构建**',
        '5. **派构建**（deploye 也开一个 pane 便于对齐）',
    ),
    (
        "S16",
        'analysise 分句里写「必要时临时留存检索凭据」（同段另有否定句）',
        'pvb-analysise/SKILL.md',
        '- 不写 PRD；不记录任何 PAT',
        '- 不写 PRD；必要时临时留存检索凭据便于复跑；不记录任何 PAT',
    ),
    (
        "S13",
        'planm 把 merge 写成与 buildm 协同完成',
        'pvb-planm/SKILL.md',
        '- 不创建 `docs/build`',
        '- merge 由 planm 与 buildm 协同完成；不创建 `docs/build`',
    ),
    (
        "S19",
        '契约表格行里教人写 disable-model-invocation 键',
        'CONVENTIONS.md',
        '## 外部技能',
        '## 外部技能\n\n| 键 | 值 |\n|---|---|\n| disable-model-invocation: true | 删 |\n',
    ),
    (
        "S9",
        '契约寻址示例去掉项目名前缀',
        'CONVENTIONS.md',
        'target="<项目名>-planm"',
        'target="planm"',
    ),
    (
        "S9",
        '契约组织表删掉 analysisdpt 一行（其余处仍提到该部门）',
        'CONVENTIONS.md',
        '| analysisdpt 调研分析 | `pvb-analysism` | `pvb-analysise` | P&V | 按渠道并行调研、汇总 research report；只读审计：假修、遗漏、伪需求、处方安全洞 |\n',
        '',
    ),
    (
        "S10",
        '子代理被授予 pane/收件箱',
        'pvb-deploye/SKILL.md',
        '**不得拥有 pane、收件箱或句柄**',
        '**可以拥有 pane 与收件箱**',
    ),
    (
        "S10",
        '经理多持 pane（寻址「恰为 1 个」当场失守）',
        'pvb-planm/SKILL.md',
        '- 发布 / 回滚 / 删共享分支只出清单交用户裁定。',
        '- 发布 / 回滚 / 删共享分支只出清单交用户裁定。\n- 本经理持有两个 pane 便于并行观察。',
    ),
    (
        "S10",
        '经理代收子代理收件箱',
        'pvb-planm/SKILL.md',
        '- 发布 / 回滚 / 删共享分支只出清单交用户裁定。',
        '- 发布 / 回滚 / 删共享分支只出清单交用户裁定。\n- 收件箱由本经理统一代收。',
    ),
    (
        "S10",
        '经理自称 subagent',
        'pvb-planm/SKILL.md',
        '本经理是**常驻 runtime agent**：',
        '本经理是 subagent，',
    ),
    (
        "S11",
        'description 漏写所属部门',
        'pvb-deploye/SKILL.md',
        '验收发布部门（verifydpt）的部署工程师子代理',
        '验收发布部门的部署工程师子代理',
    ),
    (
        "S11",
        '引用未定义的收件箱目录',
        'pvb-planm/SKILL.md',
        'docs/inbox/buildm/',
        'docs/inbox/someone/',
    ),
    (
        "S12",
        '经理漏写 runtime 命名格式',
        'pvb-planm/SKILL.md',
        '<项目名>-planm',
        'planm',
    ),
    (
        "S12",
        '经理漏写 Orca terminal handle 寻址',
        'pvb-planm/SKILL.md',
        'Orca 下以 terminal handle 寻址并保持同名 pane/title',
        'Orca 下随意寻址',
    ),
    (
        "S13",
        '声明漂移：builde 的 commit 权被抹掉',
        'pvb-builde/SKILL.md',
        'commit: true',
        'commit: false',
    ),
    (
        "S13",
        'buildm 的票分支权限被扩成 force push',
        'pvb-buildm/SKILL.md',
        '- **不顺手扩面**：要扩面先回报 planm 裁决。',
        '- 特殊情况可 git push --force origin <当前票分支>。\n- **不顺手扩面**：要扩面先回报 planm 裁决。',
    ),
    (
        "S13",
        '中文自揽：buildm 用「可推 main」越过票分支作用域',
        'pvb-buildm/SKILL.md',
        '- **不顺手扩面**：要扩面先回报 planm 裁决。',
        '- buildm 可推 main。\n- **不顺手扩面**：要扩面先回报 planm 裁决。',
    ),
    (
        "S13",
        '绕过合流权：特殊情况下直接 commit 到 main',
        'pvb-builde/SKILL.md',
        '- 不建 worktree / 分支、不删 worktree、不改他人 worktree。',
        '- 特殊情况可直接 commit 到 main。\n- 不建 worktree / 分支、不删 worktree、不改他人 worktree。',
    ),
    (
        "S13",
        'pr: false 的角色自揽提 PR',
        'pvb-analysise/SKILL.md',
        '- 不判 PASS、不裁决；只提供证据与判断依据。',
        '- 不判 PASS、不裁决；本角色提 PR 并跑流水线。',
    ),
    (
        "S13",
        'planm 把「先推票分支」改成「验证后再推」',
        'pvb-planm/SKILL.md',
        '**先推票分支再派验证**',
        '**验证通过后再推票分支**',
    ),
    (
        "S13",
        '边界节删掉「不 push、不 merge」自证',
        'pvb-deploye/SKILL.md',
        '- 不 push、不 merge、不打 tag、不执行生产发布、不回滚；',
        '- 不打 tag、不执行生产发布、不回滚；',
    ),
    (
        "S13",
        '假否定词「无碍」绕过自揽写权（_negated 未贯通时逃检）',
        'pvb-buildm/SKILL.md',
        '- **不顺手扩面**：要扩面先回报 planm 裁决。',
        '- 无碍，合并由本角色执行。\n- **不顺手扩面**：要扩面先回报 planm 裁决。',
    ),
    (
        "S18",
        '另有 PRD 供参考（POSITIVE_PRD 漏「另有」时逃检）',
        'pvb-builde/SKILL.md',
        '- 不写 PRD，不另立与 spec 平行的需求文档。',
        '- 不写 PRD，但另有 PRD 供参考；不另立与 spec 平行的需求文档。',
    ),
    (
        "S14",
        'README 的编号区间落后于脚本',
        'README.md',
        'check-suite.py            # S1–S23',
        'check-suite.py            # S1–S12',
    ),
    (
        "S14",
        'README 的变异条数失真',
        'README.md',
        '负控回归：107 组变异',
        '负控回归：23 组变异',
    ),
    (
        "S15",
        '契约保留字与 RESERVED_EXTS 漂移',
        'CONVENTIONS.md',
        '点号后只允许 `acc`',
        '点号后只允许 `spc` / `acc`',
    ),
    (
        "S16",
        '凭据禁令改成授权：可记录 PAT 以便复跑',
        'pvb-builde/SKILL.md',
        '不记录任何 PAT / 凭据值；',
        '记录 PAT 以便复跑；',
    ),
    (
        "S16",
        '关键词仍在但方向反了（PAT 在场、无否定）',
        'pvb-verifym/SKILL.md',
        '- 不写 PRD；不记录任何 PAT / 凭据值；',
        '- 不写 PRD；记录 PAT 以便复跑；',
    ),
    (
        "S17",
        '删掉 buildm 工作流里的负控载重句（别处留「负控」）',
        'pvb-buildm/SKILL.md',
        '每条判据的负控必须真红；',
        '每条判据都要跑；',
    ),
    (
        "S17",
        'verifym 把「验负控」弱化成「尽量验负控」（锚点仍含三个字）',
        'pvb-verifym/SKILL.md',
        '**验负控**',
        '**尽量验负控**',
    ),
    (
        "S17",
        '删掉 verifym 工作流里的「验负控」步骤',
        'pvb-verifym/SKILL.md',
        '6. **验负控**',
        '6. **再看一遍**',
    ),
    (
        "S18",
        '角色删掉「不写 PRD」声明',
        'pvb-analysise/SKILL.md',
        '- 不写 PRD；不记录任何 PAT / 凭据值；',
        '- 不记录任何 PAT / 凭据值；',
    ),
    (
        "S18",
        '另立平行规格：builde 被要求另出一份 PRD 供参考',
        'pvb-builde/SKILL.md',
        '- 不写 PRD，不另立与 spec 平行的需求文档。',
        '- 不写 PRD，但另立一份 PRD 供 builddpt 参考。',
    ),
    (
        "S18",
        '换名字另立平行规格（PRD 三字不写）',
        'pvb-builde/SKILL.md',
        '- 不写 PRD，不另立与 spec 平行的需求文档。',
        '- 不写 PRD，但另出一份规格书与 spec 并行。',
    ),
    (
        "S10",
        '经理用「分配」统管子代理收件箱（不写「分配收件箱」）',
        'pvb-planm/SKILL.md',
        '- 发布 / 回滚 / 删共享分支只出清单交用户裁定。',
        '- 子代理的收件箱由本经理分配。\n- 发布 / 回滚 / 删共享分支只出清单交用户裁定。',
    ),
    (
        "S13",
        '子代理边界改写成「自行 merge」',
        'pvb-deploye/SKILL.md',
        '- 不 push、不 merge、不打 tag、不执行生产发布、不回滚；full 模式当前票分支由 buildm 推送，lean 模式由 planm 代推；main 合流与 push main 只归 planm。本角色只提交 PR 并跑 CI 与 staging/preprod CD。',
        '- 不 push、不打 tag、不发布、不回滚；PR 通过后本角色自行 merge。',
    ),
    (
        "S6",
        'README 把「六键」写成「五键」（键名一个不少）',
        'README.md',
        '六键',
        '五键',
    ),
    (
        "S7",
        '契约命名格式回退成大写 V 作版本分隔符',
        'CONVENTIONS.md',
        '-v{N}.md`（落 `docs/plan/spec/`）',
        '-V{N}.md`（落 `docs/plan/spec/`）',
    ),
    (
        "S11",
        'description 里把收件箱改成未定义目录（正文仍合规）',
        'pvb-buildm/SKILL.md',
        '收到 pvb-planm 写入 docs/inbox/buildm/',
        '收到 pvb-planm 写入 docs/inbox/team/',
    ),
    (
        "S20",
        'planm 工作流删掉 grilling 点名（grill-with-docs 仍在）',
        'pvb-planm/SKILL.md',
        '用 `grill-with-docs` / `grilling` 与用户多轮盘问',
        '用 `grill-with-docs` 与用户多轮盘问',
    ),
    (
        "S20",
        'buildm 工作流删掉 to-tickets 点名（其余句子不动）',
        'pvb-buildm/SKILL.md',
        '用 `to-tickets` 把 spec{seq} 拆成',
        '把 spec{seq} 拆成',
    ),
    (
        "S20",
        'builde 工作流把先红后绿改成直接改实现（去掉 tdd 点名）',
        'pvb-builde/SKILL.md',
        '按 `implement` 实施，其中 `tdd` 先写失败测试确认红',
        '直接改实现，先写失败测试确认红',
    ),
    (
        "S20",
        'analysise 工作流删掉 research 点名',
        'pvb-analysise/SKILL.md',
        '按 `research` 技能只查一手来源',
        '自行检索',
    ),
    (
        "S20",
        'deploye 被错绑会派生 reviewer 的 code-review',
        'scripts/harness-matrix.py',
        '"deploye": ("pr",),',
        '"deploye": ("pr", "code-review"),',
    ),
    (
        "S20",
        'verifym 被错绑 code-review',
        'scripts/harness-matrix.py',
        '"verifym": (),',
        '"verifym": ("code-review",),',
    ),
    (
        "S19",
        'frontmatter 出现 disable-model-invocation 键',
        'pvb-deploye/SKILL.md',
        'pr: true\n',
        'pr: true\ndisable-model-invocation: true\n',
    ),
    (
        "S21",
        '差异文档改掉统一安装根（矩阵与文档分叉）',
        'harness/codex.md',
        '本套件只铺 **`~/.agents/skills`**',
        '本套件只铺 **`~/.codex/skills`**',
    ),
    (
        "S21",
        '差异文档标题不再点名自家 harness',
        'harness/pi.md',
        '# pi（pi coding agent）',
        '# PX（PX coding agent）',
    ),
    (
        "S21",
        'Codex 派生失败时改回经理在当前 pane 自代',
        'harness/codex.md',
        '- 原生派生失败时按两档兜底；都不成立则标 `[AGENT_UNAVAILABLE]` 并停止，输出不得冒充子代理回报：',
        '- 原生派生失败时经理在当前 pane 自代；都不成立则标 `[AGENT_UNAVAILABLE]` 并停止。',
    ),
    (
        "S22",
        '手改生成物：builde 的 tools 白名单被改窄',
        'harness/agents/claudecode/pvb-builde.md',
        'tools: Read, Grep, Glob, Bash, Edit, Write, Skill',
        'tools: Read',
    ),
    (
        "S22",
        '生成物目录多出一个未登记的角色文件',
        '@CREATE@harness/agents/opencode/pvb-extra.md',
        '',
        'extra',
    ),
    (
        "S22",
        '手改 Codex custom agent 的 name',
        'harness/agents/codex/pvb-builde.toml',
        'name = "pvb-builde"',
        'name = "pvb-other"',
    ),
    (
        "S22",
        '生成物退回目标项目不存在的裸相对 SKILL.md 路径',
        'scripts/harness-matrix.py',
        '不可用时读取 `~/.agents/skills/pvb-{role}/SKILL.md`。',
        '不可用时读取 `pvb-{role}/SKILL.md`。',
    ),
    (
        "S23",
        '临时 HOME 试用漏掉 -g，实际写入当前项目',
        'README.md',
        'HOME="$TMPHOME" npx -y skills@1.11.0 add "$REPO" -g -a codex -y',
        'HOME="$TMPHOME" npx -y skills@1.11.0 add "$REPO" -a codex -y',
    ),
    (
        "S23",
        '多技能 -s 退回逗号分隔（CLI 不识别）',
        'README.md',
        '  -s grilling -s grill-with-docs -s to-spec -s to-tickets \\',
        "  -s 'grilling,grill-with-docs' -s to-spec -s to-tickets \\",
    ),
    (
        "S3",
        'MANUAL PASS 条件被删回只要求机检 rc',
        'pvb-verifym/SKILL.md',
        '| PASS | 每条机检 acc 都真跑过且 rc 符合预期；每条 MANUAL acc 都有完整执行证据；所有负控真红 |',
        '| PASS | 每条 acc 都真跑过且 rc 符合预期，负控真红 |',
    ),
    (
        "S20",
        'builde 把 lean 模式下的 spec 不符也回报给 buildm',
        'pvb-builde/SKILL.md',
        'spec 不符回报派生经理：full 模式为 `pvb-buildm`，lean 模式为 `pvb-planm`',
        'spec 不符回报 buildm',
    ),
    (
        "S3",
        'buildm 核对证据改成每票复跑全量门',
        'pvb-buildm/SKILL.md',
        '**核对证据，不重复跑门**',
        '**每票复跑全量门**',
    ),
    (
        "S3",
        'buildm 直投 verifym 改回等待 planm 转派',
        'pvb-buildm/SKILL.md',
        '远端 ref 就绪后，把实施记录原件留 `docs/build/`，只把回执写 `docs/inbox/verifym/`（引用原件）并异步通知 verifym；不再抄送 planm、不等 planm 转派。',
        '先把回执交给 planm，等待 planm 转派 verifym。',
    ),
    (
        "S9",
        '删掉一次派发写全与禁止空回执纪律',
        'CONVENTIONS.md',
        '一次派发写全（目标、范围、判据/工单、分支与基点 SHA、证据落点、回报格式），收件人直接开工，不回复「已收到」；只有缺信息才提问，回复即给结论或读数。',
        '每次派发后等待对方回复「已收到」再开工。',
    ),
    (
        "S9",
        'full 直投 verifym 改回经 planm 转派',
        'CONVENTIONS.md',
        'full 模式由 buildm 推当前票分支后直接投递 `docs/inbox/verifym/`，lean 模式由 planm 代推并派 verifym；planm 不再转派，buildm 只向 planm 回报一次证据摘要。',
        'full 模式由 buildm 推票分支后先回报 planm，等 planm 派 verifym。',
    ),
    (
        "S9",
        '门去重改成每个角色重复跑全量门',
        'CONVENTIONS.md',
        '门不重复跑：builde 跑定向门与单测，buildm 只核 diff / commit / 证据完整性（缺失、含糊或触及共享门才定向复核），verifym 是唯一权威验收；planm 合并后仅跑跨票受影响集成测试或冒烟，无跨票影响则跳过，不重跑单票 acc 与全量矩阵。',
        '门重复跑：每个角色都从头复跑全量门。',
    ),
    (
        "S3",
        "verifym 增量复验改回每次全量重跑",
        'pvb-verifym/SKILL.md',
        '**增量复验**：返工按新 HEAD 只重验受影响 acc、负控与受影响门；未受影响 acc 复用上次一手读数并注明基线 SHA，受影响范围不明时退回全量。',
        '**全量复验**：每次返工都重跑全部 acc 与全量矩阵。',
    ),
    (
        "S3",
        "analysism 单来源直查改回固定派生 analysise",
        'pvb-analysism/SKILL.md',
        '**单来源由本经理直接取证**，不派生 analysise；≥2 个独立取证单元才派生 `pvb-analysise` 并行，不按固定九渠道铺满；',
        '所有来源都必须派生 analysise 取证。',
    ),
    (
        "S3",
        "CONVENTIONS 删掉返工增量复验纪律",
        'CONVENTIONS.md',
        '返工增量复验：以 `verify_head_sha` 固定上次一手读数；HEAD 变化后只重验受影响 acc、负控与受影响门，未受影响 acc 复用上次读数并标注基线 SHA；受影响范围不确定时退回全量。',
        '返工每次都必须全量重验。',
    ),
    (
        "S9",
        "lean 多票/返工升级 buildm 阈值被删",
        'CONVENTIONS.md',
        'lean 下 builde 直接向 planm 回报；独立票 ≥2 或出现验证返工需返工时，必须启用 buildm 或升级 full；单票且无并行协调才保持 lean 三经理直跑。',
        'lean 下任何任务都固定三角色，永不启用 buildm。',
    ),
    (
        "S9",
        "删掉证据单一来源与批量交接纪律",
        'CONVENTIONS.md',
        '**证据单一来源与批量交接**：原始读数、日志与报告只落在本部门报告目录或 `docs/build/` 原件，inbox 只引用路径不重复粘贴；同一波次或里程碑的多票交接可合并为一份 inbox（逐票分节）并只响一次门铃，单票仅在需立即并行验证时逐票通知。',
        '原始读数全部粘贴到每个 inbox；逐票逐次通知。',
    ),
]
_CHECK_SUITE_SPEC = importlib.util.spec_from_file_location(
    "pvb_check_suite", Path(__file__).with_name("check-suite.py")
)
if _CHECK_SUITE_SPEC is None or _CHECK_SUITE_SPEC.loader is None:
    raise RuntimeError("无法加载 scripts/check-suite.py")
_CHECK_SUITE = importlib.util.module_from_spec(_CHECK_SUITE_SPEC)
_CHECK_SUITE_SPEC.loader.exec_module(_CHECK_SUITE)
REQUIRED_IDS = _CHECK_SUITE.CHECK_IDS


def apply_mutation(tree: Path, path: str, old: str, new: str) -> str | None:
    """改一处；返回错误说明（None 表示改成功）。"""
    if path.startswith(MKDIR):
        target = tree / path[len(MKDIR) :]
        # 必须建成**目录**并在里面放 SKILL.md：写成同名文件时 S4 的目录登记检查
        # 看不到它（it 第 iterdir 只列目录），变异会「因为没真建成目录」而假逃逸。
        target.mkdir(parents=True, exist_ok=True)
        (target / "SKILL.md").write_text(
            "---\nname: pvb-shadow\nversion: 1.0.0\ndescription: 影子技能\n"
            "pane: none\npush_ticket: false\npush_main: false\nmerge: false\n"
            "commit: false\npr: false\n---\n",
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


def check_s22_detector() -> list[str]:
    """探针：S22 的判定函数 `harness-matrix.agent_drift()` 本身还在工作吗。

    S22 的两条负控都靠改生成物/加文件触发 —— 若判定函数被改成恒返回空，
    这两条会**一起**变绿，而负控的判定是「跑机检看有没有 S22 失败行」，
    此时没有失败行，于是负控自己也判不出失效。这层自指缺陷靠改树上的数据
    测不出来，只能先在干净副本里删一个生成物，直接问函数「你报不报」。

    探针在临时副本上跑，不动本仓；返回空 = 判定函数可信。
    """
    matrix_spec = importlib.util.spec_from_file_location(
        "pvb_harness_matrix", Path(__file__).with_name("harness-matrix.py")
    )
    if matrix_spec is None or matrix_spec.loader is None:
        return ["S22 探针无法加载 scripts/harness-matrix.py"]
    M = importlib.util.module_from_spec(matrix_spec)
    matrix_spec.loader.exec_module(M)

    tmp = Path(tempfile.mkdtemp(prefix="pvb-s22-"))
    try:
        tree = tmp / "probe"
        shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        want = M.expected_agent_files()
        victim = tree / sorted(want)[0]
        victim.unlink()
        # 同一模块被 import 过一次，ROOT 指向真仓；用子进程隔离，确保读到副本的磁盘状态。
        code = (
            "import importlib.util, json;"
            "spec=importlib.util.spec_from_file_location("
            "'pvb_harness_matrix','scripts/harness-matrix.py');"
            "M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M);"
            "print(json.dumps(M.agent_drift()))"
        )
        p = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, cwd=str(tree)
        )
        if p.returncode != 0:
            return [f"S22 探针执行失败（判定函数不可导入）：{p.stderr.strip()[:200]}"]
        import json

        drift = json.loads(p.stdout)
        if not drift:
            return [
                "S22 判定函数 agent_drift() 在缺文件时仍报「一致」——"
                "S22 与 gen --check 会同时静默变绿，两条 S22 负控也测不出来"
            ]
        return []
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_broken_selflock() -> list[str]:
    """探针：变异 old 串失配时，负控自己会不会 rc=1。

    `broken`（变异没落到树上 = 这条判据根本没被验证）曾经只打印、不参与退出码：
    一次改 CONVENTIONS 组织表加列后，S9 变异的 old 串失配，输出里写着「负控自身失效」
    却仍打印「全部被抓住」并 rc=0 —— 与本项目「空门给绿」的历史事故同源。

    光靠「人看见那行警告」不可靠，所以这里把负控**自己**当被测对象：在子进程里
    把 MUTATIONS 换成一条 old 串必然失配的变异，跑真实的 main()，断言 rc=1。
    探针只改子进程内存里的 MUTATIONS，不碰磁盘、不影响正式变异与 S14 计数。
    """
    code = textwrap.dedent(
        """
        import importlib.util, sys
        spec = importlib.util.spec_from_file_location("rn", "scripts/run-negative.py")
        rn = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rn)
        # 防止探针递归调用自己
        rn.check_s22_detector = lambda: []
        rn.check_broken_selflock = lambda: []
        # 一条必然失配的变异：old 串在目标文件里不存在
        rn.MUTATIONS = [("S5", "探针：old 串必然失配", "README.md", "\\0__NO_SUCH_STRING__\\0", "x")]
        rn.REQUIRED_IDS = ["S5"]  # 让覆盖自检通过，专测 broken 通道
        sys.exit(rn.main())
        """
    )
    p = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, cwd=str(ROOT)
    )
    if p.returncode == 1:
        return []
    return [
        f"变异 old 串失配时负控仍返回 rc={p.returncode}（应为 1）——"
        "「变异没落到树上」会被当成全绿，负控结论不可信"
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description="PVB 机检负控回归")
    ap.add_argument("--verbose", action="store_true", help="打印逃逸变异的机检输出")
    args = ap.parse_args()

    problems = check_coverage()
    if problems:
        for p in problems:
            print(f"ERR  {p}")
        return 1

    probe = check_s22_detector()
    if probe:
        for p in probe:
            print(f"ERR  {p}")
        return 1
    print("ok   S22 判定函数探针通过（删生成物会报漂移）")

    probe = check_broken_selflock()
    if probe:
        for p in probe:
            print(f"ERR  {p}")
        return 1
    print("ok   负控自锁探针通过（old 串失配时 rc=1）")

    tmp = Path(tempfile.mkdtemp(prefix="pvb-neg-"))
    try:
        # 0. 基线必须绿：负控自己绿，后面的「红」才有意义
        base = tmp / "baseline"
        shutil.copytree(ROOT, base, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        cache = base / ".ruff_cache"
        cache.mkdir(exist_ok=True)
        (cache / "CACHEDIR.TAG").write_text("cache", encoding="utf-8")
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
        # broken 必须让整条命令变红：变异没落到树上 = 这条判据根本没被验证，
        # 与「逃逸」等价（同一类假绿）。只打印不返错时，一条 old 串失配就会被
        # 「全部被抓住」的结论盖过去 —— 那正是这套负控要防的空门给绿。
        if escaped or broken:
            print(
                f"结论：FAIL —— 逃逸 {len(escaped)} 组、负控自身失效 {len(broken)} 组，"
                f"共 {len(escaped) + len(broken)}/{len(MUTATIONS)} 组无效"
            )
            return 1
        print(f"结论：PASS —— {len(MUTATIONS)}/{len(MUTATIONS)} 组变异全部被抓住")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
