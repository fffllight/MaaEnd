# tavern 云网页版维护记录

基线为 `v3.7.0-beta.1`（`af810914e413b5b8de9468b2872f63cd86cd8057`）。[原始问题单](../PROBLEMS.md)按原文归档，以下补充 2026-12-20 的复核结论。编号 #6 至 #9 依次对应原单中未编号的进世界、拜访、空闲和视口问题。所有游戏内行为均**待实测验证**。

## #1 至 #5 的定位

以 `/tmp/mxu_daily_run1.log` 的结果、`/tmp/mxu_daily_*.png` 和当天 `maafw.bak.2026.12.20-06.55.49.706.log.gz`、`maafw.log` 为主。按 runner 进程 `2255270` 和 `context_id` 关联 `Node.Recognition.Succeeded`、`Node.NextList.Failed` 和 `Node.PipelineNode.Failed`，排除 agent 重复转发。`recognition_timeout` 的 `name` 在这五处都是等待后继的节点，五个节点本身均已命中。`on_error/` 的 8 张图只有信用商店和奖励画面，不能用来校准这五项。

前四项截图右下角的延迟浮层与图标或按钮边缘相交。凌晨续跑和 06:44 轮分数接近，浮层和压缩各自的影响尚未分离。以下坐标均按 1280×720，分数取自框架日志。未改通用 PC 资源。

| 任务和证据 | 云端改动与验收点 |
| --- | --- |
| #1 GiftOperator，06:46:18。`__ScenePrivateMapUnknownEnterWorldDijiang0Try1` 锚点得分 0.977076。`__ScenePrivateMapTeleportConfirmWithSwipeAnchorClear` 后继识别中的 `__TeleportButton` 连续 21 次只有约 0.858，原阈值 0.9。 | 保留锚点和原传送匹配。仅在原匹配失败时，要求 `__TeleportMapAny` 并在 `[1200,638,46,46]` 内匹配两张确认图标，阈值 0.70。与 #3 共用，实测检查是否抵达舰桥及正常清锚。 |
| #2 DeliveryJobs，06:51:09。`DeliveryJobsInCargoPackGoods` 已读出「货物装箱」，0.959244。`DeliveryJobsSelectTypeOfGoodsToPackNextStep` 的黄色背景已命中，稳定态对号 31 次约 0.868 至 0.880，低于 0.9。 | 保留原确认按钮和装箱标题，补充要求黄色背景及 `[1200,640,46,46]` 内的稳定态对号，阈值 0.85。检查是否进入装箱数量页。 |
| #3 TrialOfSwordmancy，06:55:48。`TrialOfSwordmancyQuickTeleportSelect` 已点前往传送，`TrialOfSwordmancyQuickTeleport` 的最终传送图标 30 次约 0.712。 | #1 和 #3 的目标框都是 `[1210,648,26,26]`，0.70 回退只搜目标周围各 10 像素。`RepeatUntilNotFoundAction` 同步使用新识别条件。需确认灰色按钮是否可点、浮层是否截获点击及是否实际抵达藏剑谷。 |
| #4 AutoEcoFarm，07:02:00 和 07:02:24。`__ScenePrivateMapAnyEnterMapOverview` 已确认地图。非帝江号分支 `__ScenePrivateMapOtherAreaEnterMapOverview` 两模板约 0.783 和 0.794，42 次均未通过 0.9。 | 保留 `green_mask`，缩到覆盖两候选框的 `[1010,626,250,72]`，阈值 0.77。检查地区总览、祀的画、农场和牧场，并留意其他调用同一地图分支的任务。 |
| #5 ResourceRecycleStation，07:03:26。`ResourceRecycleClickReminderWuling` 读出「事务提醒」0.999939，框 `[39,50,58,19]`。`ResourceRecycleClickCollectPromptWuling` 连续 21 次无文字。末帧和 `/tmp/mxu_after_r1.png` 都未展开面板。 | 12-20 两次落点 `(51,55)`、`(52,59)`，12-19 旧版成功落点 `(61,63)`。保留原 OCR，只把点击收在 `[61,56,14,9]`。落点与失败的因果关系未证实，转场吞点击也可能。复测需留存点击前后帧，确认采集提示出现，不盲点第二次。 |

## #6 进世界空转

`/tmp/mxu_daily_run2.log` 对应的进程 `2256543` 中，Context 3 和 5 各执行一次 `SceneAnyEnterWorld`，随后分别成功执行 100 次和 84 次 `__ScenePrivateAnyExit`。首个上下文来自背包整理，第二个来自帝江号奖励。`[JumpBack]` 回到候选列表，给入口加 `max_hit` 无法统计每次 Esc。`/tmp/mxu_r2_stuck.png` 仍为地图。

06:44 轮单个上下文最多执行 4 次 Esc。云端将 `__ScenePrivateAnyExit.max_hit` 从 100 收到 6，给正常路径保留两次余量。优先保留大世界、菜单、加载、弹窗等原有识别，耗尽后跳过 Esc。若仍无候选，沿用 `SceneAnyEnterWorld` 的 20000 ms 识别超时并向上报告失败。不会再盲按返回或把未知状态当成功。限制仅覆盖同一上下文的 Esc，跨子任务和其他 `JumpBack` 分支没有整轮墙钟上限。复测应统计实际 Esc 动作数、退出原因及正常路径是否提前失败。

## #7 访客收尾

12-19 和 12-20 的卡住轮均以 `VisitFriendsQuickVisitUnavailable` 的 `StopTask` 结束，12-20 时间为 04:14:42。06:49 次数已满的正常轮走 `VisitFriendsFull` 和 `VisitFriendsFakeTrue`，后者还被中间子流程复用。因此只接管前一个异常出口，保留原 `VisitFriendsQuickVisitNextEnable` 的动态启用逻辑。

- 参照 `/tmp/mxu_after_click*.png`，同时满足 `VisitFriendsEnterShipSuccess` 和交互区「结束拜访」才长按 F。1000 ms 是待实测的初值。
- `/tmp/mxu_after_f.png` 同时有「结束拜访」和「返回帝江号」。先点前者，优先识别确认框，仍显示后者时才点击后者一次。
- `/tmp/mxu_after_ret5.png` 中的「是否结束本次拜访并返回帝江号」与 `YellowConfirmButtonType1` 必须同时出现，按识别框确认。加载后以 `InDijiangWorld` 作为 `StopTask` 前提，参照 `/tmp/mxu_after_confirm.png`。缺提示、缺弹窗或无法确认回舰将按节点超时失败。新增 OCR 只针对现场简中画面。
- 复测需覆盖有剩余次数、次数已满两种入口，并确认下一任务不在访客模式。原快速拜访节点的提示文字可能先于实际回舰出现，验收以 `__VisitFriendsCloudReturned` 为准。

## 打包和隔离检查

源码为 [CyanCloudWeb.json](../assets/resource_cloud_web/pipeline/CyanCloudWeb.json)。`tools/merge_pipeline.py` 会忽略名为 `nodes.json` 的源码并清理输入目录，只对临时副本执行。发布包的 `resource_cloud_web/pipeline/nodes.json` 必须保留上游原有节点。当前原有 38 项完全保留，加 13 项覆盖或新增，合计 51 项。

以下从仓库根目录执行，合并脚本依赖项目锁定的 `json5`。`HOME` 只对检查进程重定向，不复制线上配置、数据或浏览器目录。

```bash
set -eu
work=$(mktemp -d)
mkdir -p "$work/stage" "$work/maaend/data/debug"
cp -a assets/resource_cloud_web "$work/stage/"
python3 tools/merge_pipeline.py "$work/stage"
cp -a "$HOME"/maaend/{interface.json,agent,maafw,bin,resource,resource_cloud,tasks,locales} "$work/maaend/"
cp -a "$work/stage/resource_cloud_web" "$work/maaend/"
cp "$HOME/.local/share/alma/workspaces/default/maaend-runner.py" "$work/"
python_bin="$HOME/.venvs/maaend/bin/python"
(cd "$work" && HOME="$work" "$python_bin" -B maaend-runner.py --check-agents)
```

只核对三层资源为 `ok`、两个 agent 均连接存活且有注册项。此检查不会验证游戏内识别、点击或计时。外部脚本仅有[改动草案](./cyan-runner-draft.md)。升级后可直接查阅[版本日历原文](./版本日历-抓取方式.md)，若需要安装目录副本，可在升级脚本发布成功后从此分支的 `docs/` 复制该文件。未改升级通道。

## 2026-12-20 第一版复测和第二版修订

`/tmp/mxu_fix_run1.log` 的 12 项从 **7 成功 / 5 失败** 变为 **8 成功 / 4 失败**。`AutoEcoFarmTask` 转为 `completed`，帝江号奖励、拜访好友、信用商店、出售商品、自动囤货、每日奖励、环境监测仍成功。单个上下文最多执行 3 次 `__ScenePrivateAnyExit`，未重现长时间空转。下述成绩属于第一版，第二版只做隔离检查和静帧回放。

在 `/tmp/maaend-test-home/maaend/data/debug/` 的 `maafw.log` 和轮转归档中按 `Px2262142` 筛选，归档没有本轮事件。按 `context_id` 关联 `Node.Recognition`、`Node.Action`、`Node.NextList`、`Node.PipelineNode.Failed` 与顶层 `task end`，只计 `EventDispatcher` 原事件。动作失败读 `node_details.name`，等待超时回查实际轮询的后继。导航另对照 `cpp-algo/debug/maafw.log`。本轮 `on_error/` 只有信用商店和奖励画面，下文末帧取自 `/tmp/mxu_fix_*.png`。

### #1 和 #3 已传送，导航转向请求被拒

- **GiftOperator**（上下文 12 → 1）。08:14:02 传送对号 0.858018，`__ScenePrivateMapTeleportSuccess` 0.958120，随后 `GiftOperatorInDijiang0` 通过舰桥位置断言。`GiftOperatorShiftToRun` 后的 `GiftOperatorMove` 是 `DirectHit` 加 `MapNavigateAction`，先在 `OMVBase01` 寻路至 `(182.52,180.5)`，再走到 `(182.52,173.4)`。定位从 `(160.05,192.09)` 0.852950 变为 `(209.04,198.83)` 0.842977。runner 报 66 次不支持相对移动，08:15:30 以 `dynamic_recovery_timeout` 退出。`01_GiftOperator` 中角色贴着舰内黑墙，后继 `GiftOperatorClickContact` 的「干员联络台」OCR 尚未执行，无该项分数。
- **TrialOfSwordmancy**（上下文 147 → 146）。`TrialOfSwordmancyQuickTeleportSelect` 0.925677，`TrialOfSwordmancyQuickTeleport` 回退 0.712039，加载后 `TrialOfSwordmancyQuickTeleportDone` 的菜单图标 0.893150。`TrialOfSwordmancyGotoTrialArena1` 同样直接运行 `MapNavigateAction`，目标为 `Wuling_Base` 的 `(1959.105,2847.767)`。跟踪从 `(1930.14,2871.91)` 0.690323 到 `(1935.47,2871.91)` 0.676516。4 次相对移动不受支持，脱困后定位恢复，08:24:13 仍以 `offroute_wedge_timeout` 退出，失败上报 `TrialOfSwordmancyMain`。`08_TrialOfSwordmancy` 中仍在传送设施前，显示「休整」「仓储管理」「提交醚质」。未执行 `TrialOfSwordmancyGotoTrialArena2` 和 `TrialOfSwordmancyTrialTrigger`。

两次 cpp-algo 都记录 `controller_type=browser`、`backend=win32` 和 `Steering command rejected by the input backend`。现有位置、方向和导航日志足以定位到输入分派，缺少把问题归于 DPR、起点、浮层或 OCR 的证据。[后端分派](../agent/cpp-algo/source/MapNavigator/Backend/backend.cpp)读取 [PI_CONTROLLER 的 name](../agent/cpp-algo/source/MapNavigator/Backend/CloudWeb/cloud_web_input_backend.cpp)，这两个节点的动作参数无法设置进程环境。外部 runner 的 `--controller-name` 选择资源，`build_env()` 继承环境但未主动设置 `PI_CONTROLLER`。因此保留两条路线与原失败出口。

**下一轮启动条件**为仅给此次 runner 进程传入 `PI_CONTROLLER='{"name":"CloudWeb","type":"Win32"}'`，字段取自这版 `interface.json` 的 CloudWeb 项。下面是对上文隔离检查命令的替换，未修改外部 runner 或持久环境。

```bash
(cd "$work" && HOME="$work" PI_CONTROLLER='{"name":"CloudWeb","type":"Win32"}' "$python_bin" -B maaend-runner.py --check-agents)
```

`--check-agents` 本身不会选择导航后端。另用临时 `CustomController` 回放两张末帧，仅发 `HEADING` 探针，截获首批命令后停止。帝江号对照组为 `win32` 和 `RelativeMove(133,0)`，传入环境后两图均为 `cloud_web`、`TouchMove(contact=4)`，未发 `RelativeMove`。这只验证代理分派。[CloudShell 的 InputBridge](../CloudShell/src/InputBridge.cpp)负责把侧键移动换成相对位移，直连 BrowserController 能否等效转发尚未验证。复测要同时看后端、镜头角度与坐标是否沿路变化，并确认联络台和演武台交互。若只见触点而镜头不动，应检查浏览器输入桥接，不能靠调低传送阈值解决。

### #2 满载后下一步

上下文 61，08:18:50 装箱页对号 0.867916 已点。`DeliveryJobsCargoFillToMax` 用 `TemplateMatch` 在 `[1141,156,78,89]` 搜 `DeliveryJobs/CargoFillToMax.png`，阈值 0.8，过渡帧 0.316612 后以 0.988348 命中并点击 `(1196,185)`。`05_DeliveryJobs` 已显示 9000/9000。08:19:11 的超时来自 `DeliveryJobsFillToMaxNextStep`，30 次轮询中首次背景未就绪，后 29 次背景通过，稳定态对号 0.867489 至 0.867490、悬停态约 0.813702，均低于 0.9。组合识别短路，实测没有满载校验分数。

第二版将第一版按钮识别提取为 `__DeliveryJobsCloudNextButton`。原按钮优先，回退仍要求 `YellowButtonBackground` 和 `[1200,640,46,46]` 内 0.85 的稳定态对号。首屏保留 `DeliveryJobsInCargoPackGoods`，满载页保留 `DeliveryJobsCheckCargoFilledToMax`（0.9）。不重复装满，不跳过满载校验。离线用 runner 保存的原始通道顺序回放 `05_DeliveryJobs`，对号 0.867489，满载模板 0.972572，命中下一步。上一轮装箱首屏对号 0.868016、满载模板 0.482932，仅首屏分支通过。建标面板也未触发满载分支。待确认实际进入调度申请或报价页。

### #4 和 #5 地区总览的识别与点击

| 任务和上下文 | `__ScenePrivateMapOtherAreaEnterMapOverview` 两模板 | 点击 | `__ScenePrivateMapAnyEnterMapOverviewSuccess` |
| --- | --- | --- | --- |
| AutoEcoFarm 196 | 0.807881 / 0.784642 | `(1169,650)` | 0.992754 |
| AutoEcoFarm 204 | 0.793789 / 0.782666 | `(1152,646)` | 0.992714 |
| ResourceRecycleStation 231 | 0.806014 / 0.784458 | `(1030,660)` | 21 次均为 0.452904 / 0.486013 |

