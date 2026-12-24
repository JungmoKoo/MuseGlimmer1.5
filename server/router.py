#!/usr/bin/env python3
"""One address for Muse Glimmer 1.5 30B: text goes to the fastest engine, images to one that can see.

  text        -> Splash (server/splash.sh); with the vision tower it does not fit in 24 GB
  image       -> oMLX   (server/omlx.sh), vision tower + drafter
  image_long  -> oMLX without the drafter, once a conversation with images passes MUSE_LONG tokens: slower, but
                 128K tokens fit in memory

Only one engine is in memory at a time. Short text requests that arrive while oMLX is loaded are answered there
without waiting. --back seconds after the last image request, and half of that after the last request of any kind,
the router goes back to Splash on its own.

  python3 server/router.py [--port 8080] [--back 180]      web chat: http://127.0.0.1:8080
"""
import argparse
import atexit
import http.client
import json
import mimetypes
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
LOGS = os.path.join(ROOT, "state", "logs")
_SPLASH = os.path.realpath(shutil.which("splash") or "/opt/homebrew/bin/splash")
WEB = os.path.join(os.path.dirname(_SPLASH), "..", "libexec", "server")  # Splash's chat page, also used in image mode
MODEL = "muse-glimmer-1.5-30b"
CTX = 131072
LONG = int(os.environ.get("MUSE_LONG", 16000))  # estimated tokens above which oMLX must run without the drafter
FAST_PORT, VISION_PORT = 8082, 8084
IMAGE_TYPES = {"image_url", "image", "input_image", "video_url", "input_video"}
DOUBLED = re.compile(rb'("name"\s*:\s*")([\w-]+)\.\2"')  # Splash 1.9.1 sometimes returns read.read (issue #1385)

