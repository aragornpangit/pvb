# PVB —— P&V 与 Builder 两块协作套件

四个经理常驻 pane，五个子代理无 pane。组织分两块：**P&V**（定义需求 / 规划 / 验收）与 **Builder**（构建实施）；每项权力归一个部门，谁都不能自己判自己。

## 组织

两块四部门九个角色。**P&V 块** = planDpt + verifyDpt + analysisDpt（6 角色）；**Builder 块** = buildDpt（3 角色）。两块不是新的权力层，四权分立仍是底线。

| 部门 | 经理（常驻 pane） | 子代理（无 pane） | 所属块 |
|---|---|---|---|
| planDpt 规划设计 | `pvb-planM` | `pvb-planE` | P&V |
| buildDpt 构建实现 | `pvb-buildM` | `pvb-buildE` | Builder |
| verifyDpt 验收发布 | `pvb-verifyM` | `pvb-verifyE` · `pvb-deployE` | P&V |
| analysisDpt 调研分析 | `pvb-analysisM` | `pvb-analysisE` | P&V |

四权分立（一部门一权，不跨部门兼权）：实现与 commit 权（Builder 块的 buildDpt）≠ 验证权（P&V 块的 verifyDpt）≠ 推送与合流权（P&V 块的 planDpt）≠ 调研与审计权（P&V 块的 analysisDpt）。
具体落点：`git commit` 由 buildE 落、buildM 核对；票分支推送、main 的 merge 与 push 只归 planM；testcase / CI / CD 与 PR 提交归 verifyDpt（verifyM 判 PASS、deployE 跑流水线并提 PR）；发布与回滚不属任何角色，只出清单交用户裁定。

这套划分不是只写在文档里：每个 `SKILL.md` 的 frontmatter 用 `pane` / `push` / `merge` / `commit` / `pr` 五键自报权限，机检拿脚本内的 `RIGHTS` 期望表逐角色比对，声明与正文表述不一致即 FAIL。

## 产物链（spec 驱动）

产品规格只存 spec 文档，**不写 PRD**。单向链：

```
用户 grill ←planM→ 意图澄清
   → planE 按 to-spec 起草草案（只回报、不落盘）
   → planM 委托 analysisDpt 多渠道调研 → research report
   → planM 固化 spec{seq} 落 docs/plan/spec/（含验收标准 {seq}.acc{M}）
   → buildM 用 to-tickets 拆工单，派 buildE 并行实施（无依赖派满、不少于 4 个）并 commit
   → planM 先推票分支 → verifyDpt 逐条 acc 验收 + deployE 跑 CI/CD 并提 PR
   → PASS 后 planM merge 并 push main
```

## 层级

- 经理是**常驻 pane** 角色，`paneLabel` / `paneName` / `paneTitle` 三处都写 `<项目名>-<经理名>`，例如 `myproj-planM`。
- 子代理**不得持有 pane、收件箱或句柄**，走 harness 原生 subagent 派生，只向派发它的经理回报。
- 技能名带套件前缀（`pvb-planM`），pane 名带项目前缀（`myproj-planM`），两者不同。

## 多 harness 子代理定义

五个子代理（planE / buildE / verifyE / deployE / analysisE）在四家 harness 上以不同机制派生，差异集中记在 `harness/<name>.md`，机器事实集中在 `scripts/harness_matrix.py`：

| harness | 技能发现 | 子代理机制 | 定义目录 |
|---|---|---|---|
| claudecode | `Skill` 工具 / `/pvb-<role>` | 原生命名子代理 | `~/.claude/agents/` |
| codex | prompt 注入清单，无 slash | prompt 内联（无定义目录） | — |
| pi | prompt 注入 + `skills:` 白名单 | 原生（`pi-subagents`） | `~/.pi/agent/agents/` |
| opencode | `skill({id})` / `@pvb-<role>` | 原生 subagent | `~/.config/opencode/agents/` |

