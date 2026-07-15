"""All models under evaluation: local (zero Fireworks tokens) + every
chat-capable model on this Fireworks account, pulled live from /v1/models."""
import json
from pathlib import Path

LOCAL_MODELS = ["qwen2.5:7b", "lfm2.5:latest", "lfm2.5-64k:latest"]

_CATALOG_PATH = Path("/tmp/fw_models.json")


def fireworks_models() -> list[str]:
    data = json.loads(_CATALOG_PATH.read_text())
    return [m["id"] for m in data["data"] if m.get("supports_chat")]


def all_candidates() -> list[dict]:
    candidates = [{"id": m, "kind": "local"} for m in LOCAL_MODELS]
    candidates += [{"id": m, "kind": "fireworks"} for m in fireworks_models()]
    return candidates