农场两次各点一次即确认总览，任务内没有 `Node.PipelineNode.Failed`。总览候选未命中和两次 `Node.NextList.Failed` 需要区分。后者发生在选武陵城、祀的画之后，`map02_lv002` 和 `map02_lv010` 的到图确认各轮询一次便恢复。08:33:21 `AutoEcoFarmTask` 完成，`11_AutoEcoFarm` 末帧仍为武陵侧地图。保持 #4 原 `green_mask`、ROI 和 0.77，不放宽总览成功条件。

回收任务先回世界，08:33:39 `ResourceRecycleClickReminderWuling` 只识别出「探索」0.999666，未点提醒，转入 `SceneEnterMapWulingQingboStockade`。`__ScenePrivateMapAnyEnterMapOverview` 已确认地图，08:33:49 入口框 `[1025,640,195,39]` 包含按钮左侧地图。点击后 `12_ResourceRecycleStation` 显示武陵藏剑谷「标记1」「取消」「创建」，08:34:13 等待总览超时。起点和上一轮不同，不能据此判断提醒点击失效。

第二版只把共享入口点击收至 `[1152,646,18,12]`，包含农场两个成功落点，避开 `(1030,660)` 和右下浮层。`11_AutoEcoFarm` 静帧回放得 0.807999，模拟点击在框内，建标面板不命中入口。落点与建标的因果关系待实测。保留 #5 第一版提醒框 `[61,56,14,9]`，本轮没有新的提醒点击证据。复测需覆盖从武陵与其他地区起步、农牧场两次总览、进入清波寨、展开事务提醒和出现采集提示，保留点击前后帧。

### 第二版隔离验证

仓库基础节点是分文件源码，`nodes.json` 取测试包生成物。单独复制运行时与三层资源到临时家目录，保留 `resource` 和 `resource_cloud`，仅在副本里重建 `resource_cloud_web/pipeline/nodes.json`。先用第一版 13 项确认上游 38 项加覆盖恰好等于测试包的 51 项，再按 `tools/merge_pipeline.py` 的字典更新顺序让第二版 15 项覆盖上游，得到 **53 项**。跨资源层的部分字段由框架继承。

- `CyanCloudWeb.json` 严格解析并检查重复键。`tools/validate_schema.py` 通过云网页源码和合并包检查。额外检查完整基础包时单进程超时，改用同一 schema 和仓库校验器分批验证 7409 个基础节点，0 错误。按框架加载后的实际定义检查 32 个节点，37 个引用与 13 个模板均存在。
- 在临时 `HOME` 下执行 `maaend-runner.py --check-agents`，默认环境及指定 `PI_CONTROLLER` 两次均返回 0。三层资源均 `ok`，两个代理均 `connect=True alive=True`。go-service 注册 107 个动作、52 个识别器，cpp-algo 注册 3 个动作、11 个识别器。
- 隔离控制器仅返回存档截图并记录模拟点击，截断被测节点的 `next`。以本轮 12 张末帧和上一轮装箱首屏交叉检查三个节点，39 组断言通过。装箱首屏、满载下一步、总览入口各只在对应的一张图上触发。未连接浏览器，未执行日常或采集。

## 2026-12-20 第二版复测和第三版修订

第二版 `9fb8ce4` 带 `PI_CONTROLLER='{"name":"CloudWeb","type":"Win32"}'` 实测 **8 成功 / 4 失败**。`VisitFriends`、`CreditShoppingN2`、`SellProduct`、`AutoStockpile`、`DailyRewards`、`EnvironmentMonitoring`、`AutoEcoFarm` 继续成功，`ResourceRecycleStation` 转成功，`DijiangRewards` 回归。`GiftOperator` 更早中断，`DeliveryJobs` 已通过满载下一步，`TrialOfSwordmancy` 仍在第一段导航失败。第三版只有离线验证。

依据 `/tmp/mxu_v2_run1.log`、`/tmp/mxu_v2_*.png` 和测试副本 `data/debug/`。在 `maafw.log` 中按 `Px2268129`、`context_id` 对齐 `Node.Recognition.Succeeded/Failed`、`Node.Action`、`Node.NextList.Failed`、`Node.PipelineNode.Failed` 和 `task end`，节点只计 `EventDispatcher` 原事件。控制器回调按 `ctrl_id` 去重，导航对照 `cpp-algo/debug/maafw.log` 的 `Px2268162`。轮转包未命中两轮 runner PID，当前主日志也没有第一版 `Px2262142`。第一版对照取自 `/tmp/mxu_fix_run1.log`、`/tmp/mxu_fix_*.png` 和上节已记录的节点链。两轮 `state0` 都是标题页，本轮 `on_error` 只有信用商店和奖励图。

### #1 赠礼与帝江号奖励共用的普通传送确认

**赠礼**由 `GiftOperatorMain`（上下文 1）调用 `StashBackpackSubTask`（2）。整理背包要求进入帝江号仓库，`SceneEnterMenuBackpackWithDepot` 经 `SceneEnterWorldDijiang` 登录回世界。09:50:18 舰内 `ControlNexusButton` 仅 0.493039，阈值 0.8。09:50:26 初次找传送点时 `InMapDijiang` 读到「武陵 /藏剑谷」0.913466，随后正确切换到帝江号地图。09:50:53.996 子任务 `recognition_timeout`，09:50:54.001 外层 `GiftOperatorMain` 报 `action_failed`。本轮还没执行 `GiftOperatorEntry` 和 `GiftOperatorMove`。

**帝江号奖励**（上下文 9）继承了上一个任务的地图详情页。`DijiangRewards` 先试 `ControlNexus`，`InControlNexus` 只有 0.271969。`SceneEnterMenuDijiangControlNexus` 随后尝试 `__ScenePrivateWorldEnterMenuControlNexus`，按钮只有 0.423250。`SceneEnterWorldDijiang` 的子任务（10）两次 Esc 回世界后按钮仍只有 0.496859，09:51:27 再开图读到「武陵 /藏剑谷」0.913679，因此又走地图回舰，09:51:55.145 超时。第一版赠礼通过带清锚的传送后留在舰内黑墙旁，`fix_01` 回放菜单按钮 0.923185，`fix_02` 中枢画面 0.956509。两轮奖励任务接手的画面不同，菜单优先级一直有效。

| `__ScenePrivateMapDijiangEnterTeleport` 命中 | 传送点得分和点击 | `__ScenePrivateMapTeleportConfirm` 首帧 / 后 20 帧 |
| --- | --- | --- |
| Gift 09:50:32.689 | 0.782711，`(831,359)` | 0.438986 / 0.858138 |
| Rewards 09:51:33.829 | 0.782707，`(822,361)` | 0.414175 / 0.858000 |

两次选点动作均成功。两张末帧均有「协议传送点」详情和「传送」，延迟浮层与右下图标相交。各 21 轮后继检查都未进入选点列表、建标关闭或确认。稳定帧 `__TeleportMapAny` 0.980308，`__TeleportButton` 已在原 ROI 内找到 `[1210,648,26,26]`，未过 0.9。第二版只给 `__ScenePrivateMapTeleportConfirmWithSwipeAnchorClear` 和试剑快捷传送接了回退，背包和回舰在此走的是普通确认。

第三版只覆盖普通确认的识别。基础包有 119 个节点直接把它列为后继，因此先保留 `TeleportButton`，原匹配失败时才要求 `__CloudWebTeleportButton` 和左上 `[0,0,350,65]` 的「帝江号」同时命中，返回按钮框。面板展开后 `InMapDijiang` 的 `InMapAny` 已不能通过，标题仍可读。保留选点、原等待、点击、加载和 `__ScenePrivateMapTeleportSuccess`。回归时分别从武陵、舰内世界、已开中枢进入。前者应确认回舰再开菜单，舰内应直接走 `__ScenePrivateWorldEnterMenuControlNexus`，已开中枢应直接命中 `ControlNexus`。另验赠礼能否走到联络台，#3 的输入问题也可能影响 `GiftOperatorMove`。

### #2 调度申请已识别，等待快速转交判断超时

上下文 37，09:54:21 `DeliveryJobsFillToMaxNextStep` 的对号 0.867575、满载 0.972576，点击 `(1224,652)`。`DeliveryJobsCargoBid` 0.953187，09:54:24 `DeliveryJobsInCargoRedistributionBid` 已读到「//地区建设 /仓储节点 /调度申请」0.956098。末帧左侧货箱 9000，右侧报价列表，下方有「快速转交」「开始运送」。后继 `DeliveryJobsOngoingDelivery` 未发现待运送提示，锚点 `DeliveryJobsRedistributionBidAction` 实际指向 `DeliveryJobsDecideQuickTransfer`。20 轮都找到黄色背景（左上 `(1051,641)`，宽 205 或 206，高 43），`__YellowConfigmButtonType1Icon` 稳定态 0.707140 至 0.707437，悬停态 0.715432 至 0.715663，低于 0.9，组合识别短路。09:54:46.367 报 `recognition_timeout`。

同期 `DeliveryJobsOngoingDelivery` 的 OCR 候选 20 次读出「开始运送」，0.999877 至 0.999910。第三版只改 `DeliveryJobsDecideQuickTransfer`，优先原 `YellowConfirmButtonType1`，回退要求黄色背景和 `[1100,638,120,46]` 内完整的 `^开始运送$`。两路都要重新验证调度申请标题。保留 200 ms 稳定等待、快速转交优先和原接单条件。该判断本身不点击。新增 OCR 均限现场简中。下一轮检查白色快速转交、后续提示及奖励。缺白按钮时仍须通过 `DeliveryJobsRedistributionBidNextStep` 的原图标校验，若同样受遮挡仍可能超时，未放宽实际接单动作。

### #3 BrowserController 收到转向请求后返回失败

上下文 129 → 128。09:59:32 `TrialOfSwordmancyQuickTeleport` 0.712027，09:59:34 `TrialOfSwordmancyQuickTeleportDone` 菜单图标 0.952802。`TrialOfSwordmancyGotoTrialArena1` 为 `DirectHit`，没有模板分数。`MapNavigateAction` 向 `Wuling_Base` 的 `(1959.105,2847.767)` 寻路。末帧仍在传送设施前，可见「休整」「仓储管理」「提交醚质」。未进入第二段。

- 09:59:34.674 `controller_type=browser`、`backend=cloud_web`，09:59:35.947 `uses_touch_backend=false`。[UsesTouchBackend](../agent/cpp-algo/source/MapNavigator/Backend/backend.cpp) 只对 `BackendKind::Adb` 返回真。CloudWeb 复用桌面按键，通过 `SendViewDeltaSync` 单独分派视角位移。09:59:47.925 的 `Navigation route runner selected. backend=orchestrated` 是 [navi_controller.cpp](../agent/cpp-algo/source/MapNavigator/navi_controller.cpp) 在 `RunNavigator` 前固定打印的执行器名称，沿用已选的输入后端。
- [SendCloudWebViewDeltaSync](../agent/cpp-algo/source/MapNavigator/Backend/CloudWeb/cloud_web_input_backend.cpp) 先打印 `SendRelativeMoveNative`，实际调用 `MaaControllerPostTouchMove`。以 `(640,360)` 为中心，单步限 ±42，未按下的 `contact=4`、`pressure=0` 表示相对转向。首步 `MaaControllerWait` 失败即返回，余量未发。第二版没有 `MaaControllerPostRelativeMove`。第一版 runner 的 `Relative move is not supported` 分属赠礼 66 次、试剑 4 次，第二版赠礼还未导航，不能按两轮拒绝总数判断改善。
- 下表对应 `cpp-algo/debug/maafw.log` 中 `motion_controller.cpp:81` 的全部 6 条 `Steering command rejected by the input backend`。主日志可逐次看到 `handle_controller_post_touch_move` 和 `Controller.Action.Failed`，`action=touch_move`、`type=browser`、`mode=Endpoint`、`input_method=1`。每个 ID 有两份失败回调。`MapLocator` 的 `Global Rejected` 属于定位搜索，未计入转向。

| 拒绝时间 | `ctrl_id` | 请求单位 | 首步坐标 | 结果 |
| --- | --- | --- | --- | --- |
| 09:59:49.065 | 100000630 | +79 | `(682,360)` | Failed |
| 09:59:50.918 | 100000634 | -83 | `(598,360)` | Failed |
| 09:59:51.854 | 100000636 | -83 | `(598,360)` | Failed |
| 09:59:52.858 | 100000638 | -83 | `(598,360)` | Failed |
| 09:59:53.801 | 100000640 | -83 | `(598,360)` | Failed |
| 09:59:54.780 | 100000642 | -83 | `(598,360)` | Failed |

9 次 `Tracking Success` 的 `cam_rot` 只在 90.817800° 至 91.025457° 间波动，未观察到命令要求的约 10° 转向。位置从 `(1930.15,2871.91)` 0.701538 到 `(1935.50,2871.91)` 0.674410。09:59:56.649 尝试搬离阻挡装置，恢复定位后 10:00:05.355 `Navigate → Failed`，`reason=offroute_wedge_timeout`、`yaw_error=-82.467732`、`stalled_ms=13502`。`Node.PipelineNode.Failed` 的 `name` 是 `TrialOfSwordmancyQuickTeleportDone`，`node_details.name` 是 `TrialOfSwordmancyGotoTrialArena1`，外层 `TrialOfSwordmancyMain` 以 `action_failed` 结束。

**离线传输探针**使用 runner 同一 Python 环境的 `BrowserController`，仅连接回环地址随机高端口的临时模拟 CDP 服务。返回模拟目标、可见视口、比例 1 和 1280×720 空白 PNG，记录每次调用期间收到的 CDP 方法。无真实 Chrome 或游戏。两种模式分别建连接，`post_touch_move(x,360,4,0)` 前不发按下。

| 输入模式 | `x=682` / `x=598` | 0 号未按下移动 | 普通点击 |
| --- | --- | --- | --- |
| Mouse 1（runner 默认） | 均失败，各 0 条报文 | 成功，1 条 `Input.dispatchMouseEvent` | 成功，鼠标按下及释放各 1 条 |
| Touch 2 | 均失败，各 0 条报文 | 成功，1 条 `Input.dispatchMouseEvent` | 成功，`Input.dispatchTouchEvent` 开始及结束各 1 条 |

实测能证明请求到达控制器且转向失败。探针复现了在发出 CDP 事件前返回失败，不能据此判断游戏能否消费真正发出的触摸事件。直接改 Touch 模式没有解决这个调用。0 号移动只发送绝对坐标，不能证明连续同向位移有效。

**桥接草案，未改 runner 和 cpp-algo**。在 runner 创建 `BrowserController` 处为 CloudWeb 单独接入输入适配器，普通动作原样转发。参照 [InputBridge.cpp](../CloudShell/src/InputBridge.cpp) 的 `onRelativeMove` 和 [cloud_policy.js](../CloudShell/scripts/cloud_policy.js)，只把未按下的 4 号移动解为中心偏移。先确保页面端能按视口及串流比例处理 `movementX/Y`，逐步登记 `__maaShellExpect` 并串行派发中心 `mouseMoved`，任一步失败须返回失败。cpp-algo 可在 `SendCloudWebViewDeltaSync` 记录每步 ID、等待结果及未发余量，在 `backend.cpp` 区分直连浏览器与已提供外壳桥接的控制器。保留导航路径与失败出口。后续先验证相同方向连续两步、反向一步的报文和静止约 400 ms 后的 `cam_rot` 符号与幅度，再核实偏航收敛、通过第一段、演武台交互及赠礼联络台。