矩阵内的四家（claudecode / codex / pi / opencode）只铺 `~/.agents/skills` 一处技能。claude / pi / opencode 的子代理定义由 `harness_matrix.py` 的 `render_agent()` 单一来源生成，**手改生成物即失败**：S21 校验矩阵与差异文档一致，S22 校验生成物逐字节不漂移，负控各配两条。codex 无定义目录，角色正文内联进派生提示。重生成与校验：

```bash
python3 scripts/gen-harness-agents.py --write   # 改矩阵/渲染函数后重生成
python3 scripts/gen-harness-agents.py --check   # 只比对
```

差异文档里的「实测版本」随 CLI 升级而漂移：S21 把矩阵 `source` 的版本锚进文档，改版本必须两处同步。最近一次实测（2026-12-11）：claude 2.1.345 / codex 0.177.1 / pi 1.9.1 / opencode 2.5.1。

## npx skills 发现/试用（三家 harness；生产安装请用下一节软链法）

> **⚠️ 只用于发现与试用，不要拿它做生产安装。** `skills@1.10.1` 会把技能目录名
> **小写化**：`pvb-planM` → `pvb-planm`，而 `SKILL.md` 里的 `name:` 仍是 `pvb-planM`。
> 按名调用 `pvb-planM` 时找不到同名目录，`harness/agents/*/pvb-planM.md` 子代理定义也
> 加载不到技能，**安装后按名即断**。planner 与 builder 各自在临时 HOME 实测确认。
> 需要真正可用的安装，直接用下一节「装到本机（软链，不拷贝）」。

`skills@1.10.1` 可列出/拉取本仓技能（2026-12-12 实测 `-l` 列出 9 个 `pvb-*`）：

```bash
npx skills@1.10.1 add aragornpangit/pvb -l        # 只列，列出 9 个 pvb-* 技能

# 三选一下载到临时 HOME 试用——agent 键是 claude-code，不是 claudecode
TMPHOME=$(mktemp -d)
HOME=$TMPHOME npx skills@1.10.1 add /home/pxy/skills/pbv -a claude-code -y
HOME=$TMPHOME npx skills@1.10.1 add /home/pxy/skills/pbv -a opencode    -y
HOME=$TMPHOME npx skills@1.10.1 add /home/pxy/skills/pbv -a pi          -y
```

**注意本地仓库路径仍是 `/home/pxy/skills/pbv`（目录名没改名），远端才是 `aragornpangit/pvb`。**
本地路径写错会报 `SKILLS_LOCAL_PATH_NOT_FOUND`（2026-12-12 实测）。

这条命令还有两个限制：

1. **只装 9 份 `SKILL.md`，不装 15 个 agent 子代理定义**，也不改外部技能。缺了子代理定义时，经理派活只能靠模型临场猜。
2. **`-y --dry-run` 仍会真的写盘**，别拿 `--dry-run` 当安全检查；试用请像上面那样用临时 `HOME`。实测输出（临时 HOME 下装 9 个，全部小写化）：

```
✓ pvb-planM (copied) → ~/.agents/skills/pvb-planm
✓ pvb-buildE (copied) → ~/.agents/skills/pvb-builde
... 共 9 个，全部由 pvb-<Role> 小写成 pvb-<role>
```

如果一定要用 npx 装出的目录，必须逐个把小写目录 `mv` 回原名（`pvb-planm` → `pvb-planM` 等 9 个），并在 `~/.claude/skills`、`~/.config/opencode/skills` 也做同样处理；这一步做完实质上就是手工重建软链方案，不如直接用下一节。`npx skills` 装的是**拷贝**不是软链，本地改技能不会自动生效。

## 装到本机（软链，不拷贝）

