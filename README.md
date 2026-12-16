# PVB —— P&V 与 Builder 两块协作套件

主运行时是 **Herdr**，次运行时是 **Orca**；主要 harness 是 **Codex / Pi / OpenCode**。身份、寻址和通信见 `herdr.md` 与 `orca.md`。

四个经理是常驻 Herdr agent，各占一个 pane；三个子代理无 pane。组织分两块：**P&V**（定义需求 / 规划 / 验收）与 **Builder**（构建实施）；每项权力归一个部门，谁都不能自己判自己。

## 组织

两块四部门七个角色。**P&V 块** = plandpt + verifydpt + analysisdpt（5 角色）；**Builder 块** = builddpt（2 角色）。两块不是新的权力层，四权分立仍是底线。

| 部门 | 经理（常驻 Herdr agent） | 子代理（无 pane） | 所属块 |
|---|---|---|---|
| plandpt 规划设计 | `pvb-planm` | —（spec 直接起草） | P&V |
| builddpt 构建实现 | `pvb-buildm` | `pvb-builde` | Builder |
| verifydpt 验收发布 | `pvb-verifym` | `pvb-deploye` | P&V |
| analysisdpt 调研分析 | `pvb-analysism` | `pvb-analysise` | P&V |

四权分立（一部门一权，不跨部门兼权）：实现与票分支发布权（Builder 块的 builddpt）≠ 验证权（P&V 块的 verifydpt）≠ 合流与主线发布权（P&V 块的 plandpt）≠ 调研与审计权（P&V 块的 analysisdpt）。
具体落点：`git commit` 由 builde 落、buildm 核对并只推当前票分支且直投 verifym 启动验证；main 的 merge 与 push 只归 planm，lean 模式没有 buildm 时由 planm 代推当前票分支并派 verifym；本地验收由 verifym 直接执行并判 PASS，testcase / CI / staging CD 与 PR 提交归 verifydpt（deploye 跑流水线并提 PR）；生产发布与回滚不属任何角色，只出清单交用户裁定。

这套划分不是只写在文档里：每个 `SKILL.md` 的 frontmatter 用 `pane` / `push_ticket` / `push_main` / `merge` / `commit` / `pr` 六键自报权限；planm 的票分支推送明确标为 lean 兜底，buildm 只允许当前票分支，主线推送只归 planm。机检拿脚本内的 `RIGHTS` 期望表逐角色比对，声明与正文表述不一致即 FAIL。

## 执行模式

- **full**：七个角色全开，适合跨模块、高风险、多票并行或需要发布审计的工作；spec 仍由 planm 直接起草，本地验收由 verifym 直接执行。
- **lean**：固定 `planm + builde + verifym`。verifym 直接跑本地只读验收；deploye、buildm、analysism 按需启用，PASS/FAIL 结论权仍只归 verifym。独立票 ≥2 或出现返工时必须启用 buildm 或升级 full。
- 调研只在外部证据、技术选型或独立审计确有需要时启用，不作为默认步骤。

## 产物链（spec 驱动）

产品规格只存 spec 文档，**不写 PRD**。单向链：

```
用户 grill ←planm→ 意图澄清
   → 按需委托 analysisdpt 调研 → research report（单来源由 analysism 直查，不需要则跳过）
   → planm 直接用 to-spec 起草并固化 spec{seq} 落 docs/plan/spec/（含验收标准 {seq}.acc{M}）
   → full 由 buildm 拆票建 workspace 派发；lean 由 planm 建票分支/worktree 后直接派生 builde
   → 所有真实独立工单并行实施，不设固定最低代理人数，并 commit
   → full 由 buildm 推当前票分支后直投 verifym；lean 由 planm 代推并派 verifym
   → verifym 直接跑本地 acc + Standards/Spec（独立域 ≥2 并行；返工只增量复验），按需并行派生 deploye 跑 CI/PR
   → 按依赖波次批量 merge PASS 票，只跑跨票受影响集成测试/冒烟并 push main
```

门铃默认异步，一次派发写全、不回复空回执；同一波次多票可合一份 inbox 一次门铃；证据原件只落本部门报告目录，inbox 只引用路径。门不重复跑：builde 跑定向门，buildm 只核证据，verifym 是唯一权威验收，planm 合并后只跑跨票受影响集成测试/冒烟。full 模式下 verifym 把实现缺陷直通 buildm；lean 模式只向 planm 发 `dispatch-builde` 请求，由 planm 机械派发，不重新解释或等待审批。

## 层级