### #4 至 #6 回归与第三版隔离检查

第二版农场总览落点 `(1159,649)`、`(1165,657)`，成功分数 0.992740、0.992754。回收总览落点 `(1163,649)`、`(1163,656)`，成功分数 0.992739、0.992740。事务提醒点击 `(74,59)` 后「采集提示」0.999954。单上下文最多执行 3 次 `__ScenePrivateAnyExit`。第三版保留总览框 `[1152,646,18,12]`、提醒框 `[61,56,14,9]`、装箱与满载回退和 Esc 限制。

另建 `/tmp` 目录，从测试包复制运行时及三层资源，复制 runner，重定向 `HOME`。`tools/merge_pipeline.py` 仅处理暂存的云网页源码。严格 JSON 解析拒绝重复键和非有限常量，合并包等于第二版 53 项原样加 2 项，共 55 项。仓库 `tools/validate_schema.py` 校验 `resource_cloud_web` 源码和合并包、`resource_cloud`、接口均通过。用同一基础校验器每 50 项分批检查 7409 个基础节点，0 错误。按实际加载定义检查 60 个节点、110 对节点引用、19 个模板，均存在。Prettier 整文件检查提示第二版已有的字段排序差异，逐段对比确认新增两段格式不变，未重排旧节点。

`maaend-runner.py --check-agents` 两次输出如下，三列资源依次为 `resource`、`resource_cloud`、`resource_cloud_web`。两次均有动态缓冲区上限提示，未影响连接。

| `PI_CONTROLLER` | 返回码 | 三层资源 | go-service | cpp-algo |
| --- | --- | --- | --- | --- |
| 未设置 | 0 | `ok / ok / ok` | `pid=2269791 connect=True alive=True actions=107 recos=52` | `pid=2269806 connect=True alive=True actions=3 recos=11` |
| `{"name":"CloudWeb","type":"Win32"}` | 0 | `ok / ok / ok` | `pid=2269828 connect=True alive=True actions=107 recos=52` | `pid=2269844 connect=True alive=True actions=3 recos=11` |

**静帧断言 65/65 通过**。使用 runner 保存时的原始通道顺序，读取 `RecognitionDetail.hit` 和目标框。`v2`、`fix`、`daily` 对应 `/tmp/mxu_` 后的文件名前缀。以下「普通确认」指 `__ScenePrivateMapTeleportConfirm`，「转交判断」指 `DeliveryJobsDecideQuickTransfer`。模拟动作仅记录坐标，在点击节点截断 `next`，两条配送候选均启用。

| 输入 | 断言和实际结果 | 通过 |
| --- | --- | --- |
| `v2_01`、`v2_02` | 普通确认均命中 `[1210,648,26,26]`，标题均 0.985304，转交判断均未命中 | 4/4 |
| `v2_05` | 普通确认未命中，转交判断命中 `[1051,641,206,43]`，「开始运送」0.999955 | 2/2 |
| `v2_state0`、`v2_03/04/06/07/08/09/10/11/12`、`fix_01/02/05/11/12`、`daily_05` | 每图普通确认与转交判断均未命中 | 32/32 |
| `fix_01`、`fix_02` | 前者 `InDijiangWorld` 和舰内菜单入口均命中，后者 `ControlNexus` 命中 | 3/3 |
| `v2_01`、`v2_02` | 前者不命中舰内菜单入口，后者不命中中枢，两图原 `TeleportButton` 均失败 | 4/4 |
| `v2_05` | 标题 0.950878、快速转交 0.959316 均命中，原黄色 Type1、已有待运送、直接接单均未命中 | 5/5 |
| `v2_08` | 快捷传送完成 0.956986，快捷传送按钮未命中 | 2/2 |
| `daily_05`、`fix_05`、`v2_05` | 首屏下一步命中且满载未命中，满载页下一步命中，报价页满载未命中 | 4/4 |
| `fix_11`、`fix_12` | 总览入口在地图命中 0.807999，在建标页未命中 | 2/2 |
| 人工遮挡 | `v2_01` 遮标题、`v2_02` 遮传送图标均拒绝确认。`v2_05` 分别遮标题、开始运送文字均拒绝转交判断 | 4/4 |
| 隔离控制器 | `v2_01`、`v2_02` 各模拟点一次传送，落点 `(1228,669)`、`(1226,655)`。`v2_05` 经判断只点一次 `DeliveryJobsQuickTransfer`，落点 `(1019,668)` | 3/3 |

未实跑日常或采集，没有连接 9333。静帧只验证页面条件、分支与模拟落点，不能验证云端实际接收点击、加载完成、发奖或转向。

## 2026-12-20 第三版实测与第四版离线验证

第三版 `b1efb5059` 仍为 **8 成功 / 4 失败**。成功项与第二版一致。赠礼和帝江号奖励均通过普通传送确认，配送通过快速转交判断，试剑仍停在第一段导航。以下按 `/tmp/mxu_v3_run1.log`、`/tmp/mxu_v3_*.png` 和测试包 `data/debug/` 下的 `maafw.log`（`Px2271347` 的 `EventDispatcher`）、`cpp-algo/debug/maafw.log`（`Px2271386`）核对。第四版没有连接 9333、运行日常或采集。

| 第三版失败项 | 已通过的步骤 | 终点 |
| --- | --- | --- |
| GiftOperator | 10:29:44 普通传送确认 0.858138，点击 `(1226,665)`，进入帝江号 | 10:31:21 `GiftOperatorMove` 的 `MapNavigateAction` 返回 `action_failed` |
| DijiangRewards | 10:31:40 普通传送确认 0.858138，点击 `(1233,661)`，进入会客室并打开接收面板 | 10:32:28 `ReceptionRoomReceiveCluesOpen` 等待后继 `recognition_timeout` |
| DeliveryJobs | 调度申请 0.950878、「开始运送」0.999956，转交判断、白按钮、今日不再提示及确认均成功 | 10:35:21 `DeliveryJobsQuickTransferReward` 的重复点击返回 `action_failed` |
| TrialOfSwordmancy | 快捷传送 0.712039，已加载到武陵 | 10:40:29 `TrialOfSwordmancyGotoTrialArena1` 返回 `action_failed`，未进入第二段 |

### #1 和 #3 转向输入

两次均选中 `backend=cloud_web`，`uses_touch_backend=false` 符合源码，最终都是 `offroute_wedge_timeout`。赠礼有 14 次 `Steering command rejected`，19 次 `Tracking Success` 的 `cam_rot` 范围为 98.238569° 至 102.742802°。试剑有 6 次拒绝，9 次跟踪为 90.582661° 至 90.929096°。第四版保留两项导航路线、阈值及失败出口。

[独立 runner](../tools/cyan/maaend-runner-cloudweb.py) 基于原工作区脚本，默认关闭。Python 的 `BrowserController.post_touch_move` 调用 `MaaControllerPostTouchMove`。`Tasker.bind` 持有原生句柄，cpp-algo 经 `AgentClient` 反向调用该句柄，重写 Python `post_touch_move` 无法拦截。第三版的失败位于原生 Browser 输入路径发送 CDP 之前。第四版在绑定前用 `CustomController` 包装原 `BrowserController`，让原生调用进入 `touch_move` 回调。截图、普通鼠标和键盘仍交给内层浏览器控制器。日志中外层类型变为 `custom`。

- `--cloudweb-view` 只支持 `CloudWeb` 的 HTTP Endpoint，不与 `--launch` 同用。它给两个子进程设置 `PI_CONTROLLER={"name":"CloudWeb","type":"Win32"}`，不改父进程环境。省略开关时保持原控制器和环境继承方式。
- 只有未按下的 `contact=4, pressure=0` 移动走桥接。按 [CloudWeb 后端](../agent/cpp-algo/source/MapNavigator/Backend/CloudWeb/cloud_web_input_backend.cpp) 的 1280×720 工作坐标减去 `(640,360)`，每步单独处理。同一页面 `target-id` 另开 `/devtools/page/<id>` WebSocket，按 [InputBridge](../CloudShell/src/InputBridge.cpp) 和 [页面策略](../CloudShell/scripts/cloud_policy.js) 的方式发送中心鼠标移动。SDK 读取 `movementX/Y`，无需模拟左键按下。
- 锁内先 `Runtime.evaluate` 注册短时捕获监听器，再 `Input.dispatchMouseEvent` 派发视口中心的 `mouseMoved`（`button=none, buttons=0`），最后 `Runtime.evaluate` 取回是否捕获并移除监听器。只处理可信、无键按下、中心位置的移动，同一时间戳的指针和鼠标事件使用同一位移。横向写入值为 `dx × round(screen.width × devicePixelRatio) / video.videoWidth`，纵向同理，`WelinkGameVideo` 尺寸缺失时按 1 倍处理。每次只为当前步登记，异常时有 1 秒清理定时器。CDP 错误或未捕获返回失败，不重复发送。未修改悬浮球、页面可见性及其他用户输入策略。

#### 使用与隔离检查

从仓库根目录执行。`work` 为另建的临时家目录，按上文打包步骤从测试包复制运行时及基础资源，并放入本版合并的云网页层。保留原虚拟环境，示例只在临时目录安装可选依赖。关闭开关时不需要 `websockets`。

```bash
py="$HOME/.venvs/maaend/bin/python"
runner="$PWD/tools/cyan/maaend-runner-cloudweb.py"
cmp "$runner" /tmp/maaend-test-home/maaend-runner.py
"$py" -m pip install --target "$work/deps" 'websockets>=15,<17'
(cd "$work" && HOME="$work" "$py" -B "$runner" --check-agents)
(cd "$work" && HOME="$work" PYTHONPATH="$work/deps" \
  PI_CONTROLLER='{"name":"CloudWeb","type":"Win32"}' \
  "$py" -B "$runner" --cloudweb-view --check-agents)
```

`cmp` 返回 0。两次 `--check-agents` 均返回 0，三层资源均 `ok`。go-service 与 cpp-algo 均 `connect=True alive=True`，动作/识别器分别为 `107/52` 和 `3/11`。有动态缓冲区上限提示。检查模式不打开 CDP。下一轮获准实测时，用这个独立脚本代替原脚本，保留测试 `HOME`、依赖 `PYTHONPATH` 和原任务选项，给已有页面加 `--cloudweb-view --endpoint http://127.0.0.1:9333 --target-id <游戏页面ID>`，也可沿用 `--match-url endfield`。原 runner、测试安装和线上安装均未更新。

#### 回环模拟 CDP 的结果

以 MaaFw `v6.1.0-rc.1`、`websockets 16.1.1` 在 `127.0.0.1` 随机高端口模拟浏览器和页面 WebSocket。模拟浏览器返回可见视口、比例 1 和 1280×720 PNG，先截屏完成坐标初始化。模拟页面用 Node 执行实际 `Runtime.evaluate` 表达式，以模拟事件调用捕获函数，屏幕 1280×720、DPR 1.5、串流 1280×720。下表记录每步发出的 **单条** `Input.dispatchMouseEvent`，前后各有一条 `Runtime.evaluate`。位移在页面事件属性中，CDP 的绝对坐标始终是 `(640,360)`。

| 调用 | 结果 | 模拟页面读到的 `movementX/Y` | 乘回 SDK 比例 2/3 |
| --- | --- | --- | --- |
| 原控制器 `(682,360,4,0)`、`(598,360,4,0)` | 均失败，均 0 条报文 | 无 | 无 |
| 绑定后的 `tasker.controller.post_touch_move(682,360,4,0)` 连续两次 | 两次均成功，各一条中心移动 | 每次 `(63,0)` | 每次 `(+42,0)` |
| `(598,360,4,0)` | 成功 | `(-63,0)` | `(-42,0)` |
| `(599,367,4,0)`、`(678,352,4,0)` | 均成功 | `(-61.5,10.5)`、`(57,-12)` | `(-41,+7)`、`(+38,-8)` |

模拟 CDP 返回错误、模拟页面漏掉移动，两次均正确返回失败。0 号移动、普通点击、W 按下及释放都经过原生通道。4 号真实按下及非零压力的未按下移动仍由内层控制器拒绝。

另以 `v3_01` 和 `v3_08` 静帧分别运行独立的 `ZONE + HEADING(180)` 探针，真实 cpp-algo `Px2273209` 两次均为 `controller_type=custom, backend=cloud_web, uses_touch_backend=false`。帝江号 32 批 `+78` 拆为 `+42,+36`，武陵 36 批 `+80` 拆为 `+42,+38`。主日志 `Px2273150` 记录 `x=682/676/678` 各 68/32/36 次，`y=360`，按 `ctrl_id` 去重共 **136/136** 成功，转向拒绝 0 次。静帧不会随指令转动，批次数不代表实际转向次数。模拟页面无法验证 Chrome 对同坐标事件的合并、真实 SDK 的监听顺序或云端消费。

### 会客室的全部接收

上下文 26。`ReceptionRoomViewIn` 为 `And`，10:32:00 已通过。`InReceptionRoom` 在 `[43,0,167,64]` 读到「会客室」0.992926，在 `[1182,296,98,102]` 读到「赠予」0.999801。`FacilityDetails` 在 `[226,74,238,142]` 读到「设施详情」0.999853，`ExchangeTextTips` 在 `[486,537,563,183]` 读到「情报交流中」0.999959。10:32:02 点击「接收」`(1227,271)`。`ReceptionRoomReceiveCluesOpen` 用 OCR 在 `[-600,0,600,150]` 查「接收线索」等多语言文本。首帧只读到 `CLUE06`、`F` 和 `175/300`，10:32:06 已命中「接收线索」0.999873，框 `[858,59,96,22]`。末帧已在右侧接收列表，可见一张线索和「全部接收」，延迟浮层与右下角对号下缘相交。

等待的后继 `ReceptionRoomReceiveLoading` 与 `ReceptionRoomReceiveClickReceive` 各失败 20 次。后者先查 `WhiteConfirmButtonType2`，再按它的框偏移 `[-125,-31,95,67]` 做 `ReceiveAllText` OCR。直搜 `[672,416,608,304]` 的 `Common/Button/WhiteConfirmButtonType2.png` 在 `[1210,648,26,26]` 得 0.899940 至 0.900000，悬停态 0.479293 至 0.520099。即便日志显示六位小数 0.900000，`filtered` 仍为空，白底回退也未过 0.9，未执行文字识别。

第四版仅覆盖 `ReceptionRoomReceiveClickReceive` 的识别。原组合优先，回退在 `[1200,638,46,46]` 匹配稳定态 0.89，同时要求标题行和按钮分别精确读出「接收线索」「全部接收」。直接复用原面板 OCR 会误匹配下方「当前接收线索可获得信用」，因而单独限定标题行。回放得 **0.899997 / 0.999866 / 0.999944**，返回文字框 `[1134,648,74,29]`，模拟点击 `(1158,670)`。保留限量接收选项、等待及 `ReceptionRoomReceiveExit`。新增回退限简中。

### #2 快速转交奖励页

