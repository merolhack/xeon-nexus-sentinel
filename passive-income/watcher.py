import os
import time
import json
import urllib.request
from datetime import datetime, timezone, timedelta
from http.client import HTTPConnection
import socket

API_URL = os.environ["METRICS_API_URL"]
API_TOKEN = os.environ["METRICS_API_TOKEN"]
DEVICE_NAME = os.environ.get("DEVICE_NAME", "win11-laptop")
TARGETS = ["packetstream", "earnapp"]
INTERVAL = int(os.environ.get("INTERVAL_SEC", "60"))
# Los contadores RX/TX de Docker son acumulados desde el arranque del contenedor.
# Se calculan deltas diarios y se persisten para sobrevivir reinicios del watcher.
STATE_FILE = os.environ.get("STATE_FILE", "/data/state.json")
DAY_UTC_OFFSET_HOURS = int(os.environ.get("DAY_UTC_OFFSET_HOURS", "-6"))


class UnixHTTPConnection(HTTPConnection):
    def __init__(self, socket_path):
        super().__init__("localhost")
        self.socket_path = socket_path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(self.socket_path)


def docker_get(conn, path):
    conn.request("GET", path)
    resp = conn.getresponse()
    body = resp.read().decode("utf-8")
    return resp.status, (json.loads(body) if body else {})


def get_container_stats(name):
    conn = UnixHTTPConnection("/var/run/docker.sock")
    try:
        code, info = docker_get(conn, f"/containers/{name}/json")
        if code != 200:
            return {"status": "offline", "rx_bytes": 0, "tx_bytes": 0}
        state = info.get("State", {}).get("Status", "unknown")
        if state != "running":
            return {"status": state, "rx_bytes": 0, "tx_bytes": 0}
        code, data = docker_get(conn, f"/containers/{name}/stats?stream=false&one-shot=true")
        if code != 200:
            return {"status": "error", "rx_bytes": 0, "tx_bytes": 0}
        networks = data.get("networks", {})
        rx = sum(v.get("rx_bytes", 0) for v in networks.values())
        tx = sum(v.get("tx_bytes", 0) for v in networks.values())
        return {"status": "running", "rx_bytes": rx, "tx_bytes": tx}
    except Exception:
        return {"status": "error", "rx_bytes": 0, "tx_bytes": 0}
    finally:
        conn.close()


def today():
    now = datetime.now(timezone.utc) + timedelta(hours=DAY_UTC_OFFSET_HOURS)
    return now.strftime("%Y-%m-%d")


def load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state):
    try:
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        tmp = STATE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f)
        os.replace(tmp, STATE_FILE)
    except Exception as e:
        print(f"[WARN] no se pudo guardar estado: {e}", flush=True)


def apply_daily_delta(state, name, stats):
    """Agrega rx_today/tx_today a stats usando deltas entre muestras."""
    day = today()
    s = state.get(name) or {"last_rx": None, "last_tx": None, "day": day, "rx_today": 0, "tx_today": 0}
    if s.get("day") != day:
        s["day"], s["rx_today"], s["tx_today"] = day, 0, 0
    if stats["status"] == "running":
        rx, tx = stats["rx_bytes"], stats["tx_bytes"]
        if s["last_rx"] is not None:
            # Si el contador bajó, el contenedor se recreó: el valor actual es todo nuevo tráfico.
            s["rx_today"] += rx if rx < s["last_rx"] else rx - s["last_rx"]
            s["tx_today"] += tx if tx < s["last_tx"] else tx - s["last_tx"]
        s["last_rx"], s["last_tx"] = rx, tx
    state[name] = s
    stats["rx_today"] = s["rx_today"]
    stats["tx_today"] = s["tx_today"]
    return stats


def send_metrics(payload):
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_TOKEN}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status


if __name__ == "__main__":
    state = load_state()
    while True:
        containers = {name: apply_daily_delta(state, name, get_container_stats(name)) for name in TARGETS}
        save_state(state)
        payload = {
            "device": DEVICE_NAME,
            "timestamp": int(time.time()),
            "containers": containers,
        }
        try:
            code = send_metrics(payload)
            summary = {k: (v["status"], v["rx_today"], v["tx_today"]) for k, v in containers.items()}
            print(f"[OK {code}] device={payload['device']} {summary}", flush=True)
        except Exception as e:
            print(f"[ERR] {e}", flush=True)
        time.sleep(INTERVAL)
