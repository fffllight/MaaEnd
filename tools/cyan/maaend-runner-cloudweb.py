#!/usr/bin/env python3
"""不用 MXU，用 MaaFramework Python 绑定直接跑 MaaEnd 任务（Browser/CDP 控制器）。

CloudWeb 转向原型默认关闭。已有 Endpoint 加 --cloudweb-view 后，需 websockets>=15，
自动给 agent 指定 PI_CONTROLLER=CloudWeb。离线检查可加 --check-agents。

用法示例：
  # 只检查资源 + agent 能不能起来（不启动浏览器）
  ~/.venvs/maaend/bin/python maaend-runner.py --check-agents

  # 列出现有浏览器页面
  ~/.venvs/maaend/bin/python maaend-runner.py --list-pages --endpoint http://127.0.0.1:9222

  # Launch 一个独立 profile 的 headless Chrome 跑任务
  ~/.venvs/maaend/bin/python maaend-runner.py --task DailyRewards --launch \
      --url https://endfield.hypergryph.com/cloud

  # Endpoint 接已有 CDP 页面（需要 target-id 或 --match-url）
  ~/.venvs/maaend/bin/python maaend-runner.py --task DailyRewards \
      --endpoint http://127.0.0.1:9222 --match-url endfield
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

ROOT = Path.home() / "maaend"
DEFAULT_PROFILE = str(Path.home() / ".local/share/maaend-browser-profile")
DEFAULT_CHROME = str(Path.home() / ".local/bin/chrome-ct-nosandbox")
USER_DATA = ROOT / "data"


# ---------------------------------------------------------------- JSONC
def load_jsonc(path: Path):
    """读带 // 注释的 JSON（字符串里的 // 不动）。"""
    text = path.read_text(encoding="utf-8")
    out = []
    i, n = 0, len(text)
    in_str = esc = False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        out.append(c)
        i += 1
    return json.loads("".join(out))