上下文 59。10:35:05 `DeliveryJobsQuickTransfer` 0.959276 点击 `(1013,651)`，`DeliveryJobsDontRemindAgainForToday` 0.980603 点击 `(595,425)`，`DeliveryJobsQuickTransferConfirm` 0.920417 点击 `(845,472)`。确认前两帧页头候选最高 0.551752、0.504325，确认后两帧 0.504205、0.527092。10:35:10.761 `DeliveryJobsQuickTransferReward` 的 `DeliveryJobsCheckRewardHeader` 在 `[577,10,138,479]` 匹配 `DeliveryJobs/RewardHeader.png`，阈值 0.7。`all` 中 0.529419 对应 `[594,262,58,52]`，`best` 为 **0.925111** 对应 `[613,314,58,52]`。

[RepeatUntilNotFoundAction](../agent/go-service/common/repeataction/action.go) 收到原 `target=[19,69,21,22]`，10 次内部点击都上报成功，首末分别为 `(31,80)`、`(27,73)`。每次重查页头仍命中 `[614,29,58,52]`，分数 **0.977519 至 0.977780**。重试耗尽后动作失败，没有进入 `DeliveryJobsQuickTransferBackToLocalDepotNode`。末帧展示武陵调度券，左上云端工具栏已展开，原落点与悬浮球区域相交。日志无法逐次证明哪个控件消费了点击。

第四版只将 `target` 移至底部中央对号内 `[634,624,12,12]`。保留页头、500 ms 间隔、10 次上限、后继及快速转交优先级。静帧页头 0.977776，模拟点击 `(636,626)` 后服务切换到无页头帧，真实 go-service 复查后结束。该切换只验证停止条件。

### 第四版回归与实测验收

`CyanCloudWeb.json` 严格解析，17 项增至 19 项。临时合并包逐项等于第三版 55 项加上述两项，未修改基础资源。`tools/validate_schema.py --resource-dirs assets/resource_cloud --overlay-dirs assets/resource_cloud_web "$work/maaend/resource_cloud_web"` 通过。以原始通道顺序交叉回放 12 张第三版末帧，两节点只命中各自目标图，24/24。分别遮住会客室标题、按钮文字、对号以及配送页头，4/4 拒绝。截断 `next` 后两次独立动作均仅点一次。部分负例有上游白底候选小于模板的日志，不影响断言。

1. 先核对 `backend=cloud_web`、4 号回执和拒绝数。连续同向两步、反向一步后各静置至少 400 ms，比较 `cam_rot` 符号、幅度和偏航收敛，排查同坐标合并、DPR、视频尺寸及 SDK 是否实际处理。不能只看 `Succeeded`。
2. 赠礼应实际转向、抵达联络台并触发 `GiftOperatorClickContact`。试剑应通过 `GotoTrialArena1`、进入第二段并触发演武台交互。
3. 会客室检查「全部接收」后列表变化、退出面板，以及限量领取仍走原分支。配送检查工具栏未展开、奖励页头消失、返回本地仓储节点和下一单状态。

## 2026-12-20 第四版实测与第五版离线修订

第四版 `daa02027e` **9 成功 / 3 失败**。`DijiangRewards` 和 `DeliveryJobs` 转成功。会客室 11:09:20 点击「全部接收」`(1196,648)`，配送有 4 次 `DeliveryJobsQuickTransferReward` 动作成功。农场总览点击 `(1156,652)`、`(1155,654)`，回收总览点击 `(1163,653)`、`(1162,653)`。单上下文最多 2 次 `__ScenePrivateAnyExit`。第五版仅新增一项云网页点击覆盖，保留原有 57 项合并定义，包括传送确认、配送全链、会客室、总览、武陵提醒、访客收尾和 Esc 上限。

依据 `/tmp/mxu_v4_run1.log`、`/tmp/mxu_v4_*.png` 和测试包 `data/debug/`。主日志取 `Px2274524` 的 `EventDispatcher` 原事件，4 号回调按 `ctrl_id` 去重，导航取 `cpp-algo/debug/maafw.log` 的 `Px2274566`。`Node.PipelineNode.Failed.name` 在识别超时时指向等待后继的节点，须回查动作结果和实际轮询对象。

| 第四版任务 | 4 号移动和 cpp-algo | 实际终点 |
| --- | --- | --- |
| GiftOperator，runner 28–30 行 | 19 批、38 步全成功，拒绝 0 | 导航已 `Finished`，联络台 OCR 21 次未命中 |
| TrialOfSwordmancy，57–98 行 | 58–97 行全部 40 次漏检属于试剑。40 批均在首步失败，余下 40 步未发 | `TrialOfSwordmancyGotoTrialArena1` 动作失败，`offroute_wedge_timeout` |
| ResourceRecycleStation，上下文 213 | 武陵和四号谷地都已到图 | 谷地提醒已点，后继「采集提示」21 次未命中 |

### 4 号移动的页面回执

第四版每步在 `window` 捕获阶段注册 `pointerrawupdate`、`pointermove`、`mousemove`。只处理可信、未按键、`clientX/Y` 精确等于中心的事件，首个时间戳绑定整组事件。`Input.dispatchMouseEvent` 回包后立刻在 `finally` 调用 `__cyanFinishMove()`，读取布尔值并撤销监听。1 秒定时器只负责异常清理。上一轮 Node 模拟直接同步提供中心坐标，未覆盖锁定坐标和事件晚于 CDP 回包的情形。

在独立 Chrome for Testing 159 临时 profile 和回环随机端口，用本地 `video` 上覆盖 `canvas`，在 `document` 读取经桥接的可信事件。无锁时同点连发、反向和替换画布在第四版均通过。普通指针捕获可改变目标，仍走同一文档的 `window` 捕获路径。指针锁定还会固定客户区坐标。[CloudShell 页面策略](../CloudShell/scripts/cloud_policy.js) 会限制自动输入后的锁定，直连 runner 没有这条策略。

11:18:20 试剑传送实际点在 `(1212,658)`。离线移至该点并让画布请求指针锁定，CDP 仍派发 `(640,360)`，三个事件的 `client` 均停在 `(1212,658)`。第四版全部拒绝写入，首步原生位移为 `(-572,-298)`，随后同点为 `(0,0)`。与实测首批请求正转却从约 91° 降到 38°、之后长期在 35°–39° 附近相符。**已复现这条失效路径。现场未记录 DOM、锁状态、执行上下文或事件时序，无法唯一归因。** 画布重建本身不会移除同一 `window` 上的监听，整页导航会更换执行上下文。

第五版沿用 SDK 读取的 `movementX/Y` 和原屏幕、视频比例。保留桌面键盘与鼠标通道，触摸序列需要按下，可能触发 UI 手势，现有日志也没有证明触摸能等效控制桌面视角。

- 每步在当前窗口重新登记，按事件发生时的 `WelinkGameVideo` 重新换算。页面登记时间换算为秒传入 CDP `timestamp`，比对 `event.timeStamp` 时容许 2 ms 舍入差。这个差值用于关联事件，与等待时间无关。无锁要求中心坐标，有锁要求目标就是当前 `pointerLockElement`。保留可信、鼠标、无键和同时间戳限制，不主动解除锁定。
- `Runtime.evaluate(awaitPromise=true)` 等待登记时创建的 Promise。收到 `mousemove` 即完成，只有 `pointermove` 时等本次派发结束，单独的 raw 事件不算确认。登记起 250 ms 定时清理。超时、上下文消失、CDP 错误均返回失败，不重发可能已生效的一步。下一步重新登记。首次捕获及锁状态或目标标签变化时打印 `[CloudWeb] capture`，含 `client`、`locked` 和 `stampErrorMs`，漏检打印最后候选或缺失原因。页面捕获只证明事件已改写，云端响应还要看定位。
- runner 第 12–23 行另有连接初期 `Failed to get UUID`。适配器直接返回构造时的页面 target-id，与第四版已连接后的 `uuid` 一致，避免提前读取内层控制器。仍须显式启用 `--cloudweb-view`。

### Gift 的转角、位移与交互

`position.angle` 是角色箭头方向，目标看 `effective_route_heading`。`steer_heading` 可取镜头或箭头。11:08:07.889 的 `cam_rot=76.65°` 已越过当时 83° 目标约 6.35°。到 09.756，位置 `(163.02,191.31)`、箭头 77.58°、镜头 68.79°，目标已变为 68°，镜头仅差 0.79°，按箭头仍下发 −9.58°。10.604 的镜头 61.66°、目标 58°。11.380 的镜头降至 30.27°、目标回到 62°，这时明显过冲并反向修正。

两任务均为 1280×720，`turn360=2854`、`units_per_degree=7.927778`。`±83` 对应约 `±10.5°`。11:08:11.381–13.748 连发四批 `+83`，镜头从 30.27° 到 15.461 的 109.24°，平均 +19.74°。15.547–19.029 五批 `-83`，到 21.745 为 4.03°，平均 −21.04°。正负方向一致，幅度约为预期两倍。采样包含串流滞后和角色运动，不能把相邻两帧逐一对应到一条命令。第五版只在适配器将横向乘 **0.5**，保留纵向、拆步、路线、到达条件和超时。这是本轮估计，尤其要复验锁定场景下的增益。

31 次 `Tracking Success` 从 11:08:06.627 的 `(160.08,192.09)` 到 32.736 的 `(181.315,175.089)`。前 3.13 秒净移 3.04，至 14.543 已到 `(182.95,178.90)`，前 7.92 秒净移速度 3.34 单位/秒。全程 26.11 秒净移 27.20，平均 1.04 单位/秒，按相邻采样累计约 46.09，含折返和定位抖动。后段曾走到 `x≈189` 再折回。

11:08:32.737 `Strict arrival not verified`，`reason=no_settled_fix`、`pulses=0`。32.776 `verified_at_tail_consumption=false`，距最终目标 `(182.52,173.4)` 仍有 2.075233，随后 `Navigate → Finished`，`reason=route_tail_consumed`。32.778 `GiftOperatorMove` 动作成功。53.983 `recognition_timeout` 来自等待 `GiftOperatorClickContact`。末帧角色面对黑墙，没有「干员联络台」，`[722,312,550,362]` 也未读出该提示。**只修捕获不足以解决赠礼。** 校准旨在减少折返，仍需确认停稳位置、朝向及交互范围，不能以路线耗尽代替交互成功。

### Trial 第一段

11:18:43.367 从 `(1930.14,2871.91)` 起步。40 批请求为 `+79` 一次、`-70` 一次、`+83` 25 次、`-83` 13 次。[输入后端](../agent/cpp-algo/source/MapNavigator/Backend/CloudWeb/cloud_web_input_backend.cpp) 对每步等待，首步 `±42` 失败立即退出该批。虽有前进、跳跃和重规划，最后定位 `(1952.19,2845.78)`，距第一段目标 `(1959.105,2847.767)` 约 7.19。11:19:49.194 `Navigate → Failed`，`reason=offroute_wedge_timeout`、`yaw_error=98.874353`、`stalled_ms=2049`。上下文 150 的 `node_details.name` 为 `TrialOfSwordmancyGotoTrialArena1`，外层 149 `action_failed`。第五版预期恢复每批余量和双向纠偏，第一段能否过关仍待实测。

### 四号谷地提醒

[地区多选](../assets/tasks/ResourceRecycleStation.json) 默认两地都启用。[入口](../assets/resource/pipeline/ResourceRecycleStation/ResourceRecycleStation.json) 按武陵、四号谷地顺序 `JumpBack`，各 `max_hit=1`。起点会影响能否直接识别提醒及是否需要开图。第四版 11:27:31 武陵提醒 0.999938，点击 `(66,62)` 后「采集提示」0.999954，滑动上限列表后 `ResourceRecycleRegionEnd`，11:27:37.395 已选中 `ResourceRecycleStationValleyIVSub`。这是正常第二段。前两轮武陵成功记录不足以证明只跑了武陵。

11:28:03 首探读到「探索」0.999555，按原逻辑进入谷地通道。`__ScenePrivateMapOverview_region01_EnterMap_map01_lv002` 第二轮到图确认 0.999082，11:28:25.058 `PipelineNode.Succeeded`。该节点 `focus` 内也有失败消息名，不能作为失败事件统计。

[谷地提醒](../assets/resource/pipeline/ResourceRecycleStation/ResourceRecycleCollect.json) 原 OCR 在 `[14,26,131,69]` 匹配「事务提醒」「事務提醒」、`(?i)Mission\s*Reminder`、「業務通知」「업무 알림」。25.990 已读到「事务提醒」**0.999956**，框 `[38,49,61,20]`。原 `target=true` 抽到 `(44,59)`，动作成功。`ResourceRecycleClickCollectPromptValleyIV` 在 `[168,28,124,71]` 连续 21 次只有 `D` 0.809965，47.646 等待超时。`12_ResourceRecycleStation` 可见完整提醒，左侧悬浮球贴近按钮左缘，未见展开面板。无法从末帧证明浮层截获了点击。

第五版只把谷地提醒点击收至武陵已验证的 `[61,56,14,9]`。保留多语言 OCR、500 ms 等待和后继，不盲点第二次。临时控制器只读原通道静帧并截断 `next`，末帧提醒 0.999967，模拟点 `(64,63)`。遮住提醒后不点，原末帧不命中采集提示，赠礼末帧不命中联络台，4/4 通过。需实测确认面板展开和采集提示出现。

### 第五版离线探针与验收

独立 Chrome 按试剑日志顺序回放 40 批，模拟后端首步失败即停。锁定 `(1212,658)` 后，第四版 **40 步、40 次漏检**，第五版 **80 步、0 次漏检**。逐步检查 CDP 输入、事件目标、坐标及页面实际 `movementX/Y`。同向、反向、替换画布、解除锁定并导航至新文档后再次登记均通过。未加载游戏网站或连接真实 9333。

另用回环随机端口模拟 CDP，MaaFw `CustomController.post_touch_move` 进入实际回调，Node 执行页面表达式。模拟屏幕和视频 1280×720，DPR 1.5。用可控时钟让事件晚于 CDP 回执。下表每步均为登记、**一条** `Input.dispatchMouseEvent(mouseMoved,640,360,button=none,buttons=0,timestamp=登记时间)`、等待回执或错误清理。19/19 符合预期，结束后无残留监听。0 号、非零压力及 4 号按下、移动、释放五项均走内层控制器。

| 步 | 输入 `(dx,dy)` 和场景 | 页面观测与框架结果 |
| --- | --- | --- |
| 1、2、3 | `(+42,0)`、`(+42,0)`、`(-42,0)` | 中心画布依次 `(31.5,0)`、`(31.5,0)`、`(-31.5,0)`，均成功 |
| 4 | `(-41,+7)`，锁定视频 | `(1212,658)` 收到 `(-30.75,10.5)`，成功 |
| 5、6 | `(+42,0)` 延迟 249 ms、`(-42,0)` 延迟 251 ms | 前者 `(31.5,0)` 成功，后者已撤监听，未改写且失败 |
| 7 | `(+38,-8)`，登记后视频重建为 1920×1080 | `(19,-8)` 成功 |
| 8、9 | `(+42,0)` 派发中上下文丢失、`(-42,0)` 新上下文 | 前者失败且不补发，后者 `(-31.5,0)` 成功 |
| 10 | `(+42,0)`，仅 `pointermove` | `(31.5,0)` 成功 |
| 11–14 | 各 `(+42,0)`，丢事件、未锁偏心、旧时间戳 −20 ms、锁定目标不符 | 各自失败，无位移改写 |
| 15–18 | 各 `(+42,0)`，仅 raw、按键中、不可信、CDP 报错 | 仅 raw 写入 `(31.5,0)`，无常规移动确认，四步均失败 |
| 19 | `(-42,0)`，错误后再次登记 | `(-31.5,0)` 成功 |

