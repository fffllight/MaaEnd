# MaaEnd 云网页版问题收集单（tavern 实测，2026-12-20）

维护目标：建我们自己的 MaaEnd fork 分支（`cyan/cloud-web-fixes`），在不影响 PC 版默认行为的前提下，
优先在 `resource_cloud_web` 里加覆盖节点修复云网页版（9333 Chrome，1280x720）下的识别失败。
本地运行环境：tavern（无桌面 Ubuntu），MaaEnd v3.7.0-beta.1（release 包，无 .git），
runner 在 ~/.local/share/alma/workspaces/default/maaend-runner.py，日志 /home/ssccu/maaend/data/debug/maafw.log。

## 实测失败清单（全套日常 12 项，2026-12-19 04:05 与 2026-12-20 04:05、06:44 三轮结果高度一致）

稳定 7 成功：DijiangRewards、VisitFriends、CreditShoppingN2、SellProduct、AutoStockpile、DailyRewards、EnvironmentMonitoring
稳定 5 失败（云网页版）：

1. **GiftOperator** — `GiftOperatorGoToDijiang action_failed`
   子节点 `__ScenePrivateMapUnknownEnterWorldDijiang0Try1` recognition_timeout。
   该节点：TemplateMatch `SceneManager/MapDijiang/Dijiang0Center.png`，roi=[100,100,1080,520]，threshold=0.9。
   失败截图停在「协议传送点 / 帝江号」地图界面（/tmp/mxu_daily_01_GiftOperator.png）。

2. **DeliveryJobs** — `DeliveryJobsInCargoPackGoods recognition_timeout`
   该节点 OCR 期望「货物装箱」，roi=[20,1,391,54]（贴边小 ROI）。失败截图里 tesseract 能读到「货物装条」类文字，
   怀疑云网页版渲染缩放/裁剪使 Maa OCR 在该 ROI 命中失败，或 UI 位置与 PC 版不同。

3. **TrialOfSwordmancy** — `TrialOfSwordmancyQuickTeleportSelect` action_failed / recognition_timeout
   And + QuickTeleportButton 反复点击。失败截图停在「协议传送点 / 藏剑谷」地图界面。

4. **AutoEcoFarm** — `__AutoEcoFarmEnterSisPaintingMap action_failed`
   子任务 SceneEnterMapWulingSisPainting，卡 `__ScenePrivateMapAnyEnterMapOverview recognition_timeout`。

5. **ResourceRecycleStation** — `ResourceRecycleClickReminderWuling recognition_timeout`
   OCR「事务提醒」，roi=[14,26,131,69]（左上角小 ROI），12-19 曾成功、12-20 两轮失败，具波动性。

以上节点全部只定义在基础 `resource/pipeline/nodes.json`；`resource_cloud` / `resource_cloud_web` 无覆盖。
假设（待验证）：云网页版 1280x720 的画布缩放、视频压缩、UI 元素位置与 PC 版有差异，
小 ROI 的 OCR 节点和 threshold=0.9 的模板匹配最先受影响。

## 进世界循环空转（2026-12-20 07:05 续跑轮实测）

- 续跑轮起点状态为武陵侧大世界，GiftOperator 的 `SceneEnterWorldDijiang -> SceneAnyEnterWorld`
  反复循环约 17 分钟才以 action_failed 结束；随后 DijiangRewards 同样卡在
  `SceneAnyEnterWorld / __ScenePrivateAnyExit` 循环（13 分钟、AnyExit 识别 3168 次、整轮循环 1253 次）未自行结束，已人工停掉续跑。
- 问题：进世界子任务缺少总超时/退避，地图传送失败时可能长时间空转（12-19 的 EnvironmentMonitoring 也有约 12 分钟地图空转才失败）。
- 建议：给 SceneAnyEnterWorld 等公共子任务加全局尝试上限，失败后主动回大世界并让任务以明确 reason 结束。

## VisitFriends 后卡在访客模式（2026-12-19、12-20 凌晨岗均复现）

- VisitFriends 成功结束后停在访客模式（「正在拜访 / 访客终端 / 结束拜访」），其后任务在访客模式里批量失败。
- 现行 workaround：长按 F → 结束拜访 → 返回帝江号 → 确认弹窗（cron 岗 2b 已写成正式规则，altitude ~850,487 @1280x720）。
- 建议自动化内修复：VisitFriends 结束后自动执行结束拜访流程，不依赖人工/会话介入。

## 云游戏空闲自动结束无自愈（2026-12-20 06:40 实测）

- 9333 页面长时间未操作后弹「由于您长时间未操作，本次游戏已自动结束」+「知道了」按钮，游戏画面变黑。
- runner / warmup 目前不处理该弹窗：点「知道了」回官网首页（通行证 UID 仍登录态可见）→ 点「开始游戏」重进云游戏即可恢复（已手动验证，按钮坐标可用 DOM 定位，勿用 chrome-cdp.mjs 坐标）。
- 建议：启动前检查 DOM 文案，命中该提示时自动点掉并点开始游戏，等 video readyState=4 再热身。

## 工具坐标不一致

- `~/.local/bin/chrome-cdp.mjs` / `chrome-shot.mjs` 会强制 Emulation 视口 1280x600，
  而游戏真实视口与 MaaEnd 截图基准是 1280x720，按 600 高截图点游戏内按钮会全部点偏（06-20 凌晨已踩坑）。
- 建议：工具统一 1280x720，或在脚本输出中显式警告当前视口。

## 版本日历文档不在发布包内

- `/home/ssccu/maaend/版本日历-抓取方式.md` 不在 MaaEnd-linux 发行包里，每次升级覆盖目录后丢失，
  需手动从旧备份拷回（已发生过）。建议：我们的分支里纳入该文档并在升级脚本中自动恢复。

## 升级通道含 beta

- 03:50 岗按 releases.atom 首个 release 自动升级，2026-12-20 升到 v3.7.0-beta.1（验证通过）。
- 若只想要正式版，建议通道过滤 -beta/-rc；目前保持自动跟随 release 首位，行为已确认。

## 登录态（已知限制，非缺陷）

- 云游戏网页登录无「记住密码」项，靠浏览器 cookie；掉登录时按 ~/.config/endfield/account.txt（600 权限）手动密码重登，
  出现验证码必须停下找人。9333 专用 Chrome profile 已登录即可长期复用。

## 证据位置

- runner 日志：/tmp/mxu_daily_run1.log（06:44 轮完整结果）、/tmp/mxu_daily_run2.log（续跑轮，人工停掉）
- 失败/状态截图：/tmp/mxu_daily_*.png、/tmp/mxu_after_r1.png、/tmp/mxu_r2_stuck.png
- Maa debug：/home/ssccu/maaend/data/debug/maafw.log 及轮转 .gz（单轮约 12MB）、on_error 诊断截图
- 每日运行结论：~/.config/alma/memory/2026-12-20.md、2026-12-19.md