```bash
SKILLS="pvb-planM pvb-planE pvb-buildM pvb-buildE pvb-verifyM pvb-verifyE pvb-deployE pvb-analysisM pvb-analysisE"

# 从本仓所在目录推导源路径，套件挪位置不用改脚本
SRC="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"

mkdir -p ~/.agents/skills
for s in $SKILLS; do
  ln -sfn "$SRC/$s" ~/.agents/skills/$s
done
for h in .claude .codex .codebuddy .opencode .hermes; do
  mkdir -p ~/$h/skills
  for s in $SKILLS; do
    ln -sfn ~/.agents/skills/$s ~/$h/skills/$s
  done
done
```

矩阵只覆盖 claudecode / codex / pi / opencode 四家（`scripts/harness_matrix.py`）：只有这四家实测过技能发现与子代理派生，S21 / S22 也只校验它们。`.codebuddy` 与 `.hermes` 只是额外的软链落点，**未实测、不进矩阵、不生成子代理定义**。

pi 不需要单独落点：pi 同时扫 `~/.agents/skills/` 与 `~/.pi/agent/skills/`，两处同名会重复登记（name collision），只走 `~/.agents/skills/`。
codex 的 `~/.codex/skills` 与 `~/.agents/skills` 同扫，注意不要在两处各放一份实体。

子代理定义另装（codex 无定义目录，跳过）：

```bash
AGENTS="planE buildE verifyE deployE analysisE"
mkdir -p ~/.claude/agents ~/.config/opencode/agents ~/.pi/agent/agents
for s in $AGENTS; do
  ln -sfn "$SRC/harness/agents/claudecode/pvb-$s.md" ~/.claude/agents/pvb-$s.md
  ln -sfn "$SRC/harness/agents/opencode/pvb-$s.md" ~/.config/opencode/agents/pvb-$s.md
  ln -sfn "$SRC/harness/agents/pi/pvb-$s.md" ~/.pi/agent/agents/pvb-$s.md
done
```

引用而不 vendored 的外部技能（`grill-with-docs` / `grilling` / `to-spec` / `to-tickets` / `implement-spec` / `implement` / `tdd` / `code-review` / `pr`）须另装。也可以用同款 npx 方式批量拉（按实际需要挑技能）：

```bash
npx skills@1.10.1 add mattpocock/skills -g -a claude-code \
  -s 'grilling,grill-with-docs,to-spec,to-tickets,implement,implement-spec,code-review,tdd' -y
```

`-s` 是 glob，支持逗号分隔；三家 `<agent>` 键同样是 `claude-code` / `opencode` / `pi`（不是 `claudecode`）。**小写化坑对外部技能同样存在**：装到 `~/.agents/skills` 的技能目录名会被小写，先逐个核对落盘目录名与 `EXT_SKILLS`（`scripts/harness_matrix.py`）里的引用名一致，不一致就按名调用会失败——这是一条需要在你的环境里确认的检查，不是装完就能用。

装完**务必逐个检查落盘技能的 frontmatter**：`skills` 不会替你删 `disable-model-invocation`，带这个字段的技能只能人工 `/` 调起，子代理派生时调不到。删除后再用。

2026-12-11 本机实测：`pr` 全盘未安装；`implement-spec` 只在 `~/.claude/skills` 有，`~/.agents/skills` 与 `~/.codebuddy/skills` 都没有 —— 即 codex / pi / opencode / codebuddy 上 buildM 的 `implement-spec` 必然缺失，按 `[SKILL_UNAVAILABLE]` 口径改用直读其 `SKILL.md`。**引用它们时务必删除其 frontmatter 的 `disable-model-invocation` 字段**——该字段让技能只能人工 `/` 调起，子代理派生时调不到，工作流会静默退化成 agent 自己猜；本仓**技能与根级文档**出现该字段即被 S19 判 FAIL（`scripts/` 与 `harness/` 不在 S19 扫描范围）。

## 落地到被服务项目

套件自带 `CONVENTIONS.md`，装到目标项目后只需建目录骨架：

```bash
cd <项目根>
mkdir -p docs/plan/spec docs/build docs/verify docs/analysis docs/handoff \
         docs/inbox/{planm,buildm,verifym,analysism}
```