- 经理是**常驻 Herdr agent**，唯一 agent 名为 `<项目名>-<经理名>`，例如 `myproj-planm`；名字须匹配 `[a-z][a-z0-9_-]{0,31}`。
- 子代理**不得持有 pane、收件箱或句柄**，走 harness 原生 subagent 派生，只向派发它的经理回报。
- 技能名带套件前缀（`pvb-planm`），Herdr agent 名带项目前缀（`myproj-planm`），两者不同。

## 多 harness 子代理定义

三个子代理（builde / deploye / analysise）在四家 harness 上以不同机制派生，差异集中记在 `harness/<name>.md`，机器事实集中在 `scripts/harness-matrix.py`：

| harness | 技能发现 | 子代理机制 | 定义目录 |
|---|---|---|---|
| claudecode | `Skill` 工具 / `/pvb-<role>` | 原生命名子代理 | `~/.claude/agents/` |
| codex | `/skills` / `$pvb-<role>` | 原生 custom agent | `~/.codex/agents/` |
| pi | prompt 注入 + `skills:` 白名单 | 原生（`pi-subagents`） | `~/.pi/agent/agents/` |
| opencode | `skill({id})` / `@pvb-<role>` | 原生 subagent | `~/.config/opencode/agents/` |

核心支持三家：codex / pi / opencode；claudecode 仅保留兼容定义，不作为主要维护面。矩阵内的四家只铺 `~/.agents/skills` 一处技能。四家的子代理定义由 `harness-matrix.py` 的 `render_agent()` 单一来源生成，**手改生成物即失败**：S21 校验矩阵与差异文档一致，S22 校验生成物逐字节不漂移，负控逐项覆盖。重生成与校验：

```bash
python3 scripts/gen-harness-agents.py --write   # 改矩阵/渲染函数后重生成
python3 scripts/gen-harness-agents.py --check   # 只比对
```

差异文档里的「实测版本」随 CLI 升级而漂移：S21 把矩阵 `source` 的版本锚进文档，改版本必须两处同步。最近一次核对（2026-12-15）：claude 2.1.347 / codex 0.177.4 / pi 1.10.0 / opencode 2.5.1。

## npx skills 发现/试用（三家 harness；生产安装请用下一节软链法）

> **⚠️ 只用于发现与试用，不要拿它做生产安装。** `skills@1.11.0` 默认装的是**拷贝**不是软链：
> 本地改技能不会自动生效；它只装 7 份 `SKILL.md`，不装 12 个子代理定义。
> （历史上它还多一个坑：它会把目录名强制小写化，而旧版角色名是 `pvb-planM` 这种大小写
> 混写，小写后与 `name:` 及子代理定义的引用名不符，按名加载即断。5.0.0 起角色名原生全小写，
> 这条冲突已消失，但上面两条仍使它不适合生产安装。）
> 需要真正可用的安装，直接用下一节「装到本机（软链，不拷贝）」。

`skills@1.11.0` 需要 Node.js 22.20+，可列出/拉取本仓技能（2026-12-15 实测 `-l` 列出 7 个 `pvb-*`）：

```bash
npx -y skills@1.11.0 add aragornpangit/pvb -l     # 只列，列出 7 个 pvb-* 技能

# `-g` 必须保留：否则会写当前仓库，而不是临时 HOME
TMPHOME=$(mktemp -d)
REPO="$(git rev-parse --show-toplevel)"
HOME="$TMPHOME" npx -y skills@1.11.0 add "$REPO" -g -a codex -y
find "$TMPHOME" -path '*/skills/pvb-*' -type d | sort
```

agent 键是 `codex` / `opencode` / `pi`，不是技能角色名。每次只选实际要试用的一个 harness；本地路径始终从当前仓库推导。

这条命令还有两个限制：

1. **只装 7 份 `SKILL.md`，不装 12 个 agent 子代理定义**，也不改外部技能。缺了子代理定义时，经理派活只能靠模型临场猜。
2. 全局安装写入所选 agent 的技能目录；`-a codex` 实测走 universal 根 `~/.agents/skills/`。实测输出：

```
✓ pvb-planm (copied) → ~/.agents/skills/pvb-planm
✓ pvb-builde (copied) → ~/.agents/skills/pvb-builde
... 共 7 个
```

`npx skills` 装的是拷贝，且只覆盖 `SKILL.md`：拿来试用够用，长期用请直接走下一节的软链方案（改本仓即刻生效，子代理定义也一起挂上）。

## 装到本机（软链，不拷贝）