ENGINES = {
    "text": {"port": FAST_PORT, "ready": "/ready", "model": MODEL,
             "cmd": [f"{ROOT}/server/splash.sh"],
             "env": {"PORT": str(FAST_PORT)}},
    "image": {"port": VISION_PORT, "ready": "/v1/models", "model": "Muse-Glimmer-1.5-30B-INT4-g128",
              "cmd": [f"{ROOT}/server/omlx.sh"], "env": {"PORT": str(VISION_PORT)}},
    "image_long": {"port": VISION_PORT, "ready": "/v1/models", "model": "Muse-Glimmer-1.5-30B-INT4-g128",
                   "cmd": [f"{ROOT}/server/omlx.sh"], "env": {"PORT": str(VISION_PORT), "LONG": "1"}},
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


AWAKE_S = 600  # the Mac may sleep this long after the last request: agents run tools between two requests


class Pool:
    def __init__(self, back_s):
        self.cv = threading.Condition()
        self.kind = None
        self.proc = None
        self.active = 0
        self.switching = False
        self.last_image = 0.0
        self.fallback_until = 0.0
        self.back_s = back_s
        self.last_request = 0.0
        self.awake = None

    def _keep_awake(self):  # called with the lock held
        """No idle sleep while requests run and shortly after, instead of for as long as the server is up."""
        want = self.active > 0 or time.time() - self.last_request < AWAKE_S
        if want and (self.awake is None or self.awake.poll() is not None):
            self.awake = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
        elif not want and self.awake is not None:
            self.awake.terminate()
            self.awake.wait()
            self.awake = None

    def _stop(self):
        if self.proc and self.proc.poll() is None:
            os.killpg(self.proc.pid, signal.SIGTERM)
            try:
                self.proc.wait(20)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, signal.SIGKILL)
                self.proc.wait()
        self.proc = None

    def _start(self, kind):
        e = ENGINES[kind]
        out = open(f"{LOGS}/{kind}.log", "ab")
        self.proc = subprocess.Popen(e["cmd"], env={**os.environ, **e["env"]}, stdout=out, stderr=out,
                                     stdin=subprocess.DEVNULL, start_new_session=True)
        t0 = time.time()
        while time.time() - t0 < 600:  # the first start on a Mac also prepares the engine
            if self.proc.poll() is not None:
                raise RuntimeError(f"{kind} engine exited, see state/logs/{kind}.log")
            try:
                c = http.client.HTTPConnection("127.0.0.1", e["port"], timeout=5)
                c.request("GET", e["ready"])
                if c.getresponse().status == 200:
                    return
            except OSError:
                pass
            time.sleep(0.25)
        raise RuntimeError(f"{kind} engine did not become ready")

    def _switch(self, kind, long=False):  # called with switching=True and no active request, lock released
        t0 = time.time()
        log(f"switching {self.kind} -> {kind}")
        self._stop()
        self.kind = None
        # right after a stop macOS may still be reclaiming memory: one retry; then oMLX answers text too
        plan = [kind, kind] + (["image_long" if long else "image"] if kind == "text" else [])
        for i, k in enumerate(plan):
            try:
                self._start(k)
                break
            except RuntimeError as err:
                self._stop()
                if i == len(plan) - 1:
                    raise
                log(f"{err}; trying {plan[i + 1]}")
                time.sleep(5)
        if k != kind:
            log("not enough free memory for Splash: close other apps; trying again after the idle time")
            self.last_image = time.time()
            self.fallback_until = time.time() + self.back_s
        kind = k
        self.kind = kind
        log(f"{kind} engine ready in {time.time() - t0:.1f}s")

    def _target(self, need_image, long):
        if need_image:
            return "image_long" if long else "image"
        if time.time() < self.fallback_until:  # Splash did not fit a moment ago: do not retry on every request
            return "image_long" if long else self.kind
        # short text is answered by whatever is loaded; long text never goes beside the drafter and vision tower
        return "image" if self.kind == "image" and not long else "text"

    def acquire(self, need_image, long=False):
        with self.cv:
            while True:
                if self.switching:
                    self.cv.wait()
                    continue
                alive = self.proc is not None and self.proc.poll() is None
                target = self._target(need_image, long) if alive or need_image else "text"
                if alive and self.kind == target:
                    break
                if self.active:
                    self.cv.wait()
                    continue
                self.switching = True
                self.cv.release()
                err = None
                try:
                    self._switch(target, long)
                except Exception as e:  # noqa: BLE001 - reported to the client
                    err = e
                finally:
                    self.cv.acquire()
                    self.switching = False
                    self.cv.notify_all()
                if err:
                    raise err
            self.active += 1
            self._keep_awake()
            if need_image:
                self.last_image = time.time()
            return ENGINES[self.kind]

    def release(self):
        with self.cv:
            self.active -= 1
            self.last_request = time.time()
            if self.kind != "text":
                self.last_image = max(self.last_image, time.time() - self.back_s / 2)
            self.cv.notify_all()

    def go_back_loop(self):
        while True:
            time.sleep(5)
            with self.cv:
                self._keep_awake()
                due = (self.kind in ("image", "image_long") and not self.active and not self.switching
                       and time.time() - self.last_image > self.back_s)
                if not due:
                    continue
                self.switching = True
            try:
                self._switch("text")
            except Exception as e:  # noqa: BLE001 - the next request tries again
                log("switch back failed:", e)
            with self.cv:
                self.switching = False
                self.cv.notify_all()


def has_image(o):
    if isinstance(o, dict):
        return o.get("type") in IMAGE_TYPES or any(has_image(v) for v in o.values() if isinstance(v, (dict, list)))
    return isinstance(o, list) and any(has_image(v) for v in o)


