"""
Almacén en memoria volátil de telemetría (Ring Buffer + mapa por nodo).
Diseñado para operar con consumo mínimo de RAM (<50 MB) sin base de datos externa.
"""

from collections import deque
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

MAX_HISTORY_ENTRIES = 100
MAX_NODES = 20


class TelemetryStore:
    def __init__(self, maxlen: int = MAX_HISTORY_ENTRIES, max_nodes: int = MAX_NODES):
        self._buffer: deque = deque(maxlen=maxlen)
        self._latest: Optional[Dict[str, Any]] = None
        self._by_node: Dict[str, Dict[str, Any]] = {}
        self._max_nodes = max_nodes

    def add(self, telemetry: Dict[str, Any]) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        telemetry.setdefault("received_at", now_iso)
        telemetry["received_at"] = now_iso
        node = str(telemetry.get("node_name") or "unknown")[:64]
        telemetry["node_name"] = node
        if node not in self._by_node and len(self._by_node) >= self._max_nodes:
            # Reemplaza la entrada más antigua si se alcanza el tope.
            oldest = min(self._by_node, key=lambda k: self._by_node[k].get("received_at", ""))
            self._by_node.pop(oldest, None)
        self._by_node[node] = telemetry
        self._latest = telemetry
        self._buffer.append(telemetry)

    def seed_node(self, node: str, telemetry: Dict[str, Any]) -> None:
        """Precarga histórica desde Supabase al arrancar sin sobrescribir datos en vivo."""
        node_key = node[:64]
        if node_key in self._by_node:
            return
        if len(self._by_node) >= self._max_nodes:
            return
        telemetry["node_name"] = node_key
        telemetry["hydrated"] = True
        self._by_node[node_key] = telemetry
        if self._latest is None:
            self._latest = telemetry

    def get_latest(self) -> Optional[Dict[str, Any]]:
        return self._latest

    def get_by_node(self) -> Dict[str, Dict[str, Any]]:
        return dict(self._by_node)

    def get_history(self) -> List[Dict[str, Any]]:
        return list(self._buffer)

    def count(self) -> int:
        return len(self._buffer)


store = TelemetryStore()


class DeviceMetricsStore:
    """Última métrica de tráfico de contenedores y MystNodes por dispositivo (memoria volátil)."""

    MAX_DEVICES = 20

    def __init__(self):
        self._latest: Dict[str, Dict[str, Any]] = {}

    def set(self, device: str, payload: Dict[str, Any]) -> None:
        if device not in self._latest and len(self._latest) >= self.MAX_DEVICES:
            raise ValueError("Límite de dispositivos alcanzado")
        payload["received_at"] = datetime.now(timezone.utc).isoformat()
        payload.pop("hydrated", None)
        self._latest[device] = payload

    def seed_device(self, device: str, payload: Dict[str, Any]) -> None:
        """Precarga histórica desde Supabase al arrancar sin sobrescribir datos en vivo."""
        dev_key = device[:64]
        if dev_key in self._latest or len(self._latest) >= self.MAX_DEVICES:
            return
        payload["hydrated"] = True
        self._latest[dev_key] = payload

    def all(self) -> Dict[str, Dict[str, Any]]:
        return dict(self._latest)


metrics_store = DeviceMetricsStore()