# ---------------------------------------------------------------- PI 解析
class Interface:
    def __init__(self, root: Path):
        self.root = root
        data = load_jsonc(root / "interface.json")
        self.tasks: dict[str, dict] = {t["name"]: t for t in data.get("task", [])}
        self.options: dict[str, dict] = dict(data.get("option", {}))
        self.controllers = {c["name"]: c for c in data.get("controller", [])}
        self.resources = {r["name"]: r for r in data.get("resource", [])}
        for rel in data.get("import", []):
            j = load_jsonc(root / rel)
            for t in j.get("task", []):
                self.tasks[t["name"]] = t
            self.options.update(j.get("option", {}))

    def resolve_task(self, name: str, choice: dict | None = None) -> tuple[str, dict]:
        """按默认 case 把任务选项展开成 pipeline_override。"""
        choice = choice or {}
        task = self.tasks[name]
        override: dict = {}
        # choice 归一化格式（来自 MXU 配置）：
        #   {"case": "Yes"} / {"cases": ["A","B"]} / {"inputs": {"Count": "1"}}
        # globals 同格式，优先级低于任务自身 choice。
        globals_ = choice.get("__globals__", {}) if isinstance(choice, dict) else {}

        def get_choice(opt_name):
            if opt_name in choice:
                return choice[opt_name]
            return globals_.get(opt_name)

        # 输入/热键值收集（供占位符替换）：任务值 > 全局值 > 定义默认值
        subs: dict[str, object] = {}

        def collect_inputs(opt_name, o):
            ch = get_choice(opt_name) or {}
            vals = dict(ch.get("inputs") or {})
            g = (globals_.get(opt_name) or {}).get("inputs") or {}
            for k, v in g.items():
                vals.setdefault(k, v)
            for spec in o.get("inputs") or o.get("hotkeys") or []:
                nm = spec.get("name")
                if nm is None:
                    continue
                raw = vals.get(nm, spec.get("default", ""))
                subs[nm] = raw
                subs[f"{nm}.primary"] = vk_code(raw) if o.get("type") == "hotkey" else raw
                if o.get("type") == "hotkey":
                    subs[nm] = vk_code(raw)
                elif spec.get("pipeline_type") == "int":
                    try:
                        subs[nm] = int(raw)
                    except (TypeError, ValueError):
                        subs[nm] = raw

        def substitute(obj):
            if isinstance(obj, str):
                m = re_fullmatch(obj)
                if m and m in subs:
                    return subs[m]
                out = obj
                for k, v in subs.items():
                    out = out.replace("{" + k + "}", str(v))
                return out
            if isinstance(obj, dict):
                return {k: substitute(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [substitute(v) for v in obj]
            return obj

        def re_fullmatch(s):
            mm = re.fullmatch(r"\{([^{}]+)\}", s)
            return mm.group(1) if mm else None

        def merge(dst: dict, src: dict):
            for k, v in src.items():
                if isinstance(v, dict) and isinstance(dst.get(k), dict):
                    merge(dst[k], v)
                else:
                    dst[k] = v

        def apply_option(opt_name: str):
            o = self.options.get(opt_name)
            if not o:
                print(f"[warn] option not found: {opt_name}", file=sys.stderr)
                return
            ch = get_choice(opt_name) or {}
            if o.get("type") in ("input", "hotkey"):
                collect_inputs(opt_name, o)
                merge(override, substitute(o.get("pipeline_override") or {}))
                return
            cases = o.get("cases", [])
            if o.get("type") == "checkbox":
                names = ch.get("cases")
                if names is None:
                    dc = o.get("default_case")
                    names = [dc] if isinstance(dc, str) else list(dc or [])
                for nm_ in names:
                    case = next((c for c in cases if c.get("name") == nm_), None)
                    if case is None:
                        print(f"[warn] checkbox case not found: {opt_name}={nm_}", file=sys.stderr)
                        continue
                    merge(override, substitute(case.get("pipeline_override") or {}))
                    for sub in case.get("option", []):
                        apply_option(sub)
                return
            case_name = ch.get("case", o.get("default_case"))
            case = next((c for c in cases if c.get("name") == case_name), None)
            if case is None and cases:
                case = cases[0]
            if not case:
                return
            merge(override, substitute(case.get("pipeline_override") or {}))
            for sub in case.get("option", []):
                apply_option(sub)

        for opt in task.get("option", []):
            apply_option(opt)
        return task["entry"], override


# ---------------------------------------------------------------- 热键 / MXU 配置
VK_NAMED = {
    "escape": 0x1B, "esc": 0x1B, "space": 0x20, "tab": 0x09, "enter": 0x0D,
    "return": 0x0D, "shift": 0x10, "control": 0x11, "ctrl": 0x11, "alt": 0x12,
    "backspace": 0x08, "delete": 0x2E, "del": 0x2E, "insert": 0x2D,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "capslock": 0x14, "numlock": 0x90, "scrolllock": 0x91, "pause": 0x13,
    "printscreen": 0x2C, "menu": 0x5D, "win": 0x5B, "meta": 0x5B,
}


def vk_code(raw) -> int:
    """键名 -> Win32 虚拟键码（Browser 控制器键盘用 VK 码）。未知时告警并返回 0。"""
    s = str(raw).strip()
    if not s:
        return 0
    if len(s) == 1:
        return ord(s.upper())
    up = s.upper()
    if re.fullmatch(r"F\d{1,2}", up):
        n = int(up[1:])
        if 1 <= n <= 24:
            return 0x70 + n - 1
    if s.lower() in VK_NAMED:
        return VK_NAMED[s.lower()]
    print(f"[warn] unknown key name for VK conversion: {raw!r}", file=sys.stderr)
    return 0


def _norm_mxu_value(v: dict) -> dict:
    """MXU optionValues/globalOptionValues 单项 -> runner 归一化 choice。"""
    t = v.get("type")
    if t == "switch":
        return {"case": "Yes" if v.get("value") else "No"}
    if t == "select":
        return {"case": v.get("caseName", "")}
    if t == "checkbox":
        return {"cases": list(v.get("caseNames") or [])}
    if t in ("input", "hotkey"):
        return {"inputs": dict(v.get("values") or {})}
    return {}


def load_mxu_instance(path: Path, instance_name: str, controller: str = "CloudWeb"):
    """读 MXU 配置，返回 [(taskName, choice), ...]，按实例内顺序。

    跳过 pretask（__MXU_PRETASK__*）；enabledByController 与当前控制器不符的任务跳过。
    choice 含 __globals__（globalOptionValues 归一化后）。
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    inst = next((i for i in data.get("instances", []) if i.get("name") == instance_name), None)
    if inst is None:
        raise SystemExit(f"MXU instance not found: {instance_name!r} (have: {[i.get('name') for i in data.get('instances', [])]})")
    globals_norm = {k: _norm_mxu_value(v) for k, v in (data.get("globalOptionValues") or {}).items()}
    seq = []
    for t in inst.get("tasks", []):
        tname = t.get("taskName", "")
        if tname.startswith("__MXU_PRETASK__"):
            print(f"[mxu] skip pretask {tname}", flush=True)
            continue
        if not t.get("enabled", True):
            print(f"[mxu] skip disabled {tname}", flush=True)
            continue
        by_ctrl = t.get("enabledByController") or {}
        if controller in by_ctrl and not by_ctrl[controller]:
            print(f"[mxu] skip {tname} (disabled for controller {controller})", flush=True)
            continue
        choice = {k: _norm_mxu_value(v) for k, v in (t.get("optionValues") or {}).items()}
        choice["__globals__"] = globals_norm
        seq.append((tname, choice))
    return seq


# ---------------------------------------------------------------- 资源 / agent
def load_resource(iface: Interface, controller_name: str):
    from maa.resource import Resource

    res = Resource()
    # 基础资源（官服）+ 控制器挂的资源
    paths = [p for r in iface.resources.values() for p in r.get("path", [])]
    ctrl = iface.controllers.get(controller_name, {})
    paths += ctrl.get("attach_resource_path", [])
    for rel in paths:
        p = (ROOT / rel).resolve()
        ok = res.post_bundle(p).wait().succeeded
        print(f"resource {rel}: {'ok' if ok else 'FAILED'}")
        if not ok:
            raise RuntimeError(f"resource load failed: {rel}")
    return res


AGENTS = ("agent/go-service", "agent/cpp-algo")


def stop_agent(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def start_agents(resource, env: dict, stack: ExitStack):
    """每个 agent 一个 AgentClient（一个 Client 只接受一个 AgentServer 连接）。"""
    from maa.agent_client import AgentClient

    for rel in AGENTS:
        if not (ROOT / rel).is_file():
            raise FileNotFoundError(f"missing agent: {ROOT / rel}")

    clients = []
    for rel in AGENTS:
        exe = ROOT / rel
        client = AgentClient()
        p = subprocess.Popen(
            [str(exe), client.identifier],
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        # 先登记回收，覆盖当前 client 绑定失败和下一个进程启动失败的路径。
        stack.callback(stop_agent, p)
        if not client.bind(resource):
            raise RuntimeError(f"agent {rel}: bind failed")
        if not client.connect():
            raise RuntimeError(f"agent {rel}: connect failed")
        print(f"agent {rel}: pid={p.pid} connect=True alive={client.alive}")
        clients.append((rel, client, p))
    return clients


def wait_for_agents(clients) -> None:
    # go-service 在高负载下可能需要十几秒。每轮都重新确认两端，避免沿用失联前的注册结果。
    deadline = time.monotonic() + 60
    while True:
        counts = {}
        for rel, client, proc in clients:
            code = proc.poll()
            if code is not None:
                raise RuntimeError(f"agent {rel}: exited with code {code}")
            if client.alive:
                counts[rel] = len(client.custom_action_list)
        pending = [rel for rel in AGENTS if not counts.get(rel)]
        if not pending:
            break
        if time.monotonic() >= deadline:
            raise TimeoutError(f"agents not ready: {', '.join(pending)}")
        time.sleep(1)

    for rel, client, _ in clients:
        print(f"agent {rel}: actions={counts[rel]} recos={len(client.custom_recognition_list)}")


def build_env() -> dict:
    env = dict(os.environ)
    env.update({
        "PI_INTERFACE_VERSION": "v2.13.0",
        "PI_CLIENT_NAME": "maaend-runner",
        "PI_CLIENT_VERSION": "0.1.0",
        "PI_CLIENT_LANGUAGE": "zh_cn",
        "PI_CLIENT_MAAFW_VERSION": "v6.1.0-rc.1",
        "PI_VERSION": "v3.6.0-rc.1",
        "PI_USER_DATA_DIR": str(USER_DATA),
        "PI_RESOURCE": json.dumps({"name": "官服", "path": ["./resource"]}, ensure_ascii=False),
    })
    return env


# ---------------------------------------------------------------- CloudWeb 转向
# v4 连发 ±83 时每批约转 20°，后端预期 10.5°。只校准横向，不改变工作坐标。
_VIEW_GAIN_X = 0.5

# 对应 CloudShell/scripts/cloud_policy.js。一次只登记一步，不改变普通点击、按键或悬浮球。
_ARM_MOVE = r"""(function (dx, dy) {
    window.__cyanMove?.cancel();
    const x = Math.floor(innerWidth / 2), y = Math.floor(innerHeight / 2);
    const abort = new AbortController();
    let resolve, stamp, last, applied;
    const result = new Promise(done => { resolve = done; });
    function finish() {
        clearTimeout(timer);
        abort.abort();
        resolve(applied || {miss: last || 'no event'});
    }
    function move(event) {
        if (!event.isTrusted || event.buttons || (event.pointerType && event.pointerType !== 'mouse')) return;
        const lock = document.pointerLockElement;
        last = {type: event.type, target: event.target.tagName, client: [event.clientX, event.clientY],
                locked: !!lock, stampErrorMs: event.timeStamp - start};
        // CDP 带回登记时间。容许时钟舍入，排除上一批迟到的同坐标事件。
        if (Math.abs(last.stampErrorMs) > 2) return;
        // 锁定时 client 坐标冻结在锁定前的位置，只接受发给当前锁定元素的事件。
        if (lock ? event.target !== lock : (event.clientX !== x || event.clientY !== y)) return;
        stamp ??= event.timeStamp;
        if (stamp !== event.timeStamp) return;
        const video = document.getElementById('WelinkGameVideo');
        const ratio = devicePixelRatio || 1;
        const mx = video?.videoWidth ? dx * Math.round(screen.width * ratio) / video.videoWidth : dx;
        const my = video?.videoHeight ? dy * Math.round(screen.height * ratio) / video.videoHeight : dy;
        Object.defineProperties(event, {movementX: {value: mx}, movementY: {value: my}});
        if (event.type === 'pointerrawupdate') return;
        applied = last;
        if (event.type === 'mousemove') finish();
        else setTimeout(finish, 0); // 同一派发的兼容鼠标事件仍需写入位移
    }
    for (const type of ['pointerrawupdate', 'pointermove', 'mousemove']) {
        window.addEventListener(type, move, {capture: true, signal: abort.signal});
    }
    const timer = setTimeout(finish, 250);
    window.__cyanMove = {
        cancel() {
            finish();
            delete window.__cyanMove;
        },
        async wait() {
            const receipt = await result;
            if (window.__cyanMove === this) delete window.__cyanMove;
            return receipt;
        }
    };
    const start = performance.now();
    return [x, y, (performance.timeOrigin + start) / 1000];
})"""


class ViewBridge:
    """用同一 target 的独立 CDP 连接串行登记、派发、检查每一步。"""

    def __init__(self, endpoint, target):
        from threading import Lock
        from urllib.parse import quote, urlsplit
        from websockets.sync.client import connect

        url = urlsplit(endpoint)
        if url.scheme != 'http' or url.path not in ('', '/') or not target:
            raise ValueError('CloudWeb 转向需要 http://host:port 和页面 target-id')
        self.target = target
        self.socket = connect(f'ws://{url.netloc}/devtools/page/{quote(target, safe="")}',
                              proxy=None, open_timeout=3, close_timeout=1,
                              compression=None, max_size=4 * 1024 * 1024)
        self.lock = Lock()
        self.serial = 0
        self.capture_mode = None
        self.flora_reset_used = False
        self.ensure_focus()

    def ensure_focus(self):
        # 页面无焦点时 CDP 输入会被静默丢弃（2026-12-27 实机取证：同一点击
        # 时而生效时而不生效，window 只收到 pointerrawupdate；入口 Alt+点击
        # 开菜单 3 次全失、Flora 传送点击 3 轮均未生效而退回主菜单）。
        # 实测有效的恢复手段就是 bringToFront + 焦点模拟，且连接保持期间
        # 输入才稳定。ViewBridge 只在 cloudweb-view / 云会话路径构造，
        # 因此在这里统一确保，不影响其他控制器路径。失败只记日志：
        # 焦点确保是增强，不是连接本身的前置条件。
        try:
            with self.lock:
                self._call('Page.bringToFront')
                self._call('Emulation.setFocusEmulationEnabled', enabled=True)
            print('[CloudWeb] page focus ensured (bringToFront + focus emulation)', flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f'[CloudWeb] focus ensure failed: {exc}', file=sys.stderr, flush=True)

    def _call(self, method, **params):
        self.serial += 1
        self.socket.send(json.dumps(dict(id=self.serial, method=method, params=params)))
        deadline = time.monotonic() + 2
        while True:
            reply = json.loads(self.socket.recv(timeout=max(0, deadline - time.monotonic())))
            if reply.get('id') == self.serial:
                if 'error' in reply:
                    raise RuntimeError(reply['error'])
                return reply['result']

    def _evaluate(self, expression):
        result = self._call('Runtime.evaluate', expression=expression, returnByValue=True, awaitPromise=True)
        if 'exceptionDetails' in result:
            raise RuntimeError(result['exceptionDetails'])
        return result['result'].get('value')

    def prepare_cloud_input(self):
        # 仅在进云前显式运行。旧标签在无 video、已有焦点时也可能只收
        # pointerrawupdate。用临时遮罩实测一次，不在游戏中试点或刷新。
        ready = """(() => {
          const text = document.body?.innerText || '';
          if (location.origin !== 'https://endfield.hypergryph.com' ||
              location.pathname !== '/cloud' || document.querySelector('video') ||
              /验证码|滑块|异地|其他设备|其它设备|别处|重新登录|下线|排队中|自动结束/.test(text)) return false;
          return document.readyState === 'complete' && innerWidth === 1280 && innerHeight === 720 &&
                 text.includes('开始游戏') && text.includes('免费时长') && text.includes('付费时长');
        })()"""
        for attempt in range(2):
            if not self._evaluate(ready):
                return False
            armed = self._evaluate("""(() => {
              const box = document.createElement('div'), ctl = new AbortController();
              box.style.cssText = 'position:fixed;inset:300px auto auto 500px;width:200px;height:100px;z-index:2147483647';
              document.body.append(box);
              const seen = [];
              window.__cyanInputProbe = () => {
                clearTimeout(timer); ctl.abort(); box.remove(); delete window.__cyanInputProbe;
                return seen.join(',');
              };
              const timer = setTimeout(window.__cyanInputProbe, 5000);
              for (const t of ['pointerdown','pointerup','click']) {
                box.addEventListener(t, e => {
                  e.preventDefault(); e.stopPropagation();
                  if (e.isTrusted && e.button === 0) seen.push(t);
                }, {signal:ctl.signal});
              }
              return document.elementFromPoint(570,340) === box;
            })()""")
            try:
                if not armed:
                    return False
                self.click(570, 340)
            finally:
                seen = self._evaluate('window.__cyanInputProbe?.()')
            ok = seen == 'pointerdown,pointerup,click'
            print(f'[CloudWeb] landing mouse receipt={ok} reloads={attempt}', flush=True)
            if ok or attempt or seen != '' or not self._evaluate(ready):
                return ok
            self._call('Page.reload')
            for _ in range(40):
                time.sleep(0.5)
                if self._evaluate(ready):
                    break
        return False

    def navigation_frame(self):
        import base64
        import io

        import numpy as np
        from PIL import Image

        with self.lock:
            shot = self._call('Page.captureScreenshot', format='jpeg', quality=90,
                              optimizeForSpeed=True, captureBeyondViewport=False)
        with Image.open(io.BytesIO(base64.b64decode(shot['data']))) as image:
            if image.size != (1280, 720):
                raise ValueError(f'导航截图尺寸 {image.size}')
            # MaaFramework 的 CustomController 接收连续的 BGR 数组。
            return np.asarray(image.convert('RGB'))[:, :, ::-1].copy()

    def click(self, x, y):
        # 与实测可用的 ops 工具 click.mjs 对齐：先 mouseMoved 悬停，再按下/抬起。
        with self.lock:
            self._call('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y,
                       button='none', buttons=0)
            time.sleep(0.15)
            self._call('Input.dispatchMouseEvent', type='mousePressed', x=x, y=y,
                       button='left', buttons=1, clickCount=1)
            time.sleep(0.08)
            self._call('Input.dispatchMouseEvent', type='mouseReleased', x=x, y=y,
                       button='left', buttons=0, clickCount=1)

    def _reset_flora_lock(self):
        # 首墩传送后实测 DOM 未锁，但 Chromium 报 Pointer is already locked。
        # exitPointerLock 无效；短暂让出前台可释放浏览器残锁，不能刷新实机。
        if not self._evaluate("""(() => {
            const v = document.querySelector('video#WelinkGameVideo');
            return location.origin === 'https://endfield.hypergryph.com' &&
                location.pathname === '/cloud' && v && !v.paused && v.readyState >= 3 &&
                !document.pointerLockElement && document.elementFromPoint(640,360) === v &&
                innerWidth === 1280 && innerHeight === 720 && !document.hidden;
        })()"""):
            return False
        self.flora_reset_used = True
        print('[CloudWeb] Flora raw-only: cycle foreground once', flush=True)
        self._call('Emulation.setFocusEmulationEnabled', enabled=False)
        try:
            tab = self._call('Target.createTarget', url='about:blank', background=False)['targetId']
            try:
                self._call('Target.activateTarget', targetId=tab)
                time.sleep(0.5)
            finally:
                try:
                    self._call('Page.bringToFront')
                finally:
                    self._call('Target.closeTarget', targetId=tab)
        finally:
            self._call('Emulation.setFocusEmulationEnabled', enabled=True)
        time.sleep(0.25)
        return self._evaluate('!document.hidden && document.hasFocus()')

    def _move_once(self, dx, dy):
        x, y, stamp = self._evaluate(f'{_ARM_MOVE}({dx * _VIEW_GAIN_X},{dy})')
        try:
            self._call('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y,
                       timestamp=stamp, button='none', buttons=0, modifiers=0)
        except Exception:
            self._evaluate('window.__cyanMove?.cancel()')
            raise
        return self._evaluate('window.__cyanMove?.wait()')

    def move(self, dx, dy, *, flora=False):
        with self.lock:
            try:
                receipt = self._move_once(dx, dy)
                miss = (receipt or {}).get('miss')
                if (flora and not self.flora_reset_used and isinstance(miss, dict)
                        and miss.get('type') == 'pointerrawupdate' and miss.get('target') == 'VIDEO'
                        and miss.get('locked') is False and miss.get('client') == [640, 360]
                        and self._reset_flora_lock()):
                    self.capture_mode = None
                    receipt = self._move_once(dx, dy)
                if not receipt or 'miss' in receipt:
                    raise RuntimeError(f'页面未捕获中心移动 ({receipt or "context lost"})')
                mode = (receipt['locked'], receipt['target'])
                if mode != self.capture_mode:
                    print(f'[CloudWeb] capture {receipt}', flush=True)
                    self.capture_mode = mode
                return True
            except Exception as exc:
                print(f'[CloudWeb] move({dx},{dy}) failed: {exc}', file=sys.stderr, flush=True)
                return False


_BALL_STATE = """(() => {
  const w = document.querySelector('.e4MbkW');
  if (!w) return null;
  const r = w.getBoundingClientRect();
  return {x: r.x, y: r.y, w: r.width, h: r.height,
          opacity: parseFloat(getComputedStyle(w).opacity)};
})()"""

def _text_btn_js(text):
    # 按文本节点定位，不依赖标签层级（按钮文案可能裹在任意层 span 里）。
    return """(() => {
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    if (n.nodeValue && n.nodeValue.trim() === '%s') {
      const r = n.parentElement.getBoundingClientRect();
      return {x: r.x + r.width / 2, y: r.y + r.height / 2};
    }
  }
  return null;
})()""" % text


_CONFIRM_BTN = _text_btn_js('确认退出')

_IDLE_END_BTN = """(() => {
  if (!document.body || !document.body.innerText.includes('本次游戏已自动结束')) return null;
  return (%s);
})()""" % _text_btn_js('知道了')


def exit_cloud_session(bridge) -> bool:
    """任务收尾：退出云会话终止计费。状态机逐步校验，对不上就停手，绝不盲点。

    链路（1280x720，2026-12-25 实机标定）：解锁指针 → 点左上角悬浮球露出处
    (18,54) 展开 → 紧接着点 (54,54) 开左侧边栏 → 点「退出游戏」(54,660)
    → 确认弹窗点「确认退出」→ 回到云主界面（video 元素消失）即成功。
    已经在主界面（无 video）时直接跳过。
    """
    def log(msg):
        print(f'[CloudExit] {msg}', flush=True)

    try:
        idle_btn = bridge._evaluate(_IDLE_END_BTN)
        if idle_btn:
            # 空闲自动结束的提示盖满全屏，会拦掉悬浮球的点击；点掉后会话即已终止。
            bridge.click(int(idle_btn['x']), int(idle_btn['y']))
            time.sleep(2)
            if not bridge._evaluate("!!document.querySelector('video')"):
                log('idle auto-end dialog dismissed; session already ended')
                return True
            log('idle auto-end dialog dismissed; continue exit chain')
        if not bridge._evaluate("!!document.querySelector('video')"):
            log('no video element; already at cloud main page, skip')
            return True
        if bridge._evaluate('document.pointerLockElement != null'):
            bridge._evaluate('document.exitPointerLock()')
            time.sleep(0.5)
        # 悬浮球展开后会自行收回，展开与开栏两击必须连着点。
        opened = False
        for attempt in range(2):
            bridge.click(18, 54)
            time.sleep(0.3)
            ball = bridge._evaluate(_BALL_STATE)
            if not ball or ball['opacity'] < 0.99 or ball['x'] < -1:
                log(f'ball not expanded (attempt {attempt + 1}): {ball}')
                continue
            bridge.click(54, 54)
            time.sleep(0.4)
            ball = bridge._evaluate(_BALL_STATE)
            if ball and ball['h'] > 700:
                opened = True
                break
            log(f'sidebar not open (attempt {attempt + 1}): {ball}')
        if not opened:
            log('FAILED: sidebar did not open; abort without further clicks')
            return False
        bridge.click(54, 660)
        btn = None
        for _ in range(12):
            time.sleep(0.4)
            btn = bridge._evaluate(_CONFIRM_BTN)
            if btn:
                break
        if not btn:
            log('FAILED: confirm-exit dialog not found; abort')
            return False
        bridge.click(int(btn['x']), int(btn['y']))
        time.sleep(3)
        gone = bridge._evaluate("!document.querySelector('video')")
        ball = bridge._evaluate(_BALL_STATE)
        if gone and not ball:
            log('session exited; back at cloud main page, billing stopped')
            return True
        log(f'FAILED: session still active (video_gone={gone}, ball={ball})')
        return False
    except Exception as exc:  # noqa: BLE001
        log(f'FAILED: {exc}')
        return False


def monitoring_navigation(resource):
    # 云端边走边转会冲过传送点旁的窄弯。沿武陵原网格在折角停步，再看向下一段。
    routes = {
        'RainbowFin': ([792.125, 2647.875], [797.625, 2659.125], [800.125, 2660.625],
                       [802.625, 2658.875]),
        'AutumnGold': ([508.625, 2242.125], [504.625, 2242.125], [503.875, 2237.125],
                       [429.125, 2236.875], [415.625, 2250.875], [412.375, 2286.375]),
    }
    overrides = {}
    for name, turns in routes.items():
        done = f'{name}QuickTeleportDone'
        move = f'GoTo{name}Move'
        params = resource.get_node_data(move)['action']['param']['custom_action_param']
        zone, goal, photo_heading = params['path']
        # 起步规划会直接选取最近的路点，跳过前置 HEADING。先在原 InWorld 守卫下独立转向。
        overrides[done] = {
            'action': 'Custom', 'custom_action': 'MapNavigateAction',
            'custom_action_param': {'path': [zone, {'action': 'HEADING', 'target': turns[0]}]},
        }
        path = [zone]
        for point, following in zip(turns, (*turns[1:], goal['target'])):
            path.extend([{'action': 'NAVMESH', 'target': point}, {'action': 'HEADING', 'target': following}])
        overrides[move] = {
            'recognition': 'And', 'all_of': ['InWorld'],
            'custom_action_param': {**params, 'path': [*path, goal, photo_heading]},
        }
    # Flora 传送段（2026-12-27 实机取证）：传送确认点击偶发不生效、画面留在
    # 传送地图上时，QuickTeleportDone 的 InWorld（Or）会被地图右上角图标误命中
    # （ProtosyncMenuButton 0.731），Move 随即在地图界面空等小地图 GPS 90 秒
    # 直到超时（cpp 日志 YOLO 'None' ×94、有效定位 0 次）。两处顶法：
    # 1. 完成守卫收紧为两个大世界 HUD 按钮同时命中——地图界面上
    #    RegionalDevelopmentButton 实测最高 0.334（阈值 0.8），误放行堵死；
    # 2. 命中传送确认后点按钮内侧，避开右下角网络指示区。首墩实测还会
    #    退到圆形主菜单；仅在此传送后的 InMenuList 命中时按一次 ESC，
    #    仍须通过双 HUD 守卫才允许 Move，不能把关菜单当作传送成功。
    overrides['FloraObservationPointQuickTeleportDone'] = {
        'recognition': 'And',
        'all_of': ['ProtosyncMenuButton', 'RegionalDevelopmentButton'],
    }
    overrides['CyanFloraCloseMenu'] = {
        'recognition': 'And', 'all_of': ['InMenuList'],
        'action': 'ClickKey', 'key': 27, 'max_hit': 1, 'post_delay': 800,
        'next': ['FloraObservationPointQuickTeleportDone', '[JumpBack]SceneWaitLoadingExit'],
    }
    overrides['FloraObservationPointQuickTeleport'] = {
        'target': [1140, 661],
        'next': ['FloraObservationPointQuickTeleportDone', '[JumpBack]SceneWaitLoadingExit',
                 'CyanFloraCloseMenu'],
        'on_error': ['FloraObservationPointQuickTeleport'],
        'max_hit': 3,
    }
    # 入口开菜单改走键盘（2026-12-27 第 3 轮输入探针，/tmp/envmon_r3_probe/）：
    # 三种点击通道各试 2 次全灭——MaaFW 控制器 Alt+点击的 click 根本进不了
    # 页面（window 监听只收到 Alt keydown 与 pointerrawupdate，无
    # pointerdown/mousedown），触摸被游戏当成场景操作（角色转身/挥击），
    # DOM 合成事件无反应；第 2 轮的 ViewBridge 焦点确保也救不回鼠标通道。
    # 只有键盘事件稳定送达：post_click_key(27) 实测一次打开菜单总列表
    # （InMenuList 三处 OCR 特征文字均落在各自 roi 内），再按一次关回大世界。
    # 故本任务内把 __ScenePrivateWorldEnterMenuList 的动作换成 ClickKey ESC；
    # 识别（WorldMenu 图标）不变，节点仍只在大世界命中时触发，ESC 的开/关
    # 切换即使偶发多按一次也会被父级 next 循环的重试纠回。
    overrides['__ScenePrivateWorldEnterMenuList'] = {
        'action': 'ClickKey',
        'key': 27,
    }
    return overrides


def cloud_controller(browser, bridge):
    # AgentClient 按 Tasker 绑定的原生句柄调用，不经过 Python 的 post_touch_move。
    from maa.context import ContextEventSink
    from maa.controller import CustomController
    from maa.event_sink import NotificationType

    # 原生 PNG 在云端导航时每帧耗时约 800 ms，减小转弯、停车时的反馈延迟。
    # 只有这些导航动作运行期间使用 JPEG，外层交互识别和其他任务仍取原生截图。
    # Flora 的 Move 此前独缺于名单：2026-12-27 08:25 实测它用原生 PNG 取帧时
    # 85 秒内 MapLocator 87 次定位全 null（YOLO 'None'），与同名单内其他
    # 监测点 Move 的差别只剩取帧延迟，故一并纳入（含 AfterFight 变体）。
    class NavigationSink(ContextEventSink):
        active = False
        flora = False

        def on_node_action(self, context, noti_type, detail):
            if detail.name in ('GoToFloraObservationPointMove', 'GoToFloraObservationPointMoveAfterFight'):
                self.flora = noti_type == NotificationType.Starting
            if detail.name in ('GiftOperatorMove', 'GiftOperatorGoAheadContact',
                                'TrialOfSwordmancyGotoTrialArena1', 'TrialOfSwordmancyGotoTrialArena2',
                                'GoToMiniShellbeastMove', 'GoToWaterTemperatureControllerMove',
                                'GoToFloraObservationPointMove', 'GoToFloraObservationPointMoveAfterFight',
                                'RainbowFinQuickTeleportDone', 'AutumnGoldQuickTeleportDone',
                                'GoToRainbowFinMove', 'GoToAutumnGoldMove',
                                'GotoTriggerPointMove_VFTheHub', 'GotoTriggerPointMove_VFOriginLodespring',
                                'GotoTriggerPointMove_VFOriginiumSciencePark', 'GotoTriggerPointMove_VFPowerPlateau',
                                'GotoTriggerPointMove_WLMarkerStone', 'GotoTriggerPointMove_WLNorthWulingExclusionZone',
                                'GotoTriggerPointMove_WLOldDam', 'GotoTriggerPointMove_WLQingboStockade',
                                'GotoTriggerPointMove_WLSisPainting', 'GotoTriggerPointMove_WLSnowyForest',
                                'GotoTriggerPointMove_WLSwordVaultDale', 'GotoTriggerPointMove_WLTestArea',
                                'GotoTriggerPointMove_WLWulingCity', 'GotoTriggerPointMove_WLYinglungPass',
                                'AutoCollectValleyIVPinkBolete1Goto',
                                'AutoCollectValleyIVKalkodendra1Goto1', 'AutoCollectValleyIVKalkodendra1Goto2',
                                'AutoCollectValleyIVChrysodendra1Goto', 'AutoCollectValleyIVKalkonyx1Goto',
                                'AutoCollectValleyIVAuronyx1Goto1', 'AutoCollectValleyIVAuronyx1Goto2',
                                'AutoCollectWulingRedBolete1Goto1', 'AutoCollectWulingRedBolete1Goto2',
                                'AutoCollectWulingVitrodendra1Goto', 'AutoCollectWulingVitrodendra2Goto',
                                'AutoCollectWulingBloodcap1Goto', 'AutoCollectWulingCosmagaric2Goto',
                                'AutoCollectWulingTalosCap1Goto', 'AutoCollectWulingBlightedJadeleaf1Goto',
                                'AutoCollectWulingFalseAggela1Goto', 'AutoCollectWulingCrimsonSpearleaf1Goto',
                                'AutoCollectWulingRubyBolete1Goto1', 'AutoCollectWulingRubyBolete1Goto2',
                                'AutoCollectWulingRubyBolete1Goto2b', 'AutoCollectWulingRubyBolete1Goto3',
                                'AutoCollectWulingBloodcapWulingstone1Goto1',
                                'AutoCollectWulingBloodcapWulingstone1Goto2',
                                'AutoCollectWulingBloodcapWulingstone1GotoFindLine4',
                                'AutoCollectWulingBloodcapWulingstone1Goto3',
                                'AutoCollectWulingBloodcapWulingstone1Goto4',
                                'AutoCollectWulingBloodcapWulingstone1Goto5',
                                'AutoCollectWulingCosmagaric1Goto1', 'AutoCollectWulingCosmagaric1Goto2',
                                'AutoCollectWulingUmbronyx1Goto1', 'AutoCollectWulingUmbronyx1Goto2',
                                'AutoCollectWulingIgneosite1Goto1', 'AutoCollectWulingIgneosite1Goto2',
                                'AutoCollectWulingIgneosite2Goto',
                                'AutoCollectWulingProtocolith1GotoInteract',
                                'AutoCollectWulingProtocolith1Goto', 'AutoCollectWulingProtocolith2Goto'):
                self.active = noti_type == NotificationType.Starting

    class CloudController(CustomController):
        side_down = False
        navigation = NavigationSink()

        def connect(self):
            return browser.post_connection().wait().succeeded

        def connected(self):
            return browser.connected

        def request_uuid(self):
            # 外层在内层连接完成前也会查询 UUID。Endpoint 的 UUID 就是页面 target-id。
            return bridge.target

        def get_custom_info(self):
            return browser.info

        def screencap(self):
            if self.navigation.active:
                try:
                    return bridge.navigation_frame()
                except Exception as exc:
                    self.navigation.active = False
                    print(f'[CloudWeb] 导航回退至原生截图: {exc}', file=sys.stderr, flush=True)
            return browser.post_screencap().wait().get()

        def touch_down(self, contact, x, y, pressure):
            ok = browser.post_touch_down(x, y, contact, pressure).wait().succeeded
            if ok and contact == 4:
                self.side_down = True
            return ok

        def touch_move(self, contact, x, y, pressure):
            if contact == 4 and pressure == 0 and not self.side_down:
                # 与 SendCloudWebViewDeltaSync 共用 1280×720 工作坐标。
                return bridge.move(x - 640, y - 360, flora=self.navigation.flora)
            return browser.post_touch_move(x, y, contact, pressure).wait().succeeded

        def touch_up(self, contact):
            ok = browser.post_touch_up(contact).wait().succeeded
            if ok and contact == 4:
                self.side_down = False
            return ok

        def click(self, x, y):
            return browser.post_click(x, y).wait().succeeded

        def swipe(self, x1, y1, x2, y2, duration):
            return browser.post_swipe(x1, y1, x2, y2, duration).wait().succeeded

        def click_key(self, keycode):
            return browser.post_click_key(keycode).wait().succeeded

        def key_down(self, keycode):
            return browser.post_key_down(keycode).wait().succeeded

        def key_up(self, keycode):
            return browser.post_key_up(keycode).wait().succeeded

        def input_text(self, text):
            return browser.post_input_text(text).wait().succeeded

        def scroll(self, dx, dy):
            return browser.post_scroll(dx, dy).wait().succeeded

        def relative_move(self, dx, dy):
            return browser.post_relative_move(dx, dy).wait().succeeded

        def start_app(self, intent):
            return browser.post_start_app(intent).wait().succeeded

        def stop_app(self, intent):
            return browser.post_stop_app(intent).wait().succeeded

        def inactive(self):
            return browser.post_inactive().wait().succeeded

    return CloudController()


# ---------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", help="interface.json 里的任务名，如 DailyRewards")
    ap.add_argument("--entry", help="直接指定 pipeline 入口（跳过任务选项解析）")
    ap.add_argument("--check-agents", action="store_true", help="只检查资源和 agent 连接")
    ap.add_argument("--list-pages", action="store_true", help="列出现有浏览器页面")
    ap.add_argument("--endpoint", default="http://127.0.0.1:9222")
    ap.add_argument("--target-id", default="")
    ap.add_argument("--match-url", default="", help="按 URL 子串挑页面")
    ap.add_argument("--launch", action="store_true", help="自己起一个 headless Chrome")
    ap.add_argument("--url", default="https://endfield.hypergryph.com/cloud")
    ap.add_argument("--profile", default=DEFAULT_PROFILE)
    ap.add_argument("--chrome", default=DEFAULT_CHROME)
    ap.add_argument("--screenshot", default="", help="跑完后把截图存到这个路径")
    ap.add_argument("--controller-name", default="CloudWeb",
                    help="借用的 interface.json 控制器名（决定挂哪些 resource）")
    ap.add_argument("--mxu-instance", default="",
                    help="按 MXU 配置里某个实例的任务序列+选项值顺序跑，如 全套日常")
    ap.add_argument("--mxu-config", default=str(ROOT / "config" / "mxu-MaaEnd.json"))
    ap.add_argument("--cloudweb-view", action="store_true",
                    help="CloudWeb Endpoint 专用，桥接 4 号相对转向（需要 websockets>=15）")
    ap.add_argument("--exit-cloud", action="store_true",
                    help="任务跑完后退出云会话终止计费（收尾步，逐步校验状态）")
    ap.add_argument("--prepare-cloud-input", action="store_true",
                    help="进云前单独运行：仅在云首页检查鼠标，完全无回执时刷新一次并复验")
    ap.add_argument("--exit-cloud-only", action="store_true",
                    help="不跑任务，只执行退出云会话收尾步")
    args = ap.parse_args()
    if args.cloudweb_view:
        if args.launch or args.controller_name != "CloudWeb":
            ap.error("--cloudweb-view 仅支持 CloudWeb Endpoint")
        try:
            from websockets import __version__
            if int(__version__.split('.')[0]) < 15:
                raise ImportError
        except ImportError:
            ap.error("--cloudweb-view 需要安装 websockets>=15")

    with ExitStack() as stack:
        return run(args, stack)


def run(args: argparse.Namespace, stack: ExitStack) -> int:
    from maa.controller import BrowserController
    from maa.define import BrowserConnection, MaaBrowserConnectionModeEnum
    from maa.tasker import Tasker
    from maa.toolkit import Toolkit

    Tasker.set_log_dir(str(USER_DATA / "debug"))
    iface = Interface(ROOT)

    # ---- list pages
    if args.list_pages:
        conn = BrowserConnection(mode=MaaBrowserConnectionModeEnum.Endpoint, endpoint=args.endpoint)
        for p in Toolkit.find_browser_pages(conn):
            print(f"{p.target_id}  {p.title!r}  {p.url}")
        return 0

    # ---- exit cloud only
    if args.prepare_cloud_input and (args.launch or args.task or args.entry or args.mxu_instance or
                                     args.exit_cloud_only or args.exit_cloud or args.check_agents or
                                     args.controller_name != 'CloudWeb'):
        print('进云前输入检查必须单独运行', file=sys.stderr)
        return 2
    if args.exit_cloud_only or args.prepare_cloud_input:
        conn = BrowserConnection(mode=MaaBrowserConnectionModeEnum.Endpoint, endpoint=args.endpoint)
        target = args.target_id
        if not target:
            pages = Toolkit.find_browser_pages(conn)
            if args.match_url:
                hit = [p for p in pages if args.match_url in p.url]
                if hit:
                    target = hit[0].target_id
        if not target:
            print("no target page; pass --target-id or --match-url", file=sys.stderr)
            return 2
        bridge = ViewBridge(args.endpoint, target)
        try:
            if args.prepare_cloud_input:
                return 0 if bridge.prepare_cloud_input() else 1
            return 0 if exit_cloud_session(bridge) else 1
        finally:
            bridge.socket.close()

    # ---- controller
    controller = None
    target = args.target_id
    if args.launch:
        conn = BrowserConnection(
            mode=MaaBrowserConnectionModeEnum.Launch,
            user_data_dir=args.profile,
            url=args.url,
            executable=args.chrome,
            headless=True,
            width=1280,
            height=720,
        )
        controller = BrowserController(connection=conn)
    elif args.endpoint and not args.check_agents:
        conn = BrowserConnection(mode=MaaBrowserConnectionModeEnum.Endpoint, endpoint=args.endpoint)
        target = args.target_id
        if not target:
            pages = Toolkit.find_browser_pages(conn)
            for p in pages:
                print(f"page: {p.target_id}  {p.title!r}  {p.url}")
            if args.match_url:
                hit = [p for p in pages if args.match_url in p.url]
                if hit:
                    target = hit[0].target_id
            if not target:
                print("no target page; pass --target-id or --match-url", file=sys.stderr)
                return 2
        controller = BrowserController(target_id=target, connection=conn)
        if args.cloudweb_view:
            import atexit
            bridge = ViewBridge(args.endpoint, target)
            atexit.register(bridge.socket.close)
            controller = cloud_controller(controller, bridge)

    # ---- resource
    resource = load_resource(iface, args.controller_name)

    # ---- agents（每个 agent 一个 AgentClient）
    env = build_env()
    if args.cloudweb_view:
        env['PI_CONTROLLER'] = json.dumps({'name': 'CloudWeb', 'type': 'Win32'})
    try:
        clients = start_agents(resource, env, stack)
        wait_for_agents(clients)
    except (OSError, RuntimeError) as exc:
        print(f"agent startup failed: {exc}", file=sys.stderr)
        return 1

    if args.check_agents:
        return 0

    def do_exit_cloud() -> bool:
        if not args.exit_cloud or args.launch or not target:
            return True
        bridge = ViewBridge(args.endpoint, target)
        try:
            return exit_cloud_session(bridge)
        finally:
            bridge.socket.close()

    # ---- run
    if controller is None:
        print("need --launch or --endpoint", file=sys.stderr)
        return 2
    print("connecting controller ...")
    if not controller.post_connection().wait().succeeded:
        print("controller connection failed", file=sys.stderr)
        return 1
    connected = controller.connected() if args.cloudweb_view else controller.connected
    print("connected:", connected)
    if not connected:
        print("controller disconnected", file=sys.stderr)
        return 1

    tasker = Tasker()
    tasker.bind(resource, controller)
    if args.cloudweb_view:
        tasker.add_context_sink(controller.navigation)
    for _, c, _ in clients:
        c.register_sink(resource, controller, tasker)

    def run_one(entry, override, label):
        if args.cloudweb_view:
            # 每个任务开跑前再确保一次焦点：长任务中页面可能被其他操作
            # 抢焦点，构造时的一次确保覆盖不到后续任务。
            bridge.ensure_focus()
        if args.cloudweb_view and entry in (
            'EnvironmentMonitoringMain',
            # v3.8.0 起环境监测改走 Schedule 入口，导航覆盖两个入口都要注入，
            # 否则 Schedule 入口会漏掉 CloudWeb 导航覆盖（升级评估 2027-01-01 定）。
            'EnvironmentMonitoringSchedule',
        ):
            override = {**monitoring_navigation(resource), **override}
        print(f"[{label}] running entry={entry} override_nodes={len(override)}", flush=True)
        job = tasker.post_task(entry, override)
        job.wait()
        ok = job.succeeded
        print(f"[{label}] done succeeded={ok} status={job.status}", flush=True)
        return ok

    def shot(path):
        try:
            from PIL import Image
            img = controller.post_screencap().wait().get()
            Image.fromarray(img).save(path)
            print(f"screenshot saved: {path}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"screenshot failed: {e}", flush=True)

    if args.mxu_instance:
        seq = load_mxu_instance(Path(args.mxu_config), args.mxu_instance)
        print(f"MXU instance {args.mxu_instance!r}: {len(seq)} tasks queued", flush=True)
        results = []
        for i, (tname, choice) in enumerate(seq, 1):
            entry, override = iface.resolve_task(tname, choice)
            ok = run_one(entry, override, f"{i}/{len(seq)} {tname}")
            results.append((tname, ok))
            if args.screenshot:
                shot(args.screenshot.replace("{n}", f"{i:02d}_{tname}").replace("{task}", tname))
        print("=== MXU instance summary ===", flush=True)
        for tname, ok in results:
            print(f"  {'OK ' if ok else 'FAIL'} {tname}", flush=True)
        tasks_ok = all(ok for _, ok in results)
    else:
        if args.task:
            entry, override = iface.resolve_task(args.task)
        elif args.entry:
            entry, override = args.entry, {}
        else:
            print("need --task or --entry or --mxu-instance", file=sys.stderr)
            return 2

        tasks_ok = run_one(entry, override, args.task or entry)
        if args.screenshot:
            shot(args.screenshot)

    # 任务失败也执行收尾，优先向调用方报告任务本身的失败。
    exit_ok = do_exit_cloud()
    if not tasks_ok:
        return 1
    return 0 if exit_ok else 3


if __name__ == "__main__":
    sys.exit(main())