def estimate_tokens(o):
    """Rough and on the high side: about 3.5 ASCII characters a token, 1.3 for Korean; 1,000 an image."""
    if isinstance(o, str):
        if o.startswith("data:"):
            return 1000
        ascii_n = len(o.encode("ascii", "ignore"))
        return ascii_n / 3.5 + (len(o) - ascii_n) / 1.3
    if isinstance(o, dict):
        return sum(estimate_tokens(v) for v in o.values())
    return sum(estimate_tokens(v) for v in o) if isinstance(o, list) else 0


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    pool = None

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _local(self):
        """Refuse other host names, so that a web page cannot reach the server through DNS rebinding."""
        if (self.headers.get("Host") or "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost"):
            return True
        self.close_connection = True
        self._send(403, {"error": {"message": "use http://127.0.0.1 or http://localhost"}})
        return False

    def do_GET(self):
        if not self._local():
            return None
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            return self._send(200, open(f"{WEB}/chat.html", "rb").read(), "text/html; charset=utf-8")
        if path.startswith("/chat-assets/") or path in ("/favicon.ico", "/favicon.svg"):
            name = "favicon.svg" if path.startswith("/favicon") else "chat-assets/" + os.path.basename(path)
            if os.path.isfile(f"{WEB}/{name}"):
                return self._send(200, open(f"{WEB}/{name}", "rb").read(),
                                  mimetypes.guess_type(name)[0] or "application/octet-stream")
            return self._send(404, {"error": {"message": "not found"}})
        if path in ("/health", "/ready"):
            return self._send(200, {"status": "ok", "engine": self.pool.kind, "active": self.pool.active,
                                    "switching": self.pool.switching})
        if path == "/v1/models":
            return self._send(200, {"object": "list", "data": [{
                "id": MODEL, "object": "model", "created": 0, "owned_by": "muse-router", "context_length": CTX,
                "max_model_len": CTX, "vision": True, "input_modalities": ["text", "image"],
                "reasoning": {"thinks": True, "efforts": ["low", "medium", "high", "xhigh"], "default": "xhigh"}}]})
        return self._send(404, {"error": {"message": f"{path} is not served by the router"}})

    def do_POST(self):
        if not self._local():
            return None
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            return self._send(400, {"error": {"message": "request body is not JSON"}})
        try:
            engine = self.pool.acquire(has_image(body), estimate_tokens(body) > LONG)
        except Exception as e:  # noqa: BLE001
            return self._send(503, {"error": {"message": f"engine start failed: {e}"}})
        conn = None
        try:
            body["model"] = engine["model"]
            conn = http.client.HTTPConnection("127.0.0.1", engine["port"], timeout=3600)
            conn.request("POST", self.path, json.dumps(body).encode(), {"Content-Type": "application/json"})
            r = conn.getresponse()
            ctype = r.getheader("Content-Type") or "application/json"
            if "event-stream" not in ctype:
                return self._send(r.status, DOUBLED.sub(rb'\1\2"', r.read()), ctype)
            self.send_response(r.status)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for line in r:  # one SSE line at a time
                line = DOUBLED.sub(rb'\1\2"', line)
                self.wfile.write(b"%x\r\n%s\r\n" % (len(line), line))
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True  # the client left: closing upstream cancels the generation
        except (OSError, http.client.HTTPException) as e:
            log("upstream error:", repr(e))
            self.close_connection = True
        finally:
            if conn:
                conn.close()
            self.pool.release()


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):  # clients dropping a kept-alive connection is normal
        if not isinstance(sys.exc_info()[1], (ConnectionResetError, BrokenPipeError)):
            super().handle_error(request, client_address)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--back", type=float, default=180, help="seconds without images before returning to Splash")
    a = ap.parse_args()
    os.makedirs(LOGS, exist_ok=True)
    pool = Handler.pool = Pool(a.back)
    atexit.register(pool._stop)
    for s in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda *_: sys.exit(0))
    server = Server(("127.0.0.1", a.port), Handler)
    pool.acquire(False)
    pool.release()
    threading.Thread(target=pool.go_back_loop, daemon=True).start()
    log(f"ready: http://127.0.0.1:{a.port}  (text: Splash, images: oMLX)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