严格 JSON 与重复键检查通过。`CyanCloudWeb.json` 19 → 20 项，临时合并包逐项等于第四版 57 项加谷地提醒。仓库 schema 校验通过 `resource_cloud`、云网页源码、合并包和接口，按 50 项分批用同一校验器复核基础 7409 项和覆盖 58 项，0 错误。三层实际加载 7425 个节点，检查覆盖及相关定义 94 个、全局引用 92 对、模板 27 个，另核对四处局部 `icon`。默认和 `--cloudweb-view` 均从未设置 `PI_CONTROLLER` 的临时 HOME 启动 `--check-agents`，返回 0，三层 `ok`，两代理均 `connect=True alive=True`，go-service `107/52`、cpp-algo `3/11`。两次均有动态缓冲区上限提示。独立脚本已与 `/tmp/maaend-test-home/maaend-runner.py` 用 `cmp` 确认一致。测试安装目录仍为第四版，谷地验收须使用第五版合并包。本轮没有实跑日常或采集。

下一轮分别统计两项导航的 4 号 `Failed`、`页面未捕获中心移动` 和 `Steering command rejected`，目标均为 **0**。检查 `locked`、实际坐标和 `stampErrorMs`。同向、反向各静置至少 400 ms 后读新帧，单步 ±42 预期约 ±5.3°，整批 ±83 约 ±10.5°，要看多帧趋势及目标偏差。赠礼应持续接近两段目标、减少折返、停稳并识别和点击联络台。试剑应走完第一段、进入第二段并触发演武台交互。回收两地都要核对提醒前后帧和「采集提示」，同时复核农牧场、会客室、配送和访客收尾。

## 2026-12-20 第五版实测与第六版导航取帧

实测前将两份 runner 日志、12 张末帧、主日志和 cpp-algo 日志复制到 `/tmp/mxu_v5_evidence/`，逐份 `cmp` 通过。第五版全套 **10/12**。DijiangRewards、VisitFriends、CreditShoppingN2、DeliveryJobs、SellProduct、AutoStockpile、DailyRewards、EnvironmentMonitoring、AutoEcoFarm 和 ResourceRecycleStation 成功。以下两项失败。取主进程 `Px2278932`、cpp-algo `Px2278968`，按 `ctrl_id` 去重。

- `GiftOperator` 的 4 号移动 62/62 成功。帝江号起点 `(160.09,192.13)`，镜头 102.30°，经 `(179.53,185.76)` 一度卡住。11:51:31.836 最后定位 `(183.402,172.237)`，得分 0.811，箭头 21.34°、镜头 20.64°，要回看 217°。停车校正报 `camera_feedback_unavailable`，`residual=1.459383`、`pulses=0`、`verified_at_tail_consumption=false`。33.910 `route_tail_consumed` 后 `GiftOperatorMove` 动作已成功。后继 `GiftOperatorClickContact` 21 次未命中，55.068 等待超时。`01` 末帧角色在立牌旁，右侧是柜台，未显示交互文字。原 `[722,312,550,362]` 末次只读到 `a` 0.322079。保留原 OCR 和阈值。
- `TrialOfSwordmancy` 第一段 4 号移动 12/12 成功。11:59:26.014 起 `+42,+37`，27.935–32.169 连续五批 `−42,−41`。位置从 `(1930.15,2871.90)` 到 `(1933.42,2872.38)`、`(1936.70,2873.20)`，越过转弯点 `(1934.375,2872.375)`，后段贴着栏杆，`x` 停在 1937.38。镜头依次为 91.06°、99.84°、99.02°、89.83°、78.46°、67.31°、58.91°、42.21°。箭头长时间停在 100.92°。两项均无捕获漏检和 `Steering command rejected`。镜头随正反向输入实际变化，无法把每步与单帧一一对应，维持增益 0.5。
- 33.106 设备模板 0.986255，34.149–41.181 进入 `MapNavigatorObstacleDevice`，42.051 小地图箭头被遮，43.097 重新定位 `(1937.38,2873.35)` 得 0.699709。`Navigate → Failed`，`reason=offroute_wedge_timeout`、`current_distance=9.505033`、`yaw_error=24.637288`、`stalled_ms=14202`。该距离指当前路点。上下文 141 的 `node_details.name=TrialOfSwordmancyGotoTrialArena1`，`action_failed`。`08` 末帧仍在传送设备和栏杆间，有「休整」「仓储管理」「提交醚质」。

### 导航帧延迟与复测方法

按首末有效定位间的 `CustomControlUnitMgr` 截图耗时计，赠礼中位数 704.5 ms，试剑 866 ms。试剑前两次转弯反馈间已移动约 3.4 单位。9333 上对同一视口各取三帧，PNG 含 Python 解码 1044–1073 ms，关闭 WebSocket 压缩并使用 CDP JPEG 90 后两帧 115、119 ms。适配器用 `ContextEventSink` 限定 `GiftOperatorMove` 和 `TrialOfSwordmancyGotoTrialArena1/2` 的动作期，其他时间走原生截图。尺寸错误、解码或调用异常时该动作回退至原生截图。离线模拟三节点开始、嵌套无关动作、成功和失败退出、BGR 连续数组和坏帧回退均通过。下一步核对定位频率、实际停车、交互和任务结果。

每次从线上只读 38 项基础定义，按节点合入分支覆盖，写到独立测试 `HOME=/tmp/maaend-test-home` 的 `maaend/resource_cloud_web/pipeline/nodes.json`。同步独立 runner 并比对字节，设置 `PYTHONPATH=$HOME/deps`。每次先用原虚拟环境 Python 加 `-B --cloudweb-view --check-agents`，核对三层 `ok` 和两个代理 `connect=True alive=True`、`107/52` 与 `3/11`，再用 `--cloudweb-view --endpoint http://127.0.0.1:9333 --target-id <游戏页> --screenshot '<轮次目录>/{n}.png'`。单测用 `--mxu-instance 单项 --mxu-config <临时配置>`，只保留原实例中对应任务和原全局选项，逐项比对解析结果。直接 `--task GiftOperator` 默认仅 9 个覆盖，全套有 17 个，试剑默认战斗选项也不同。全量直接用原配置 `--mxu-instance 全套日常`。每轮保存 `start.png`、代理检查、runner 日志、逐项末帧和本轮 debug 增量。

### 第六版单项，沿用第五版 58 项定义

`v6g` 从武陵传送设备旁起跑，`GiftOperatorMain`（17 项覆盖）失败。12:16:27.977 起点 `(160.02,192.07)` 得 0.854，取帧中位数降到 115 ms，4 号 70/70，拒绝 0。35.926 已到 `(183.21,180.36)`，镜头仍在 53.76°，目标 354°。继续前进时到 `(185.53,175.90)` 才转到 0.09°，随后走过 `(185.27,173.87)`，绕到立牌背面 `(183.13,170.39)`。校正后 `(181.34,172.349)` 得 0.821，镜头已转到 129.13°，角色箭头仍在 203.17°。53.999 `budget_exhausted`，残差 1.580492，`pulses=0`。`route_tail_consumed` 后仍无提示，联络台 ROI 误读背景 `NO` 0.998961，`GiftOperatorMove` 等待 `GiftOperatorClickContact` 超时。下轮保留两目标，转弯处先 `HEADING` 对准联络台，再用 `TRIGGER` 识别原交互节点，验证停车后仍能点击且进入联络台。

`v6t` 从上轮帝江号立牌旁起跑，`TrialOfSwordmancyMain`（5 项覆盖）失败。两段导航已通过。武陵 49 次有效定位，截图中位数 120 ms，4 号 72/72，拒绝 0。从 `(1930.15,2871.91)`、90.90° 出发，经 `(1933.75,2872.36)`、86.05° 和 `(1935.48,2871.63)`、52.35° 向北转出栏杆，经 `(1938.91,2862.58)`、`(1948.35,2862.14)` 抵达 `(1959.38,2847.62)`、19.64°，定位得分 0.650。12:18:42.880 第一段 `route_tail_consumed`，44.375 第二段 `trigger_hit`，残距 2.667215。演武台模板 0.998604，点击前复核 0.999445，47.889 进入菜单读到「选剑演武」0.982147。原策略弃牌重选后开始 9 点演算。

12:20:57.271 `TrialOfSwordmancyPrepareTeam` 已命中，12:21:17.777 等待 `TrialOfSwordmancyConfirmTeam` 超时。21 次识别失败。末帧编队页「开始演算」黄底 `[1042,641,204,42]` 已通过，对号下缘与延迟叠层相交，稳定态 `[1211,650,23,23]` 0.869010，悬停态 0.847116，均未过 0.9。下轮仅对此处加编队和局部图文约束，验收进入战斗、完成结算和总任务返回。

### 第七版单项，38 + 22 项

`GiftOperatorMove` 的 `NAVMESH` 目标仍为 `(182.52,180.5)`。在这里用 `HEADING` 对准 `(182.52,173.4)`，再用 `TRIGGER` 直线接近同一终点，沿路只做 `GiftOperatorClickContact` 识别，动作完成后仍需再命中原节点才会点击。没有更改赠礼选择或结束条件。

`TrialOfSwordmancyConfirmTeam` 优先原按钮，回退要求 `InTeam`、黄底、固定区域稳定态图标至少 0.85 及「开始演算」全文，点击文字框。保留原 `InTeam` 消失检查。MaaFw 原通道回放第六版失败图，编队标志 0.978006，对号 0.869010，文字 0.999862，框 `[1134,648,68,25]`。选牌页和帝江号立牌旁画面均拒绝。两模式代理检查及合并包 schema 通过。

`v7t` 启动前手动关闭上轮失败遗留的编队页 `(1233,29)`，退回原 9 点牌局，未替任务选择或开始战斗。此项仅验证从牌局起跑的后半程，完整传送导航留给全量。首次编队标志 0.977665、对号 0.869239、文字 0.999931，12:24:31 进入战斗，12:25:09 命中 `TrialOfSwordmancyFightSuccess`。三轮 9、10、9 点，三次 `ConfirmTeam` 和 `FightSuccess` 动作成功。12:27:47.575 `TrialOfSwordmancyRewardExhaustedPopUp`，51.105 `TrialOfSwordmancyDailyFinish`，**单项成功**。此后全量应验证到台和已用尽奖励次数的正常出口，不能据此声称又打了三场。

`v7g` 从试剑结束页起跑，自主退出、整理及传送成功，**赠礼失败**。起点 `(159.99,192.05)` 得 0.855，镜头 102.14°。4 号 32/32，拒绝 0。12:30:07.172 到 `(184.67,178.34)`，`HEADING` 分 7 批转 −70.30°，停在 `(184.91,175.97)`、334.22°。10.780 再按 W。11.654 `(183.90,174.32)` 得 0.812，镜头 321.10°。11.664–12.102 沿路 OCR 首次命中「干员联络台」0.996846，框 `[842,472,114,22]`。`trigger_hit` 残距 1.658554。识别期间 W 保持按下，12.110 才释放，总计 1.330 秒。12.982 第一次停车复核只读到 `a` 0.586050，末帧角色面向黑墙，`GiftOperatorMove` 等待超时。下轮把末段改为朝目标短步，停稳再复核原提示。

### 第八版赠礼单项，38 + 23 项

`v8g` 从前轮帝江号黑墙旁启动 `GiftOperatorMain`，自主传送到 `(160.00,192.06)`。保留首段 `NAVMESH`，到转角后对准原 `GiftOperatorGoAheadContact` 目标 `(183,174)`。用 `JumpBack` 复用该节点的方向校正和短按 W，保留 6 次上限。每步先查联络台，仍在 `InDijiangWorld` 才允许短步。适配器给短步导航启用同样的快速截图，四种导航和外层交互开关离线 20/20，合并包 schema 通过。

12:33:51.878 主路线 `heading_route_consumed`。4 步后 `(182.71,174.31)`，定位 0.806，箭头 8.50°、镜头 7.28°。已点联络台，12:34:09.630 `GiftOperatorCheckContact` 读到「干员联络」0.993906，随后筛选和对话成功。**单项失败**于新节点 `GiftOperatorBranchGift`。12:35:21.758 图标 `[995,483,19,19]` 0.988966，三次内部点击均成功，首两次 `(1000,489)`、`(1000,490)`，`GiftOperatorGiftUILabelColor` 始终无候选。34.003 `action_failed`，画面仍在「1 赠送礼物 / 2 离开」。下轮对该分支使用游戏提示的 1 键，仍需 `GiftOperatorGiftUI` 验证。

### 第九至十一版赠礼对话与完整单测

第八版联络台停车后命中 0.993919，4 号 47/47，拒绝 0。下列局部测试均先合并、同步、检查代理并留起点，命令用 `--entry`，不计入单项通过。

- `v9branch` 从同一干员对话的「1 赠送礼物」启动 `GiftOperatorBranchGift`。保留模板或 OCR，改为按 1。12:37:03.535 进入送礼界面，08.158 确认赠送，后续出现答谢。`GiftOperatorLeave` 识别到离开，但三次点击仍在「2 离开」，29.342 `action_failed`。局部失败。
- `v10leave` 在答谢页运行 `GiftOperatorLeave`，保留离开 OCR，改用 2 键。12:38:42.776 `InWorld` 成功才转入原单人或批量出口，局部成功。`v10g` 从帝江号大世界重新单跑，传送到 (160.00,192.10)，102.21°。4 号 50/50，拒绝 0，3 步后联络台 0.996211，菜单 0.994599。12:41:44.930 确认赠送，离开 0.998027，53.459 按 2 后这位干员还有一句告别台词，右下选项已消失，底部继续箭头可见。12:42:14.443 等待大世界超时，单项失败。
- `v11dialog` 从告别台词启动 `GiftOperatorGiftDialog`，箭头 [634,700,11,13] 得 0.979796，局部成功。第十一版复用该节点作为离开后的 JumpBack，仍需大世界确认。`v11g` 从告别对话结束后重跑完整 `GiftOperatorMain`（17 项覆盖）。12:44:32.193 起点 (159.96,192.06)，定位 0.857、镜头 102.09°。4 号 46/46，拒绝 0。四次短步，联络台 0.998213，进入界面 0.991598。12:46:18.226 已到送礼页，22.941 确认赠送，31.936 离开，33.858 确认大世界，33.874 `GiftOperatorTaskEnd`。**完整单项成功**。本次无需额外台词。第十一版合并 38 + 26 项，schema 通过。接下来验收原全量实例两条导航和既有十项。

### 第 1 轮全量与第十二版回赠修复

第十一版原实例从赠礼单测返回的帝江号起跑。12:46–13:12，主进程 `Px2285104`，证据目录 `/tmp/mxu_full1`。runner **11/12**，**自主 10/12**。

| 任务 | 第 1 轮 | 证据 |
| --- | --- | --- |
| GiftOperator | 失败 | 联络台和对话通过，收下礼物动作失败 |
| DijiangRewards | 有干预 | 残留对话手动按 2 后完成 |
| VisitFriends | 成功 | 无人工脱离访客 |
| CreditShoppingN2 | 成功 | 原选项 |
| DeliveryJobs | 成功 | 原选项 |
| SellProduct | 成功 | 原选项 |
| AutoStockpile | 成功 | 原选项 |
| TrialOfSwordmancy | 成功 | 两段均完成，进入菜单后日常结束 |
| DailyRewards | 成功 | 原选项 |
| EnvironmentMonitoring | 成功 | 原选项 |
| AutoEcoFarm | 成功 | 原选项 |
| ResourceRecycleStation | 成功 | 武陵、谷地采集提示分别 0.999954、0.999966 |

