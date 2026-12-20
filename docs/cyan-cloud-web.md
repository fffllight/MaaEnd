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