```bash
SKILLS="pvb-planm pvb-buildm pvb-builde pvb-verifym pvb-deploye pvb-analysism pvb-analysise"

# 从本仓所在目录推导源路径，套件挪位置不用改脚本
SRC="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"

mkdir -p ~/.agents/skills
for s in $SKILLS; do
  ln -sfn "$SRC/$s" ~/.agents/skills/$s
done
```

矩阵只覆盖 claudecode / codex / pi / opencode 四家（`scripts/harness-matrix.py`）：只有这四家实测过技能发现与子代理派生，S21 / S22 也只校验它们。**一个实体只在 `~/.agents/skills` 铺设**；不要再向其他 harness 技能目录复制实体。

pi 不需要单独落点：pi 同时扫 `~/.agents/skills/` 与 `~/.pi/agent/skills/`，两处同名会重复登记（name collision），只走 `~/.agents/skills/`。
codex 的 `~/.codex/skills` 与 `~/.agents/skills` 同扫，注意不要在两处各放一份实体。

子代理定义另装：

```bash
AGENTS="builde deploye analysise"
mkdir -p ~/.claude/agents ~/.codex/agents ~/.config/opencode/agents ~/.pi/agent/agents
for s in $AGENTS; do
  ln -sfn "$SRC/harness/agents/claudecode/pvb-$s.md" ~/.claude/agents/pvb-$s.md
  ln -sfn "$SRC/harness/agents/codex/pvb-$s.toml" ~/.codex/agents/pvb-$s.toml
  ln -sfn "$SRC/harness/agents/opencode/pvb-$s.md" ~/.config/opencode/agents/pvb-$s.md
  ln -sfn "$SRC/harness/agents/pi/pvb-$s.md" ~/.pi/agent/agents/pvb-$s.md
done
```

引用而不 vendored 的外部技能（`grill-with-docs` / `grilling` / `to-spec` / `to-tickets` / `implement-spec` / `implement` / `tdd` / `research` / `pr`）须另装。可用重复 `-s` 按实际 harness 安装：

角色绑定固定为：`analysise → research`；叶子角色不调用会派生 reviewer 的 `code-review`，builde / verifym 使用内联 Standards / Spec 两轴清单。

使用 Orca 次运行时时另装其版本匹配技能：

```bash
npx skills add https://github.com/stablyai/orca --skill orca-cli --skill orchestration --global
orca-ide skills installed --json
```

```bash
npx -y skills@1.11.0 add mattpocock/skills -g -a codex \
  -s grilling -s grill-with-docs -s to-spec -s to-tickets \
  -s implement -s implement-spec -s research -s tdd -s pr -y
```

`-s` 是 glob；多个技能必须写成重复的 `-s`，逗号分隔实测会报 `[SKILLS_NO_MATCHING_SKILLS]`。跑 Codex 就把 `-a` 换成 `codex`，跑 OpenCode / Pi 就分别换成 `opencode` / `pi`。

装完**务必逐个检查落盘技能的 frontmatter**：`skills` 不会替你删 `disable-model-invocation`，带这个字段的技能只能人工 `/` 调起，子代理派生时调不到。删除后再用。

装完后逐个核对：

```bash
for s in grill-with-docs grilling to-spec to-tickets implement-spec implement tdd research pr; do
  test -f ~/.agents/skills/$s/SKILL.md || echo "MISSING: $s"
done
```

`pr` 缺失时 deploye 可改用仓库已配置的 `gh` / `glab`；两者都不可用则记 `INCONCLUSIVE`，不得伪造 PR。外部技能不可用时必须显式标记，不得静默降级。**引用它们时务必删除其 frontmatter 的 `disable-model-invocation` 字段**——该字段让技能只能人工 `/` 调起，子代理派生时调不到；本仓**技能与根级文档**出现该字段即被 S19 判 FAIL。

## 落地到被服务项目

套件自带 `CONVENTIONS.md`，目标项目必须保留一份项目级契约副本，再建目录骨架：

```bash
cd <项目根>
SUITE_ROOT="<套件根>"
cp "$SUITE_ROOT/CONVENTIONS.md" CONVENTIONS.md
mkdir -p docs/plan/spec docs/build docs/verify docs/analysis docs/handoff \
         docs/inbox/{planm,buildm,verifym,analysism}
```

复制件是目标项目的契约快照；升级套件时先 diff 再显式更新，不静默覆盖项目定制。

`docs/plan/spec/` 放被验证的 spec：planm 起草、经用户批准后落盘，是唯一写者；builddpt / verifydpt / analysisdpt 只读。
子代理没有收件箱：经理直接派生它、它直接回报。