- 4 号 172/172，拒绝、漏检、截图回退均 0。Gift 从 (159.93,192.07)、102.03° 起步，三步后 (182.96,174.31)、356.71°，定位 0.807，联络台 0.998058，进入面板 0.991364。12:49:34.856 收下礼物 0.999939，框 [1020,481,61,20]，暂时离开 0.999703。48.600 `GiftOperatorBranchReceive` 返回 `action_failed`。末帧是「1 收下礼物 / 2 暂时离开」。后续 `__ScenePrivateWorldDialogLeave` 确实识别到暂时离开 0.999626，点击仍滞留。12:53:13 核对仍在同一对话后人工按一次 2 解除阻塞，29.648 已回到大世界。这轮不能作为无人值守通过。
- 武陵 (1930.14,2871.90)、90.89° 经 (1938.12,2864.35)、12.03° 和 (1957.58,2861.67)、64.96°，折回 (1952.55,2859.60)、294.27° 后到 (1959.30,2848.14)、30.59°，定位 0.648。13:01:27.453 第一段 `route_tail_consumed`，28.993 第二段剩 3.178986 即触发，模板 0.998813，点击复核 0.999575，菜单标题 0.994470，`DailyFinish` 成功。
- 第十二版只将 `GiftOperatorBranchReceive` 的点击改为快捷键 1，保留原 OCR、收礼对话与背包已满分支。`v12g` 从回收终点单项重跑成功，38 + 27 项。起点 (160.03,192.10)、102.21°，4 次短步后 (183.11,173.54)、6.85°，定位 0.823。4 号 42/42，零拒绝。联络台 0.997067，确认赠送 0.999991，离开 0.998822，13:16:04.627 `GiftOperatorTaskEnd`。本次随机命中赠送分支，未证明收礼动作在实机生效。下轮核对随机分支、后续任务能否自行进入大世界和全量 12 项结果。

### 第 2 轮全量与第十三版离开菜单修复

13:16–13:37，主进程 `Px2288111`，证据目录 `/tmp/mxu_full2`。原实例 **自主 11/12**，无人工干预。仅 GiftOperator 失败，表中其余十一项通过，包括帝江号奖励、访友和两地回收。12 张任务末帧齐，漏捕获、截图回退和转向拒绝均 0。主日志在 13:21:14 轮转，前半段须合读同一进程的压缩备份，不能把单份日志统计为空当作没有触控。

- 帝江号从 (160.02,192.06)、102.18° 到 (182.58,177.61)、9.63°，联络台 0.993610，进入面板 0.996745。转向干员后 (184.01,174.93)、87.72°。13:19:10.288 再次命中赠送，17.017 确认赠送 0.999973，23.925 离开 0.999545，25.825 按键 2 返回成功。27.897 告别台词 0.974257，28.159 推进，48.975 `GiftOperatorLeave` 报 `recognition_timeout`。末帧在帝江号主菜单。回赠分支只在第 1 轮末帧回放中命中，尚无修复后收礼按键实机证据。
- 武陵 56 次定位，从 (1930.15,2871.91)、90.94° 到 (1959.31,2847.42)、28.22°。13:27:31.719 第一段 `route_tail_consumed`，33.232 第二段触发残距 2.461551，触发 0.998731、点击复核 0.999504、菜单 0.973201。两轮全量试剑均在当天奖励次数用尽后执行，验证了从传送到进入菜单和正常结束。三场实战证据来自此前的第七版单测。武陵、四号谷地回收提示 0.999954、0.999966。
- 第十三版仅在离开对话后增加主菜单恢复。`InMenuList` 在第 2 轮赠礼末帧命中，在第 1 轮收礼对话及第十二版正常大世界末帧均未命中。沿用场景节点的关闭目标，点击一次后只能转到 `__GiftOperatorCloudBackInWorld`，仍需识别大世界才能走原有单轮结束或批量续行。

### 第 3 轮全量与最终核对

2026-12-20 13:40 起，第十三版，主进程 `Px2290312`，证据目录 `/tmp/mxu_full3`。仍使用原 MXU「全套日常」及原选项。**自主 12/12**，全部成功，无人工输入。逐项核对 12 张末帧的编号、任务名和 PNG 文件头。已用满三轮上限，停止全量实测。

| 顺序 | 任务 | 第 3 轮 |
| --- | --- | --- |
| 1 | GiftOperator | 通过 |
| 2 | DijiangRewards | 通过 |
| 3 | VisitFriends | 通过 |
| 4 | CreditShoppingN2 | 通过 |
| 5 | DeliveryJobs | 通过 |
| 6 | SellProduct | 通过 |
| 7 | AutoStockpile | 通过 |
| 8 | TrialOfSwordmancy | 通过 |
| 9 | DailyRewards | 通过 |
| 10 | EnvironmentMonitoring | 通过 |
| 11 | AutoEcoFarm | 通过 |
| 12 | ResourceRecycleStation | 通过 |

- 赠礼。43 次定位，从 (160.03,192.06)、102.092° 经 (178.49,182.34)、44.016° 到 (183.04,173.55)、6.664°，定位得分 0.816，截图中位数 182 ms。联络台 0.995148、面板 0.983210。13:43:55.785 收下礼物 0.999957，57.425 按 1 后于 58.383 进入 `GiftOperatorReceiveDialog`。13:44:11.819 又命中赠送 0.989465，确认赠送 0.999975。24.851 离开 0.997200，26.378 按 2，28.130 确认大世界，28.150 `GiftOperatorTaskEnd`。收礼和送礼均已在本轮验证。直接回到大世界，新增主菜单关闭分支仅有三张末帧的识别回放，未在本轮执行点击。
- 试剑。56 次定位，从 (1930.14,2871.91)、90.873° 经 (1948.13,2861.31)、119.857° 到 (1959.82,2847.42)、21.237°，定位得分 0.671，截图中位数 118 ms。13:52:24.954 第一段动作成功，28.472 第二段动作成功。13:52:08.273 `bootstrap_navmesh_overlay`，13:52:24.951 `route_tail_consumed`，13:52:28.221 `bootstrap_navmesh_overlay`，13:52:28.470 `2.555080`，13:52:28.470 `route_tail_consumed`。触发 0.998770，点击复核 0.999466，菜单 0.967127，32.802 `TrialOfSwordmancyDailyFinish`。奖励已耗尽，本轮未再次战斗。
- 回收。武陵和四号谷地采集提示分别为 0.999960、0.999966。
- 第 2 轮合读轮转前后主日志，按 `ctrl_id` 去重，4 号触点 125/125。第 3 轮同口径 139/139，转向拒绝 0、漏捕获 0、原生截图回退 0。赠礼阶段两条 `MouseMoveResetAnchor` 未找到，拜访与出售阶段共五条 `ActionHelper` 等待报错，相关任务均成功返回。未修改这些共用逻辑。

三轮均在启动前通过 `--cloudweb-view --check-agents`。最终覆盖包 38 + 28 = 66 项，逐项比对一致，源码与合并资源 schema 均通过。适配器关闭和开启两种检查均为三层资源正常，代理在线，go-service 107/52、cpp-algo 3/11。独立 runner 和测试副本 `cmp` 一致，原 runner 与线上覆盖包 SHA-256 均与基线一致。

## 2026-12-20 自动采集的普通传送确认

先将两轮摘要、三张截图、主日志、cpp-algo、go-service 和 on_error 复制到 `/tmp/mxu_collect_evidence/`。14:33–14:52、14:53–15:12 主进程分别为 `2294925`、`2295856`，cpp 为 `2294971`、`2295890`。只计主进程 `EventDispatcher` 的 `Node.PipelineNode.Failed`。两轮各 26 个 `recognition_timeout`，其中 21 个 `SceneAnyEnterWorld`。原始 208/84 行包含不同事件和转发。超时的 `name` 表示正在等后继的节点，动作失败看 `node_details.name`。

### 首点与分类

原实例 `Always`、两区稀有材料 5/13 项、普通材料空、每 6 条路线整理。第 1 轮 `AutoCollectSchedule → ScheduleEnabled → ResetFailures → ResetMidSweepStash → BeforeStashBackpack → Loop`，14:34:09 进入 `__AutoCollectValleyIVPinkBoleteDispatch → __AutoCollectValleyIVPinkBolete1Run`。`AutoCollectValleyIVPinkBolete1Start` 是包住传送的 `SubTask`，先于进图执行。上下文 12 启动 `SceneEnterWorldValleyIVTheHubRockhillPassage`，子上下文 13 如下。表中 `~` 代指 `__ScenePrivate`。

| 时间 | 识别与动作 |
| --- | --- |
| 14:34:10–38 | `SceneEnterMapValleyIVTheHub → SceneEnterMapAny → SceneAnyEnterWorld`，一次 `~AnyExit` 后 `~AnyEnterWorldSuccess` 0.9489，`~WorldEnterMapAny` 0.9488，`~AnyEnterMapSuccess` 0.9673 |
| 14:34:41–55 | `~MapAnyEnterMapOverview` 命中，`~MapDijiangEnterMapOverview` 0.9545，`~MapAnyEnterMapOverviewSuccess` 0.9927。切谷地后 `~MapAnyEnterMap_region01_map01_lv001_Success` 读枢纽区 0.9461，`~MapValleyIVTheHubEnterWorldAnchorWithPick` 0.9904 |
| 14:35:03–06 | `~MapValleyIVTheHubEnterWorldValleyIVTheHubRockhillPassage` 的 MapFind 在 (528,695.1) 找到已解锁锚点 0.934839，返回框 `[638,156,1,1]`。`~MapTeleportChoose` 选协议传送点约 1.0000 |
| 14:35:05–30 | `~MapTeleportConfirm` 14 次失败，首帧图标 0.444488，后 13 帧 0.858006。末帧 `__TeleportMapAny` 0.980325、标题 0.969953。14:35:30.708 选锚节点等待后继超时，.915 Start `action_failed`。未到 `SceneWaitLoadingExit → ~MapTeleportSuccess → AssertLocation → Goto → End`。原定位框 `[520,687,20,20]`，原路线为 NAVMESH 后 8 个 COLLECT |

**共用失败**。两轮以下五条路线均通过 MapFind，`unlocked=true`。图标框均稳定在 `[1210,648,26,26]`。第 1 轮末帧分数来自嵌套识别详情，次数按两轮分列。

| 路线 / 传送点 | MapFind | 确认失败次数 | 图标 | 标题 OCR |
| --- | ---: | ---: | ---: | ---: |
| PinkBolete1 / RockhillPassage | 0.934839 | 14 / 14 | 0.858006 | 0.969953 |
| Kalkodendra1 / SouthernMeadows | 0.963968 | 14 / 13 | 0.858023 | 0.969747 |
| Chrysodendra1 / PowerPlateau EvacuationZone | 0.945048 | 15 / 14 | 0.857996 | 0.998570 |
| Auronyx1 / OriginLodespring MiningAreaClinic | 0.960479 | 15 / 14 | 0.858124 | 0.966554 |
| Protocolith2 / SisPainting PavilionOfParting | 0.928935 | 16 / 16 | 0.858191 | 0.997061 |

**点位特有问题**。没有证据支持改锚点、总览、单点 ROI 或路径。供能高地和矿脉源区虽匹配 `MapTeleportAnchorLocked.png`，`~MapTeleportAnchorLocked` 实际读到「传送」0.999838，未命中「追踪」。两张完整轮末帧均为武陵祀的画舍得亭协议传送面板，延迟浮层与右下按钮相交。谷地依据是同帧识别详情，缺独立截图。`mxu_collect_01_AutoCollect.png` 为清波寨地区总览按钮，不能充当传送正例。

**继发失败和待实测项**。Kalkonyx1、武陵 RedBolete1 至 Protocolith1 共 17 条路线，以及三次中途和一次末尾整理的回舰，共 21 次卡在 `SceneAnyEnterWorld`。第 1 轮上下文 42，RedBolete1 请求 `SceneEnterWorldWulingMarkerStoneRestrictedArea → SceneEnterMapWulingMarkerStone → SceneEnterMapAny`，世界菜单 0.219913、地区发展 0.354971，仍能读到上个点的矿区医疗站文字。14:40:21 等待世界超时，未到首墩选锚。`SceneEnterWorldDijiang`、`AutoCollectMidSweepStashCheck` 的失败也沿此链上抛。上下文 80 经云游戏重进后能再开图，随后在祀的画重现相同确认故障。不能据此断定每条路线都有模板问题。

### 修改边界和上游合并

只改云网页 `__ScenePrivateMapTeleportConfirm.recognition.param.all_of`。保留优先 `TeleportButton` 和原帝江号回退。两轮稳定图标 0.857996–0.858191，低于 0.9，过渡首帧最高 0.444488。复用已有 `__CloudWebTeleportButton` 的地图标志和 `[1200,638,46,46]` 内 0.70 图标，不再降阈值。新增简中分支要求 `[0,0,350,65]` 读到本批路线的地区和子区，允许斜线两侧空白，同时 `[1148,638,64,46]` 读到完整「传送」。两轮五处末帧文字 0.999832–0.999851，框集中在 x=1164–1165、y=647，宽 42–45、高 26。返回图标框，沿用原点击、加载、锁定检查和世界成功校验。

已有 `FailureCollectorRunTask`、`max_hit=1` 和失败汇总。14:35:30.915 首点失败，31.683 已进入下一条 Run。再缩短共用超时会影响正常跨区和加载，残留面板也会传给下一条路线。未改超时、Esc 次数或强制跳过。

合并上游时重点比对普通确认的 `all_of` 数组、`TeleportButton`、`__TeleportMapAny`、两张 WhiteConfirm 模板、`box_index` 和选锚后继。数组覆盖可能静默丢掉上游新增条件。以新版原始云网页资源重建，逐项叠加分支，勿在旧合并包上累加。按新路线对应的 `InMap*` 核对地区名和分隔符。以新分辨率重采两区的选点过渡、稳定、追踪和遮挡帧，复核 OCR 框、正反例分数和模拟落点，再决定是否调整或删除回退。其它任务走同一普通确认时也可触发该分支。

### 离线和单点验证

隔离 HOME 从线上复制运行时和三层资源，用部署前 38 项备份加分支 28 项，核对基线与线上 66 项相同。拒绝重复键、非有限值，改后仅普通确认变化。`tools/validate_schema.py` 验证云端资源、覆盖源码、合并包和接口通过。检查加载后 96 个相关节点、163 对引用、12 个模板及四处局部 `icon`。`--cloudweb-view --check-agents` 三层 ok，两代理连接存活，go-service 107/52、cpp-algo 3/11。

静帧按 runner 保存通道读取，隔离控制器在确认后截断后继，14/14 通过。原版两张末帧均未点，新版各点一次 `(1215,652)`、`(1214,665)`。各遮地区、传送文字、按钮、地图标志均零点击。清波寨地图零点击，旧帝江号 `v2_01` 仍点一次。测试副本的任务清单只为两个独立 Start 各提供一个测试入口，各仅启用对应 Start，逐项与原实例 63 项覆盖中的同名值核对，不走调度、整理或循环。三层 7409 / 29 / 66 项另用仓库校验器按 50 项分批通过。

