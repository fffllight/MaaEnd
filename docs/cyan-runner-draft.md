# tavern 外部脚本草案

仅为代码草案，未修改线上文件，未连接浏览器，全部待实测验证。适用于 `https://endfield.hypergryph.com/cloud` 的 9333 专用实例。现有 `__ScenePrivateCloudWebRetry` 处理部分官网画面，runner 跳过启动预任务，不能保证进入该分支。拟把检查放到 Endpoint 热身之前。

## #8 空闲结束后的单次恢复

在 `maaend-runner.py` 的 `elif args.endpoint and not args.check_agents` 分支，选定 `target` 后、构造 `BrowserController` 前插入。只给目标端口启用，不在 `--check-agents`、列页或 Launch 分支运行。热身失败直接停止本轮。若现有调度已单独调用 warmup，应合并成一次。

```python
if args.endpoint.rstrip('/') == 'http://127.0.0.1:9333':
    try:
        subprocess.run(
            ['node', str(Path.home() / '.local/bin/maaend-warmup.mjs'), '9333', target],
            timeout=240, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        print('云端热身失败，停止本轮并检查页面状态', file=sys.stderr)
        return 2
```

`maaend-warmup.mjs` 复用原 WebSocket 与 `call`。替换原来取第一个 page 的代码，显式绑定 runner 的目标。单独调用未传 ID 时只允许唯一匹配。下列 `isCloudPage` 同样用于两个截图和点击工具。

```js
function isCloudPage(p) {
  if (p.type !== 'page') return false;
  const url = new URL(p.url);
  return url.origin === 'https://endfield.hypergryph.com' && /^\/cloud\/?$/.test(url.pathname);
}
const target = process.argv[3];
const matches = pages.filter(p => isCloudPage(p) && (!target || p.id === target));
if (matches.length !== 1) throw new Error('目标云游戏页面不唯一或已关闭');
const page = matches[0];
```

在 `call` 定义后、`Page.captureScreenshot` 之前运行。每次重新查找可见 DOM，防止导航后旧元素失效。按钮结构尚无保存的 DOM 样本，选择器与视频尺寸检查需现场核实。只回传状态码，不输出页面正文。保留原截图作为首帧热身，截图超时或异常应返回非零退出码。把 WebSocket 关闭放到 `finally`，并在原 `call` 收到响应时清除定时器，避免成功后空等。

```js
function probe(phase) {
  const visible = e => e.getClientRects().length && getComputedStyle(e).visibility === 'visible';
  const text = document.body?.innerText || '';
  if (/其他设备登录|异地登录|验证码|请输入手机号|密码登录/.test(text)) return 'manual';
  if (innerWidth !== 1280 || innerHeight !== 720 || devicePixelRatio !== 1) return 'viewport';
  const click = label => {
    const buttons = [...document.querySelectorAll('button,[role="button"],a')]
      .filter(e => visible(e) && !e.matches(':disabled,[aria-disabled="true"]') && e.innerText.trim() === label);
    if (buttons.length !== 1) return false;
    buttons[0].click();
    return true;
  };
  if (text.includes('由于您长时间未操作，本次游戏已自动结束')) {
    if (phase === 'initial' && click('知道了')) return 'dismissed';
    return 'wait';
  }
  const video = [...document.querySelectorAll('video')].find(visible);
  if (video && video.readyState === 4 && !video.paused && video.videoWidth > 0) {
    const rect = video.getBoundingClientRect();
    if (rect.x !== 0 || rect.y !== 0 || rect.width !== 1280 || rect.height !== 720) return 'viewport';
    return 'ready';
  }
  if (phase === 'dismissed' && click('开始游戏')) return 'starting';
  return 'wait';
}

let phase = 'initial';
const deadline = Date.now() + 120000;
while (true) {
  if (Date.now() >= deadline) throw new Error('等待视频就绪超时');
  const reply = await call('Runtime.evaluate', {
    expression: `(${probe.toString()})(${JSON.stringify(phase)})`, returnByValue: true,
  }, 5000);
  const status = reply.result?.result?.value;
  if (reply.error || reply.timeout || reply.result?.exceptionDetails || !status) throw new Error('页面检查失败');
  if (status === 'manual' || status === 'viewport') throw new Error(status);
  if (status === 'ready') break;
  if (status === 'dismissed' || status === 'starting') phase = status;
  await new Promise(resolve => setTimeout(resolve, 1000));
}
```

`dismissed` 和 `starting` 各只进入一次。已在串流时直接热身，未出现指定空闲提示的普通首页不触发重进。若导航更换 target、页面排队超时或出现登录挑战，停止交给人工检查。草案不刷新页面、不处理登录、不抢回其他设备的会话。

## #9 视口 600 与 720

`chrome-cdp.mjs` 和 `chrome-shot.mjs` 均在连接时强制 `1280×600`。拟替换两处固定值，只给 9333 的目标云页面用 720。删除该端口的首个页面回退，要求 `isCloudPage` 唯一命中。下例中的 `send` 是各自已绑定的 CDP 发送函数，`selected` 是选中的 page。`chrome-cdp.mjs` 需把选中页传给 `connect`，用 `api.send`，并将吞错的空 `catch` 改成关闭连接后 `return reject(e)`，禁止失败后继续 `resolve(api)`。`chrome-shot.mjs` 直接使用 `send` 和选中的 `t`。其他端口保留原标定。

```js
if (CDP_PORT === 9333 && !isCloudPage(selected)) throw new Error('目标页面不符');
const height = CDP_PORT === 9333 ? 720 : 600;
await send('Emulation.setDeviceMetricsOverride', {
  width: 1280, height, deviceScaleFactor: 1, mobile: false,
});
const reply = await send('Runtime.evaluate', {
  expression: '[innerWidth, innerHeight, devicePixelRatio]', returnByValue: true,
});
// 两个工具的 send 可能分别返回完整 CDP 包或其 result 字段。
const actual = reply.result?.result?.value ?? reply.result?.value;
console.error('viewport', actual, 'expected', [1280, height, 1]);
if (JSON.stringify(actual) !== JSON.stringify([1280, height, 1])) throw new Error('视口不符，停止截图与点击');
```

视口覆盖是会话级设置，工具断开后不能代替 runner 复核。warmup 也要检查自然视口与视频矩形，发现偏差立即中止，禁止按高度比例猜坐标。后续验收分别检查正常视频、空闲弹窗、被顶号、验证码、重复页面、600 高、非 1 倍缩放以及始终未就绪的情况。
