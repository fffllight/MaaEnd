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