9333 空闲结束后点「知道了」和「开始游戏」。原登录有效，排队后视频 readyState=4，热身 `SceneEnterWorldDijiang` 成功。每次起跑前用该流程回舰并截图核对舰内大世界。按原始失败顺序取谷地 PinkBolete1（14:35:30）和武陵 RedBolete1（14:40:21），武陵末帧来自更晚的 Protocolith2。以下耗时计单点 runner 启动至退出，回舰另计。`--task` 即使动作失败也可能退出 0，验收看 `succeeded`、主进程动作事件及 cpp 导航结果。按键次数不等于背包净增量。

- `pink1`，主进程 2299595，97.43 秒。15:36:02 普通确认图标 0.858006、标题 0.969898、传送 0.999925，15:36:15 世界 0.921128，25.554 定位通过。`AutoCollectValleyIVPinkBolete1Goto` 在设备旁 (529.75,695.72) 停滞 14469 ms，距路点 8.345337，`offroute_wedge_timeout`，0 次采集键，单点失败。4 号转向 14/14 成功，但定位首末之间 17 张截图中位 910 ms，镜头从 317.77° 只转到 30.14°，未对准 103° 路段。
- 只将 `AutoCollectValleyIVPinkBolete1Goto`、`AutoCollectWulingRedBolete1Goto1` 和 `AutoCollectWulingRedBolete1Goto2` 加入适配器现有导航快速截图名单。均为 `MapNavigateAction`，不改转向、路径、采集键或导航外截图。仅显式 `--cloudweb-view` 生效。升级时核对三处动作名称和类型，若上游优化原生取帧，重新比较帧耗时、转向和到达结果再决定是否保留。同步测试 runner 后离线校验 9 个动作的启动及成功、失败退出，加模拟取帧异常回退，共 37/37。静帧 14/14 和代理检查复验通过。
- `pink2`，主进程 2300779，137.65 秒，通过后停测。15:39:50 普通确认 0.858128、标题 0.969948、传送 0.999925。15:40:02 世界 0.915317，定位通过。导航 209 次定位、228 张截图中位 121 ms，4 号转向 190/190。首个「轻红柱状菌」0.998410，8 次 `AutoCollectClickKey` 成功。15:41:21 `route_tail_consumed`，23.346 `AutoCollectValleyIVPinkBolete1End`。按上下文关联按键前 `best.text` 和成功动作，8 次均为轻红柱状菌。
- `red1`，主进程 2301510，142.58 秒，一次通过。15:43:14 首墩控制区普通确认 0.858127、标题 0.998302、传送 0.999926。30.756 世界 0.955228，41.663 和 15:44:11.931 两次 `AssertLocation` 通过。两段导航分别在 15:44:10.659、48.505 `route_tail_consumed`，共 156 次定位，首末定位间 189 张截图中位 118 ms，4 号转向 172/172。`Goto2` 配置 10 个 COLLECT 路点。实际 9 次 `AutoCollectClickKey` 成功，按键前复核为中红柱状菌 8 次（0.998882–0.999660）、萤壳虫 1 次（上下文 22，0.985321）。提示触发与路点并非一一对应，无法证明采尽。15:44:49.346 `AutoCollectWulingRedBolete1End`，两条通过路线各 0 个 `PipelineNode.Failed`。随即停测，未跑完整自动采集。

**未测风险**。谷地 Kalkodendra1、Chrysodendra1、Auronyx1 和武陵 Protocolith2 有旧确认失败证据，未在新版逐点验证。谷地 Kalkonyx1 与 PinkBolete1 共用岩丘通道，后续路线不同。武陵 RubyBolete1、Vitrodendra1/2、Umbronyx1、BloodcapWulingstone1、Bloodcap1、Cosmagaric1/2、TalosCap1、BlightedJadeleaf1、FalseAggela1、CrimsonSpearleaf1、Igneosite1/2、Protocolith1 的选锚和定位仍需各自证据。上述 20 条路线未启用本次快速取帧。跨点残留面板、每 6 条路线整理及最终整理未回归。若再次失败，先分辨普通确认、世界校验和 `Goto`，再决定是否扩展标题或快速截图名单。

## 2026-12-20 余下 20 条路线分组单测

从线上「自动采集」解析 63 项覆盖，启用 22 个 Start，扣除已通过的 PinkBolete1、RedBolete1。按动作和地区分组，组内按实例顺序。分组表是测试范围，实际执行见各组记录。

| 组 | 路线 | 分组依据 |
| --- | --- | --- |
| A | Kalkodendra1、Chrysodendra1 | 谷地 COLLECT，均有独立旧确认失败分数 |
| B | Kalkonyx1、Auronyx1 | 谷地 DIG，分别复用已测岩丘通道和有旧日志的矿区医疗站 |
| C | Vitrodendra1、Vitrodendra2、Bloodcap1、Cosmagaric2、TalosCap1、BlightedJadeleaf1、FalseAggela1、CrimsonSpearleaf1 | 武陵单段 Goto，沿路 COLLECT |
| D | RubyBolete1、BloodcapWulingstone1、Cosmagaric1 | 武陵多段，复核中间定位、转场与采集 |
| E | Umbronyx1、Igneosite1、Igneosite2、Protocolith1、Protocolith2 | 武陵 DIG，Protocolith1 另有上索交互 |

各单点从线上重新复制运行时和资源到隔离 HOME，将分支字典按节点更新到已部署的 66 项上。runner 同步到测试目录后 cmp，使用该目录的 deps。只在副本接口添加一个测试任务，解析结果严格等于目标 Start 和实例中该节点的 enabled=true。独立执行 SceneEnterWorldDijiang 回舰，用起跑截图同时复核 InWorld 和 InDijiangWorld。单点耗时从 runner 启动计到退出，不含复制、代理检查和回舰。按主进程 EventDispatcher 事件核对进世界、定位、导航、采集和 End。按 context_id 和 reco_id 关联 AutoCollectClickKey 与识别结果，DIG 则看实际攻击动作。动作次数不能证明入包数量。证据保存在临时目录 `/tmp/cy20-run/`，按路线和尝试序号分开留存。

### A 组，谷地沿路采集

两条 Start 分别调用 `SceneEnterWorldValleyIVTheHubSouthernMeadows` 和 `SceneEnterWorldValleyIVPowerPlateauEvacuationZone`。从对应的 `SceneEnterMapValleyIVTheHub`、`SceneEnterMapValleyIVPowerPlateau` 到 AnchorWithPick，MapFind 目标分别为 (612.8,968.1)、(649.8,382.1)。旧日志解锁得分 0.963968、0.945048，确认图标 0.858023、0.857996，地区标题 0.969747、0.998570。均在已有地图、图标、地区和「传送」联合守卫范围内。沿用普通确认、SceneWaitLoadingExit 和 MapTeleportSuccess。没有改阈值、ROI 或路径。

- Kalkodendra1 两次 AssertLocation 分别接 NAVMESH 和 10 个 COLLECT。后段按 RedBolete1 同类密集路点启用快速取帧。Chrysodendra1 仅一次定位，NAVMESH 接 8 个 COLLECT，按定位框中心到各目标折线约 116.8 单位，沿用 PinkBolete1 的处理。
- Kalkodendra1 第 1 次，进程 2303678，88.20 秒失败。起跑世界和控制枢纽 0.946358、0.925493。确认图标 0.858171、标题 0.970641、传送 0.999926，世界 0.941119。15:58:43 定位通过，首段单目标约 19.4 单位，先用原生截图。起点 (612.18,971.25) 得 0.873，镜头 17.95°，首个目标方向 235°。4 号 14/14 成功，16 帧中位 861 ms，末次 (612.00,967.57) 得 0.883，镜头 304.79°，截图仍显示休整和仓储管理。15:59:08 `Goto1` 报 `offroute_wedge_timeout`，停滞 13888 ms，距当前路点 5.714775，偏航 96.37°，采集键 0。由此仅给该短段补开快速截图。
- Kalkodendra1 第 2 次，进程 2304323，117.32 秒通过。确认图标 0.858056、标题 0.969408、传送 0.999926，世界 0.921196。16:02:34 和 54 两次定位通过，首段从首定位到 Finished 的 50 帧中位 119.5 ms。全程 153 次定位，171 帧中位 122 ms，4 号 176/176。两段 route_tail_consumed，末次 (605.74,990.57) 得 0.860，晶化多齿叶 8 次按键成功，0.999622–0.999808。16:03:31 到 End。
- Chrysodendra1 第 1 次，进程 2305004，166.88 秒通过。确认图标 0.858148、标题 0.998579、传送 0.999926，世界 0.914035。16:05:49 定位通过，286 次定位，306 帧中位 116 ms，4 号 330/330。末次 (712.05,373.32) 得 0.848，纯晶多齿叶 8 次按键成功，0.999571–0.999780。16:07:26 route_tail_consumed 后到 End。两条通过记录均无 PipelineNode.Failed。

初版和补开 Goto1 后各验一次。严格 JSON、仓库采集与覆盖 schema、合并包和接口通过，检查 82 个节点、150 对引用。两轮各 12/12 静帧通过，两张舍得亭面板各点击一次，分别遮挡标题、传送文字、图标或地图标志后零点击，清波寨总览零点击，帝江号正例一次。快速取帧名单 9 → 10 项，逐项模拟启动、嵌套采集键、成功和失败退出。双模式代理均三层 ok，go-service 107/52、cpp-algo 3/11 均在线。

合并上游时核对这三段完整动作名、MapNavigateAction 类型、定位分段和路线。仅显式 --cloudweb-view 且命中名单内动作时启用，嵌套采集识别也会取 JPEG。若分段变化或原生截图提速，按同一首段帧耗时、设备旁脱离情况、定位与按键 OCR 重新判断，删除不再需要的名单项。

### B 组，谷地矿点

Kalkonyx1 沿用 PinkBolete1 的 TheHub / RockhillPassage（原 MapFind 0.934839、图标 0.858006、标题 0.969953）。Auronyx1 为 OriginLodespring / MiningAreaClinic（0.960479、0.858124、0.966554）。从 Start 进入各自 SceneEnterWorld、SceneEnterMap 和选锚，继续复用普通确认及加载后的世界校验。两条 Goto 路径逐项比对 fork 与线上相同。按定位框中心到各路点的折线估算，Kalkonyx1Goto 79.5 单位，Auronyx1Goto1/2 原为 144.1 和 105.3 单位。三段均为长距离 MapNavigateAction，加入快速截图。DIG 按 `AutoCollectDigStart → DigFirst → DigSpace → Dig → DigEnd` 计完整组数，首尾两次攻击不代表实际掉落。

- Kalkonyx1 第 1 次，进程 2306126，229.02 秒通过。确认图标 0.858129、标题 0.969954、传送 0.999925，世界 0.960023。16:11:33 定位通过，376 次定位，末次 (533.116,756.998) 得 0.897。388 帧中位 119 ms，4 号 431/431。5 组 DIG 完整，16:14:05 route_tail_consumed，Wait10sec 后 16:14:15 到 End。
- Auronyx1 第 1 次，进程 2307104，232.84 秒失败。确认图标 0.858152、标题 0.966593、传送 0.999925，世界 0.959960，AssertLocation1 通过。253 次定位，268 帧中位 118 ms，4 号 278/278。16:17:03.440 在 (1039.27,363.99) 得 0.829，镜头 345.97°。西侧通道路点 (1033.625,361.125) 到 (1025.875,361.125)，实际北冲至 (1032.56,357.31) 得 0.844，转西后卡在 (1029.94,358.28)。重规划后又回到 (1029.97,358.32) 得 0.845，末帧面对金属墙角。16:19:05 Goto1 报 dwell_watchdog，未到第二次定位，DIG 0 组。
- 只覆盖 `AutoCollectValleyIVAuronyx1Goto1`。原 AssertLocation1 校验谷地矿区后再要求 InWorld。将上述实测转角设为中途 NAVMESH 目标，在此 HEADING 对准西侧通道路点，保留后续两个原目标、AssertLocation2 和 Goto2。第 2 次，进程 2308371，242.80 秒通过。确认图标 0.858152、标题 0.966534、传送 0.999926，世界 0.960866，新增守卫 0.958889。16:23:49 定位通过，16:24:24 已执行转向，目标 275°，实际约 278.88°。16:24:38 第二定位通过，两段 route_tail_consumed。453 次定位，末次 (980.80,389.813) 得 0.865，457 帧中位 118 ms，4 号 438/438。6 组 DIG 完整，Wait10sec 后 16:26:37 到 End。两条通过记录均无 PipelineNode.Failed。

初版 84 节点、152 对引用，确认回放 12/12。加转向后合并 67 项，复核 Auronyx1 相关 70 节点、126 对引用和加载后路径、动作类型及后继。回放 15/15，矿区末帧世界 0.956767，两张地图拒绝。两版均通过严格 JSON、schema、快速取帧开关和双模式代理检查。后续合并注意 path 数组整体替换，须比对谷地坐标、网格版本、原目标和两个定位框，保留新上游的必要动作。若上游改道，先用原路线复测墙角，再决定是否删除该覆盖。同步检查三段名单及 DIG 的动作链。

### C 组，武陵单段 COLLECT

旧两轮只有上游面板残留后的 SceneAnyEnterWorld 超时，未取得本组独立进图失败证据。逐条核对 Start → SceneEnterWorld 对应锚点 → SceneEnterMap 对应地区 → MapFind → 普通确认 → 世界校验 → AssertLocation → Goto → End。沿用现有标题、图标和传送文字守卫。按表序，从定位框中心起的原路径折线约 78.6、137.4、153.3、65.1、82.4、112.6、158.7、60.8 单位，每条都有 NAVMESH 和 8–10 个 COLLECT，对应 PinkBolete1 的长导航类型。仅这八个单段 Goto 加入快速取帧。

下表分数与动作取各自通过轮，按尝试先后列秒数。全部通过原定位、route_tail_consumed 和 End，无 PipelineNode.Failed。普通确认「传送」0.999925–0.999930。

| 路线 / 锚点 | 次数和用时（秒） | 确认图标 / 标题 / 世界 | 定位次数，末次坐标和得分 | 采集键及文字最低分 | End |
| --- | --- | --- | --- | --- | --- |
| Vitrodendra1 / 孤喉泽 | 2，204.76、144.73 | 0.858158 / 0.943508 / 0.956969 | 193，(833.22,1849.43) 0.898 | 至晶多齿叶 8，0.992717 | 16:39:09 |
| Vitrodendra2 / 摘菱屿 | 2，176.76、139.24 | 0.858146 / 0.997870 / 0.954796 | 179，(941.22,2515.20) 0.868 | 至晶多齿叶 5，0.999363 | 16:48:54 |
| Bloodcap1 / 栖云林地 | 1，167.40 | 0.858173 / 0.936722 / 0.953849 | 274，(602.91,2471.15) 0.837 | 血菌 8，0.999762，灼壳虫 1，0.998415 | 16:52:38 |
| Cosmagaric2 / 污水处理区 | 2，112.41、160.82 | 0.858038 / 0.957072 / 0.865589 | 252，(1184.07,1537.66) 0.826 | 星门菌 8，0.999768 | 17:01:16 |
| TalosCap1 / 雾凇山谷东侧 | 1，142.94 | 0.858056 / 0.954214 / 0.956576 | 195，(1757.90,1014.16) 0.881 | 塔罗斯菌 7，0.999815 | 17:04:38 |
| BlightedJadeleaf1 / 天井院 | 1，150.74 | 0.858134 / 0.997771 / 0.957358 | 186，(1026.61,1707.92) 0.894 | 受蚀玉化叶 8，0.999636 | 17:08:04 |
| FalseAggela1 / 待修缮区 | 2，125.76、178.78 | 0.858150 / 0.997848 / 0.950614 | 268，(900.21,1521.32) 0.638 | 岩天使叶 8，0.998001 | 17:17:00 |
| CrimsonSpearleaf1 / 前哨基地 | 1，141.70 | 0.858133 / 0.998594 / 0.953143 | 126，(1189.42,575.17) 0.825 | 红矛叶 8，0.900166 | 17:20:21 |