`docs/plan/spec/` 放被验证的 spec：planM 起草、经用户批准后落盘，是唯一写者；buildDpt / verifyDpt / analysisDpt 只读。
子代理没有收件箱：经理直接派生它、它直接回报。

## 校验

```bash
python3 scripts/check-suite.py            # S1–S22
python3 scripts/run-negative.py           # 负控回归：77 组变异必须全部让机检变红
python3 scripts/gen-harness-agents.py --check  # 子代理定义生成物不漂移
```

退出码：`0` 通过，`1` 有错，`2` 用法错误。检查项见脚本头部注释。

`check-suite.py` 只证明「当前树合法」，证明不了「机检抓得住错误」——后者由 `run-negative.py` 负责：它对临时副本逐条注入真实退化（口径反转、权属扩权、目录私开、预算超限…），断言每条都让机检 `rc=1` 且打出对应编号。改完 `check-suite.py` 的规则就跑一遍，否则可能改出一片假绿。

两个脚本由 pre-commit 钩子强制（`git commit` 前自动跑，任一失败即拒绝提交），不依赖人记得跑。

## 已知取舍

机检对最要害的几句口径（结论表三行、`不得降级为 PASS`、`推送与合流只属 planM`、`无依赖派满且不少于 4 个 buildE`、`不写 PRD`、负控载重句等）用的是**脚本内硬编码的字面锚点**（`CANON_RULINGS` / `NEG_CONTROL_ANCHORS` / `CONVENTIONS_ANCHORS` / `SKILL_VERSIONS`）。改这些句子必须同步改脚本——这是有意的取舍：口径变动必须显形于 diff，代价是维护成本真实存在。

`POSITIVE_CLAIM`（口径反转）仍是措辞枚举：换一种说法仍可能逃过一次，兜底靠上面的锚点。新发现逃逸时，正确做法是把它补成 `run-negative.py` 里的一条变异并修规则，而不是加宽正则。

## 文件

```
CONVENTIONS.md              命名 / 通信 / 写权 / 验证语义 / pane 归属的唯一来源
CHANGELOG.md                版本变更记录
pvb-planM/SKILL.md          规划设计部门经理
pvb-planE/SKILL.md          规划工程师（子代理）
pvb-buildM/SKILL.md         构建实现部门经理
pvb-buildE/SKILL.md         构建工程师（子代理）
pvb-verifyM/SKILL.md        验收发布部门经理
pvb-verifyE/SKILL.md        验证工程师（子代理）
pvb-deployE/SKILL.md        部署工程师（子代理，跑 CI/CD、提 PR）
pvb-analysisM/SKILL.md      调研分析部门经理
pvb-analysisE/SKILL.md      调研与分析工程师（子代理）
scripts/check-suite.py         结构机检（S1–S22）
scripts/run-negative.py        负控回归（77 组，证明机检抓得住错误）
scripts/harness_matrix.py      四 harness 矩阵（机器单一来源）
scripts/gen-harness-agents.py  子代理定义生成物写盘/漂移校验
scripts/pre-commit             提交前钩子（装到 .git/hooks/pre-commit）
harness/<name>.md              四家 harness 的技能/子代理差异实测
harness/agents/<name>/         claude/pi/opencode 子代理定义生成物
```

## 与 pab 的关系

`/home/pxy/skills/pab` 是同一作者的 5 角色套件（planM / productEngineer / buildM / developer / reviewer），带工单落 GitLab issue、touches 冲突机检、progress 台账。
PVB 是更窄的一套：**只做 P&V / Builder 两块分权与 spec 验证闭环，不绑定 issue 平台**。技能名带套件前缀（`pab-planM` / `pvb-planM`），装在一起不冲突；但 pane 名是 `<项目名>-<角色>`，同一项目里两套都用同一角色名（`planM`、`buildM`）时，`herdr pane list` 上无法区分谁是谁 —— 一个项目只用一套。
