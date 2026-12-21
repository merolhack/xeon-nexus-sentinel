import base64
import json
import os
import re
import socket
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection

API_URL = os.environ["METRICS_API_URL"]
API_TOKEN = os.environ["METRICS_API_TOKEN"]
DEVICE_NAME = os.environ.get("DEVICE_NAME", "win11-laptop")
TARGETS = [t.strip() for t in os.environ.get("TARGET_CONTAINERS", "packetstream,earnapp,honeygain").split(",") if t.strip()]
INTERVAL = int(os.environ.get("INTERVAL_SEC", "120"))
CHECK_INTERVAL = max(5, min(int(os.environ.get("CHECK_INTERVAL_SEC", "30")), INTERVAL))
STATE_FILE = os.environ.get("STATE_FILE", "/data/state.json")
DAY_UTC_OFFSET_HOURS = int(os.environ.get("DAY_UTC_OFFSET_HOURS", "-6"))

# MystNodes TequilAPI (opcional; desactivar poniendo MYST_API_URL vacío)
MYST_API_URL = os.environ.get("MYST_API_URL", "http://host.docker.internal:4050").strip().rstrip("/")
MYST_AUTH_USER = os.environ.get("MYST_AUTH_USER", "").strip()
MYST_AUTH_PASS = os.environ.get("MYST_AUTH_PASS", "")
MYST_HOST_HEADER = os.environ.get("MYST_HOST_HEADER", "").strip()

_DURATION_RE = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s)?")
_WEI = 10 ** 18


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


def parse_go_duration_seconds(value):
    if not isinstance(value, str) or not value:
        return 0
    m = _DURATION_RE.fullmatch(value.strip())
    if not m:
        return 0
    hours = int(m.group(1) or 0)
    minutes = int(m.group(2) or 0)
    seconds = float(m.group(3) or 0.0)
    return int(hours * 3600 + minutes * 60 + seconds)


def _myst_get(path, timeout=5.0):
    parsed = urllib.parse.urlparse(MYST_API_URL)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    # TequilAPI bloquea Host != 127.0.0.1:<port> (anti DNS-rebinding).
    headers = {
        "Accept": "application/json",
        "Host": MYST_HOST_HEADER or f"127.0.0.1:{port}",
    }
    if MYST_AUTH_USER and MYST_AUTH_PASS:
        token = base64.b64encode(f"{MYST_AUTH_USER}:{MYST_AUTH_PASS}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = f"Basic {token}"
    req = urllib.request.Request(f"{MYST_API_URL}{path}", headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _safe_float(val):
    try:
        return round(float(val), 6) if val is not None else None
    except Exception:
        return None


def get_myst_status():
    """Consulta salud, uptime, servicios y ganancias de MystNodes sin exponer identidades 0x."""
    if not MYST_API_URL:
        return None
    try:
        hc = _myst_get("/healthcheck")
    except Exception:
        return {"status": "offline", "authenticated": False}

    uptime_raw = hc.get("uptime")
    out = {
        "status": "running",
        "version": str(hc.get("version") or "")[:32] or None,
        "uptime": str(uptime_raw)[:64] if uptime_raw else None,
        "uptime_s": parse_go_duration_seconds(uptime_raw),
        "monitoring_status": None,
        "services_running": 0,
        "services_total": 0,
        "authenticated": False,
        "earnings_total_myst": None,
        "earnings_claimable_myst": None,
        "earnings_30d_myst": None,
        "sessions_count_30d": None,
        "bytes_received_30d": None,
        "bytes_sent_30d": None,
    }

    try:
        mon = _myst_get("/node/monitoring-status")
        if isinstance(mon, dict) and mon.get("status"):
            out["monitoring_status"] = str(mon["status"])[:32]
    except Exception:
        pass

    try:
        svcs = _myst_get("/services")
        if isinstance(svcs, list):
            out["services_total"] = len(svcs)
            out["services_running"] = sum(
                1 for s in svcs if isinstance(s, dict) and str(s.get("status", "")).lower() == "running"
            )
    except Exception:
        pass

    try:
        agg = _myst_get("/sessions/stats-aggregated")
        stats = (agg or {}).get("stats") or {}
        if isinstance(stats, dict) and stats:
            out["sessions_count_30d"] = int(stats.get("count") or 0)
            out["bytes_received_30d"] = max(int(stats.get("sum_bytes_received") or 0), 0)
            out["bytes_sent_30d"] = max(int(stats.get("sum_bytes_sent") or 0), 0)
            if stats.get("sum_tokens") is not None:
                out["earnings_30d_myst"] = round(float(stats["sum_tokens"]) / _WEI, 6)
            out["authenticated"] = True
    except Exception:
        pass

    try:
        ids = (_myst_get("/identities") or {}).get("identities") or []
        if ids and isinstance(ids[0], dict) and ids[0].get("id"):
            # Nunca se envía el identificador 0x ni channel_address al relay.
            detail = _myst_get(f"/identities/{ids[0]['id']}")
            total_tok = (detail.get("earnings_total_tokens") or {}).get("human")
            claim_tok = (detail.get("earnings_tokens") or {}).get("human")
            out["earnings_total_myst"] = _safe_float(total_tok)
            out["earnings_claimable_myst"] = _safe_float(claim_tok)
            if out["earnings_total_myst"] is not None:
                out["authenticated"] = True
    except Exception:
        pass

    return out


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


def _status_signature(containers, myst):
    sig = {k: v["status"] for k, v in containers.items()}
    if myst is not None:
        sig["_myst"] = myst.get("status")
    return sig


if __name__ == "__main__":
    state = load_state()
    last_post_mono = 0.0
    last_sig = None

    while True:
        containers = {name: apply_daily_delta(state, name, get_container_stats(name)) for name in TARGETS}
        save_state(state)
        myst = get_myst_status()
        sig = _status_signature(containers, myst)
        now_mono = time.monotonic()
        status_changed = last_sig is not None and sig != last_sig
        interval_elapsed = (now_mono - last_post_mono) >= INTERVAL

        if last_post_mono == 0.0 or status_changed or interval_elapsed:
            payload = {
                "device": DEVICE_NAME,
                "timestamp": int(time.time()),
                "containers": containers,
            }
            if myst is not None:
                payload["myst"] = myst
            try:
                code = send_metrics(payload)
                last_post_mono = now_mono
                last_sig = sig
                summary = {k: (v["status"], v["rx_today"], v["tx_today"]) for k, v in containers.items()}
                myst_tag = (
                    f" myst={myst['status']}({myst.get('earnings_total_myst')}MYST)"
                    if myst is not None
                    else ""
                )
                reason = "change" if status_changed else "tick"
                print(f"[OK {code}] ({reason}) device={DEVICE_NAME} {summary}{myst_tag}", flush=True)
            except Exception as e:
                print(f"[ERR] {e}", flush=True)

        time.sleep(CHECK_INTERVAL)