四次首测失败都已进世界且通过定位，失败动作均为对应的 `AutoCollectWuling<路线>Goto`。仅对这四个动作补 InWorld 守卫和局部路径。未改原高度、采集坐标、顺序及严格到达标记。

- Vitrodendra1 首轮世界 0.955901，实际定位 (802.55,1894.53) 在原框内。初始镜头 307.65°，目标 40°，起步偏出至 (805.61,1885.04) 得 0.865。最后在平台下水中 (813.43,1895.15) 得 0.858，dwell_watchdog，0 键。按首轮规划在 ZONE 后插入指向 (804.375,1892.375) 的 HEADING。第二轮加载了该目标，bootstrap 动态路径使用 continue_index=2，首步仍偏 92.33°，没有独立 Heading-only 完成事件。一次通过尚不能证明起步前已转正或排除原路线波动。
- Vitrodendra2 首轮世界 0.954950，3 次至晶多齿叶 0.999456–0.999693。折返目标 (942.25,2521.72) 时仍向东至 (948.48,2522.14) 得 0.885。水边末次 (947.79,2522.60) 得 0.868，dynamic_recovery_timeout，停滞 30208 ms。在第 4 和第 6 个 COLLECT 前分别 HEADING 对准该点。第二轮两次目标 25°、281°，实际 20.52°、284.36°。
- Cosmagaric2 首轮世界 0.865049，规划北行 x=1208.625，实测 (1205.10,1546.13) 得 0.800，末帧贴墙 (1207.17,1548.17) 得 0.806，offroute_wedge_timeout，0 键。将原规划 (1208.625,1550.125) 设为中间 NAVMESH 目标，HEADING 对准 (1208.625,1544.125)，复测目标 7°、实际 8.20°。
- FalseAggela1 首轮世界 0.952304，在 (962.63,1566.10) 得 0.833，向东北行进前绕回南侧。末次 (965.58,1577.36) 得 0.859，offroute_wedge_timeout，偏航 −139.69°，0 键。用原规划 (965.125,1568.875) 停转，HEADING 对准 (971.625,1560.375)，复测目标 45°、实际 43.91°。

初版及四次修改后均通过严格 JSON、schema、快速取帧开关、双模式代理和引用检查。150 节点，294 → 298 对引用。回放分别通过 15、18、21、24、27 例。末版合并 71 项，四个新守卫在各自失败末帧得 0.950972、0.949742、0.957538、0.961744，均拒绝舍得亭和清波寨地图。合并上游时逐条重建完整 path 数组，检查目标楼层、坐标、strict 和 Goto 名称。尤其核对新版对首个 HEADING 的展开，复验孤喉泽平台出口和摘菱屿水边，若原生规划已稳定则去掉对应覆盖。

### D 组，武陵多段与升降索

旧两轮在 SceneAnyEnterWorld 等待，未到各自传送面板。各 Start 独立进入景玉谷踩道、武陵城界石坪、武陵城孤喉泽，沿用对应地图、选锚、普通确认及世界校验。初版按长距离或密集采集开启以下快速取帧。RubyBolete1 的 Goto1、2、2b、3 为进场、8 点采集、四目标转场和另 8 点采集。BloodcapWulingstone1 的 Goto1、2、GotoFindLine4、Goto5 为约 170 单位进场、9 点采集、双目标升降索接近和 6 点 DIG。Cosmagaric1 的 Goto1、2 为约 54 单位进场和 8 点采集。未把 SubTask、使用按钮或等待加入名单。

- RubyBolete1 一次通过，296.07 秒，进程 2319836。确认图标 0.858207、标题 0.946265、世界 0.957145。3 次定位断言，4 段成功，601 次定位，末次 (983.55,2225.90) 得 0.830。重红柱状菌 14 次，0.997949–0.999717，荆刺芽针 1 次，0.998847。17:29:13 到 End。
- BloodcapWulingstone1 第 1 次 319.13 秒，世界 0.945294，定位通过。首段西侧折返从 (600.02,1542.46) 得 0.839 越过转角，继而在 (615,1560.72) 得 0.837 仍回追 (608.125,1554.875)。多次折返后停在花坛墙角 (616.21,1543.86) 得 0.803，Goto1 dwell_watchdog，采集 0。仅给该段增加 InWorld，按原规划在 (600.375,1545.625)、(613.125,1564.875)、(637.375,1563.375) 依次停转向南、向东、向北，保留原 (650,1404.52)。
- 第 2 次 499.05 秒，世界 0.946499，前三个转向完成。血菌 7 次，0.999740–0.999890。使用升降索 0.999776，FindButtonUsing 动作成功。Goto3 原生截图 87 帧中位 892 ms，两次跳跃后绕行失败，最终通过 AssertLocation5。Goto4 实际规划 20 个点，94 帧中位 836.5 ms。设备交互等待超时后已恢复世界，随后两次 offroute_wedge 重规划仍在 (684.12,1341.37) 得 0.883，dynamic_recovery_timeout，DIG 0 组。因此补开 Goto3、4 快速截图。
- 第 3 次 407.73 秒通过，进程 2324799。图标 0.858150、标题 0.997805、世界 0.944868。5 次定位断言，800 次定位，末次 (646.212,1329.286) 得 0.887。血菌 1 次 0.999965，使用升降索 0.999819，17:54:38.556 动作成功。Goto3、4 期间分别 23 帧中位 120 ms、44 帧中位 123 ms。6 组 DIG 完整，Wait10sec 后 17:56:18 到 End。前次已拾取过血菌，两次分开计。
- Cosmagaric1 一次通过，161.88 秒，进程 2326528。图标 0.858158、标题 0.942403、世界 0.955384。两次定位断言和两段导航通过，232 次定位，末次 (761.93,1847.85) 得 0.855。星门菌 8 次 0.999763–0.999917，17:59:58 到 End。三条通过轮均无 PipelineNode.Failed。

三版严格 JSON、schema、开关和双模式代理检查通过，110 节点，195/196/196 对引用，回放 27/27、30/30、30/30。界石坪首轮末帧 InWorld 0.957510，两张地图拒绝。合并上游需重建首段 path，核对地形、转角和完整目标，检查 Goto2b、GotoFindLine4 命名及动作类型。升降索 SubTask 允许继续，务必复核使用动作、后段断言和 DIG，避免仅凭总任务成功判定。

### E 组，武陵矿点与研发中心滑索

各 Start 调用对应锚点的 SceneEnterWorld，沿用对应地图、选锚、普通确认与世界校验，再进入原定位、导航、DIG、Wait10sec 和 End。前四条旧日志只有 SceneAnyEnterWorld 的继发超时。舍得亭旧 MapFind 0.928935，图标 0.858191、标题 0.997061，已有确认回退覆盖。初版仅启用聚宝窟和孤喉泽长距离进场、孤喉泽 10 点 DIG、清波寨和舍得亭长导航、研发中心滑索后的 RUN 和 8 点 DIG。两个待定段按各自首测决定。

- Umbronyx1 / 聚宝窟南侧。第 1 次 157.28 秒，世界 0.956823，两次定位过。约 14 单位的 Goto2 用原生截图，30 帧中位 876.5 ms。设备恢复后两次跳跃和绕行，末次 (790.79,2318.75) 得 0.813，偏航 −178.31°，dynamic_recovery_timeout，DIG 0。18:05:34 原导航器执行共享设备删除确认（设备面板和共享删除模板命中后点击黄钮），只证实动作，未核实设备最终状态。此分支未修改，现场可能变化。补开 Goto2 快速截图后第 2 次 199.36 秒通过。图标 0.858133、标题 0.998134、世界 0.956971。两段完成，276 次定位，末次 (794.607,2322.637) 得 0.876，6 组 DIG，18:11:43 到 End。
- Igneosite1 / 孤喉泽。第 1 次 250.81 秒通过。图标 0.858118、标题 0.997887、世界 0.957287。两次断言、373 次定位，末次 (938.507,1953.367) 得 0.818，10 组 DIG，18:16:53 到 End。
- Igneosite2 / 清波寨主寨。第 1 次 147.09 秒，世界 0.961734，定位通过。原规划向东转，实际越过路口至 (1445.90,2550.40) 得 0.821，末帧贴岩壁 (1429.36,2543.93) 得 0.841。Goto 报 offroute_wedge_timeout，0 组。只覆盖该 Goto，保留原定位，加 InWorld（首测末帧回放 0.958236）及原规划 (1441.875,2544.375) 到 (1448.125,2544.875) 的停转。第 2 次 292.25 秒，世界 0.962778，目标 98°、实际 96.74°，通过该弯。18:25:59 在 (1451.65,2639.13) 得 0.843，随后冲至 (1446.88,2631.84) 得 0.865，黑屏重定位后触发落水恢复，末次 (1449.08,2645.02) 得 0.835，river_fall_recovery_timeout，0 组。按原河岸路点再加 (1451.625,2639.125) 至 (1455.125,2633.625) 的停转。保留原高度 330.11 和全部采矿点。第 3 次 280.92 秒通过，图标 0.858133、标题 0.919540、世界 0.961913。两次转向实际 100.92°、41.10°。542 次定位，末次 (1421.406,2609.797) 得 0.814，8 组 DIG，18:35:20 到 End。
- Protocolith1 / 研发中心顶层西侧。第 1 次 149.91 秒，图标 0.858172、标题 0.998665、世界 0.954199。Wuling_L8_382 断言 (140.36,272.18)，首定位 0.801，规划起点换算至 Wuling_Base (1548.36,528.18)。GotoInteract 实际需绕行，53 帧中位 868 ms，末次楼层定位 (167.36,242.28) 得 0.824，dynamic_recovery_timeout，0 组。补开该段快速截图，保留原使用文字、跨层坐标和交互。第 2 次 268.07 秒通过，进程 2335082。图标 0.858172、标题 0.998650、世界 0.954177。楼层断言 (140.35,272.19)，在 Wuling_Base 按原 (1598,538.13) 导航，不直接用楼层坐标计算平面距离。使用 OCR 0.999842，18:44:19.607 MapNavigatorInteract 按 F 成功，随后记录 async_interact_completed。两段均 route_tail_consumed，保留主段 target_tier。全程 453 帧中位 117 ms，434 次定位，末次 (184.39,273.54) 得 0.865，8 组 DIG，18:46:11 到 End。
- Protocolith2 / 舍得亭。第 1 次 205.39 秒通过，进程 2336106。图标 0.858172、标题「祀的画」0.997054、世界 0.959892。18:48:36 通过定位断言。245 帧中位 116 ms，243 次定位，首个 (2485.86,756.57) 得 0.833，末次 (146.474,150.856) 得 0.864。8 组 DIG，18:50:25 进入 Wait10sec，18:50:35 到 End。

E 组五版均通过严格 JSON、schema、代理、开关和引用检查。各 140 节点，引用对数 263、263、264、264、264，静帧回放通过 30、30、33、33、33 例。清波寨新增 InWorld 在两张地图上均拒绝。合并上游需从新版完整 path 重建清波寨两处转角，核对网格、高度、原始 DIG 坐标与顺序。复查研发中心楼层转换、滑索交互与段名，核对快速取帧名单仍限于对应的 MapNavigateAction。原导航器的共享设备处理需单独审查，全部单测主日志中只在 Umbronyx1 第 1 次发现删除确认点击成功，无法据此判定设备是否删除或影响范围。


## 2026-12-23 自动采集仓库快速存放后的鼠标复位

2026-12-23 16:16 采集岗两轮都在最开头失败，未进入任何采集路线。第 1 轮 16:27:36–16:30:59（日志 `/tmp/mxu_collect_20261223_162736_r1.log`），第 2 轮 16:36:08–16:38:29（`/tmp/mxu_collect_20261223_163608_r2.log`），调试日志 `maafw.log` 窗口 16:27:40–16:31:00、16:36:12–16:38:30。两轮均为 `StashBackpackStashQuickSubTask` 成功后，`StashBackpackUsableItemsLimitedSubTask` 的 `StashBackpackUsableItemsStoreFull`、`StashBackpackUsableItemsStorage`、`StashBackpackSort` 反复识别失败约 2 分钟，最终 `StashBackpackUsableItemsLimitedQuickMoveKeyUp` recognition_timeout，画面停在武陵仓库，后续 `StashBackpackEnterSuccess` action_failed。

根因是 `StashBackpackUsableItemsLimitedQuickMoveKeyUp` 的 `MouseMoveResetAnchor` 把鼠标复位到 (0,0)，该点不在游戏输入层；复位后下一次 Shift 单击退化成普通单击，物品未入仓，点击到 20 次上限后物品详情遮住排序按钮。

改动只在 `CyanCloudWeb.json`（45 键，合并后 83 节点），runner 未改：

- 覆盖 `StashBackpackUsableItemsLimitedQuickMoveKeyUp` 的 `anchor.MouseMoveResetAnchor` 为 `__CloudWebStashBackpackMouseReset`。
- 新节点 `__CloudWebStashBackpackMouseReset` 复用 `InDijiangDepot` 双标题守卫，`TouchMove` 到标题栏空白 (440,140)，并把 `anchor.MouseMoveResetAnchor` 置空清锚。

离线验证：合并 83 项 schema 零错误；`--check-agents` 三层资源 ok，go-service 107 actions / 52 recos，cpp-algo 3 actions / 11 recos。

实机副本测试 r1（`/tmp/maaend-test-20261223-173644-inrv/r1`，17:44:51–19:10:05，exit 1，5114 秒）：`StashBackpackSubTask` 5 次全部通过（17:45:54、18:07:40、18:31:33、18:51:50、19:10:02），仓库卡点消失。整轮 AutoCollect 仍未通过：24 条路线 18 条 Start 成功、6 条失败（`AutoCollectValleyIVKalkodendra1Start`、`AutoCollectWulingRedBolete1Start`、`AutoCollectWulingBloodcapWulingstone1Start`、`AutoCollectWulingBloodcap1Start`、`AutoCollectWulingCosmagaric2Start`、`AutoCollectWulingProtocolith1Start`，均为对应 Goto action_failed），另有 `__MapNavigatorObstacleDevice_InteractPost` recognition_timeout 2 次，最后 `AutoCollectFinish`（FailureCollectorFinish）action_failed。以上 6 条路线失败与本次改动无关，尚未修复；本次未部署线上。

合并上游时核对 `StashBackpackUsableItemsLimitedQuickMoveKeyUp` 的 anchor/JumpBack 清锚协议、`InDijiangDepot` 识别与标题栏布局，以及 (440,140) 落点。若上游已适配鼠标复位，复测后可移除该覆盖。
