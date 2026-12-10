# PBV —— 四部门 AI 开发技能套件

四个经理常驻 pane，五个子代理无 pane。每项权力归一个部门，谁都不能自己判自己。

## 组织

| 部门 | 经理（常驻 pane） | 子代理（无 pane） |
|---|---|---|
| planDpt 规划设计 | `pbv-planM` | `pbv-planE` |
| buildDpt 构建实现 | `pbv-buildM` | `pbv-buildE` |
| verifyDpt 验收发布 | `pbv-verifyM` | `pbv-verifyE` · `pbv-deployE` |
| analysisDpt 调研分析 | `pbv-analysisM` | `pbv-analysisE` |

四权分立（一部门一权，不跨部门兼权）：实现与 commit 权（buildDpt）≠ 验证权（verifyDpt）≠ 推送与合流权（planDpt）≠ 调研与审计权（analysisDpt）。
具体落点：`git commit` 由 buildE 落、buildM 核对；票分支推送、main 的 merge 与 push 只归 planM；testcase / CI / CD 与 PR 提交归 verifyDpt（verifyE 判 PASS、deployE 跑流水线并提 PR）；发布与回滚不属任何角色，只出清单交用户裁定。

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
- 技能名带套件前缀（`pbv-planM`），pane 名带项目前缀（`myproj-planM`），两者不同。

## 装到本机（软链，不拷贝）

```bash
SKILLS="pbv-planM pbv-planE pbv-buildM pbv-buildE pbv-verifyM pbv-verifyE pbv-deployE pbv-analysisM pbv-analysisE"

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

pi 不需要单独落点：pi 同时扫 `~/.agents/skills/` 与 `~/.pi/agent/skills/`，两处同名会重复登记（name collision），只走 `~/.agents/skills/`。
codex 的 `~/.codex/skills` 与 `~/.agents/skills` 同扫，注意不要在两处各放一份实体。

引用而不 vendored 的外部技能（`grill-with-docs` / `grilling` / `to-spec` / `to-tickets` / `implement-spec` / `implement` / `tdd` / `code-review` / `pr`）须另装；其中 `pr` 目前多数环境未安装，缺失时按 `[SKILL_UNAVAILABLE]` 口径改用直读其 `SKILL.md`。**引用它们时务必删除其 frontmatter 的 `disable-model-invocation` 字段**——该字段让技能只能人工 `/` 调起，子代理派生时调不到，工作流会静默退化成 agent 自己猜；本仓出现该字段即被 S19 判 FAIL。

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
python3 scripts/check-suite.py            # S1–S20
python3 scripts/check-suite.py --strict   # 警告也算失败，用于 CI
python3 scripts/run-negative.py           # 负控回归：70 组变异必须全部让机检变红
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
pbv-planM/SKILL.md          规划设计部门经理
pbv-planE/SKILL.md          规划工程师（子代理）
pbv-buildM/SKILL.md         构建实现部门经理
pbv-buildE/SKILL.md         构建工程师（子代理）
pbv-verifyM/SKILL.md        验收发布部门经理
pbv-verifyE/SKILL.md        验证工程师（子代理）
pbv-deployE/SKILL.md        部署工程师（子代理，跑 CI/CD、提 PR）
pbv-analysisM/SKILL.md      调研分析部门经理
pbv-analysisE/SKILL.md      调研与分析工程师（子代理）
scripts/check-suite.py      结构机检（S1–S20）
scripts/run-negative.py     负控回归（证明机检抓得住错误）
scripts/pre-commit          提交前钩子（装到 .git/hooks/pre-commit）
```

## 与 pab 的关系

`/home/pxy/skills/pab` 是同一作者的 5 角色套件（planM / productEngineer / buildM / developer / reviewer），带工单落 GitLab issue、touches 冲突机检、progress 台账。
PBV 是更窄的一套：**只做四部门分权与 spec 验证闭环，不绑定 issue 平台**。技能名带套件前缀（`pab-planM` / `pbv-planM`），装在一起不冲突；但 pane 名是 `<项目名>-<角色>`，同一项目里两套都用同一角色名（`planM`、`buildM`）时，`herdr pane list` 上无法区分谁是谁 —— 一个项目只用一套。
