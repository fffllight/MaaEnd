<!-- markdownlint-disable MD033 MD041 -->
<p align="center">
  <img alt="LOGO" src="./docs/images/MaaEnd-Tiny-512.png" width="256" height="256" />
</p>

<div align="center">

# MaaEnd · 云网页版修复分支

_专注于 Linux 平台《明日方舟：终末地》云网页版的自动化修复与适配_

[![license](https://img.shields.io/github/license/MaaEnd/MaaEnd)](https://github.com/MaaEnd/MaaEnd/blob/v2/LICENSE)

</div>

## 这是什么

这是 [MaaEnd](https://github.com/MaaEnd/MaaEnd) 的个人维护 fork。当前分支 `cyan/cloud-web-fixes` 只做一件事：**让 MaaEnd 在 Linux 无桌面环境里、通过浏览器运行的终末地云网页版（云游戏网页端）上稳定执行日常任务**。

上游 MaaEnd 面向本地客户端（Windows / macOS / Linux / Android）开发。云网页版的画面经过视频压缩、输入走浏览器通道，在识别分数、转向控制、界面时序上都与本地客户端不同，上游任务在云端会稳定地失败在同一批节点上。本分支不改上游的任务逻辑，只在云网页资源层（`resource_cloud_web`）做定向修复与适配。

- 上游仓库：<https://github.com/MaaEnd/MaaEnd>
- 当前跟随的上游版本：**v3.7.0**（上游发布新版后经评估、模拟验证才合并，不自动跟进）
- 运行环境：Linux 无桌面主机 + Chrome（CDP 9333），画面基准 1280×720

## 维护范围

本分支只维护以下任务在云网页版下的运行，其余上游任务不在维护范围内、云端能否运行不做保证。

每日 04:05 定时运行的「全套日常」（另含启动云网页版的前置项），共 13 项：

| 任务 | 说明 |
| --- | --- |
| `GiftOperator` | 赠送干员礼物 |
| `DijiangRewards` | 基建任务 |
| `VisitFriends` | 拜访好友 |
| `CreditShoppingN2` | 信用商店 |
| `DeliveryJobs` | 转交委托 |
| `SellProduct` | 出售产品 |
| `AutoStockpile` | 自动囤货 |
| `AutoEssence` | 基质刷取 |
| `TrialOfSwordmancy` | 选剑演武 |
| `DailyRewards` | 日常奖励领取 |
| `EnvironmentMonitoring` | 环境监测 |
| `AutoEcoFarm` | 生态农场 |
| `ResourceRecycleStation` | 资源回收站 |

另有「自动采集」（`AutoCollect`，周日、周四 00:00 运行；当前保持暂停，恢复等 Sun 发话）同在维护范围内。

## 与上游的差异

全部差异集中在云网页侧，不影响 PC 版默认行为：

- **云网页覆盖节点**（`assets/resource_cloud_web/pipeline/CyanCloudWeb.json`）：对压缩画面下识别分数不足的节点做定向兜底——主要是 0.9 高阈值的白色确认/传送类模板，改为「原识别优先 + 小范围低阈值回退」的组合；导航类动作补快速 JPEG 取帧名单。
- **云网页控制器适配**（cpp-algo 侧）：浏览器输入后端的相对移动转发、指针锁定、水平增益修正；转向命令必须经云网页视图通道下发，缺失时角色只能直行、需转弯的寻路必然失败（这是本分支定位到的影响面最大的一个根因）。
- **专用 runner**（`tools/cyan/maaend-runner-cloudweb.py`）：云网页版的启动与单项/全套运行入口，含 `--cloudweb-view` 视图接入与 agent 注册自检（`--check-agents`）。
- **场景保护**：进世界 Esc 次数上限、访客收尾确认等针对云端时序的保护节点。

已修复并实机验证的典型问题：环境监测的快速传送两步识别、基质刷取的寻路转向与「开启挑战」按钮识别、信用商店与货物装箱的确认按钮回退等。逐项的问题定位与证据见 [PROBLEMS.md](PROBLEMS.md) 与 [docs/cyan-cloud-web.md](docs/cyan-cloud-web.md)。

## 维护方式

- 日常由脚本定时运行；失败项生成交接单，逐项定位、最小改动修复、实机单项验证通过才算关闭，不整套重跑碰运气。
- 上游升级走「评估 → /tmp 隔离模拟 → 验证通过才上线，随时可回滚」的流程，云网页覆盖在每次升级后重新合并核对。
- 本分支的提交只动云网页侧文件（`assets/resource_cloud_web/`、`tools/cyan/` 与相关文档），上游基础资源保持原样。

## 说明

- 本仓库为个人维护的非官方 fork，与上游 MaaEnd 团队及游戏官方无关；游戏相关素材版权归其权利方所有。
- 许可证与上游一致，见 [LICENSE](LICENSE)。上游的使用文档、功能列表与下载方式见 [MaaEnd 官网](https://maaend.com/) 与上游仓库 README。