工具白名单只能收窄部分能力，不能替代操作系统沙箱。只读角色即便没有 `Edit` / `Write`，其 `Bash` 仍可能写文件；需要强制隔离时，应同时使用 runtime sandbox、hooks 或独立用户。技能中的写权声明是协作契约，不是安全沙箱本身。

## 校验

```bash
python3 scripts/check-suite.py            # S1–S23
python3 scripts/run-negative.py           # 负控回归：107 组变异必须全部让机检变红
python3 scripts/gen-harness-agents.py --check  # 子代理定义生成物不漂移
```

退出码：`0` 通过，`1` 有错，`2` 用法错误。检查项见脚本头部注释。

`check-suite.py` 只证明「当前树合法」，证明不了「机检抓得住错误」——后者由 `run-negative.py` 负责：它对临时副本逐条注入真实退化（口径反转、权属扩权、目录私开、预算超限…），断言每条都让机检 `rc=1` 且打出对应编号。改完 `check-suite.py` 的规则就跑一遍，否则可能改出一片假绿。

三个脚本由 pre-commit 钩子强制（`git commit` 前自动跑，任一失败即拒绝提交）。新克隆后安装钩子：

```bash
ln -sfn ../../scripts/pre-commit .git/hooks/pre-commit
```

## 已知取舍

机检对最要害的几句口径（结论表三行、`不得降级为 PASS`、`合流与主线推送只属 planm`、`只推当前票分支`、`并行取证`、`最小充分证据集`、`staging/preprod`、动态并行度、异步门铃、lean profile、`不写 PRD`、负控载重句等）用的是**脚本内硬编码的字面锚点**（`CANON_RULINGS` / `NEG_CONTROL_ANCHORS` / `CONVENTIONS_ANCHORS` / `SKILL_VERSIONS`）。改这些句子必须同步改脚本——这是有意的取舍：口径变动必须显形于 diff，代价是维护成本真实存在。

`POSITIVE_CLAIM`（口径反转）仍是措辞枚举：换一种说法仍可能逃过一次，兜底靠上面的锚点。新发现逃逸时，正确做法是把它补成 `run-negative.py` 里的一条变异并修规则，而不是加宽正则。

## 文件

```
CONVENTIONS.md              命名 / 通信 / 写权 / 验证语义 / pane 归属的唯一来源
CHANGELOG.md                版本变更记录
LICENSE                     MIT 使用许可
herdr.md                    主运行时身份、寻址、通信与等待契约
orca.md                     次运行时 CLI、terminal handle、orchestration 契约
pvb-planm/SKILL.md          规划设计部门经理
pvb-buildm/SKILL.md         构建实现部门经理
pvb-builde/SKILL.md         构建工程师（子代理）
pvb-verifym/SKILL.md        验收发布部门经理
pvb-deploye/SKILL.md        部署工程师（子代理，跑 CI、staging/preprod CD、提 PR）
pvb-analysism/SKILL.md      调研分析部门经理
pvb-analysise/SKILL.md      调研与分析工程师（子代理）
scripts/check-suite.py         结构机检（S1–S23）
scripts/run-negative.py        负控回归（107 组，证明机检抓得住错误）
scripts/harness-matrix.py      四 harness 矩阵（机器单一来源）
scripts/gen-harness-agents.py  子代理定义生成物写盘/漂移校验
scripts/pre-commit             提交前钩子（装到 .git/hooks/pre-commit）
harness/<name>.md              四家 harness 的技能/子代理差异实测
harness/agents/<name>/         claudecode/codex/pi/opencode 子代理定义生成物
diagrams/*.mmd                 组织 / 权属 / 运行时 / 工作流 / 时序 / 目录归属图源码
diagrams/*.svg                 上述图的渲染产物（改 .mmd 后重新渲染）
```

## 与 pab 的关系

`/home/pxy/skills/pab` 是同一作者的 5 角色套件（`planM` / `productEngineer` / `buildM` / `developer` / `reviewer`），带工单落 GitLab issue、touches 冲突机检、progress 台账。
PVB 是更窄的一套：**只做 P&V / Builder 两块分权与 spec 验证闭环，不绑定 issue 平台**。技能名带套件前缀（`pab-planM` / `pvb-planm`），装在一起不冲突；但 Herdr agent 名是 `<项目名>-<角色>`，同一项目里两套会用同名角色（pab 侧 `planM`、PVB 侧 `planm`）时，`herdr agent list` 上无法区分谁是谁 —— 一个项目只用一套。
