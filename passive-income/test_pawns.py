import os
import json
import urllib.request
import urllib.error

def load_env(path=".env"):
    env = {}
    if not os.path.exists(path):
        raise FileNotFoundError(f"No se encontró el archivo {path}")
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env

env = load_env(".env")
email = env.get("PAWNS_EMAIL")
password = env.get("PAWNS_PASSWORD")

if not email or not password:
    print("Faltan PAWNS_EMAIL o PAWNS_PASSWORD en el archivo .env")
    exit(1)

url = "https://api.pawns.app/api/v1/users/tokens"
payload = json.dumps({"email": email, "password": password}).encode("utf-8")

req = urllib.request.Request(
    url,
    data=payload,
    headers={
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0"
    },
    method="POST"
)

try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        print(f"HTTP {resp.status}")
        print(resp.read().decode("utf-8", errors="ignore")[:500])
except urllib.error.HTTPError as e:
    print(f"Error HTTP {e.code}:")
    print(e.read().decode("utf-8", errors="ignore")[:500])
except Exception as e:
    print(f"Error de conexión: {e}")
