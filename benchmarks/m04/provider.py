"""Matched provider protocol and deterministic benchmark fixture."""
import json
import math
import subprocess
from dataclasses import dataclass

from .schema import REGIONAL, canonical_json
from .wire import to_wire


@dataclass(frozen=True)
class Reply:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    model_ms: float | None = None
    cost_usd: float | None = None


def fixture(task, profile, attempt):
    document = to_wire(task.entries, task.entry, profile)
    if attempt:
        return Reply(canonical_json(document).decode())
    root = next(region for region in document["regions"] if region["id"] == "/".join(task.entry))
    if task.key == "decision":
        root["steps"][0]["value"] -= 1
    elif task.key == "composition":
        next(step for step in root["steps"] if step["op"] == "call")["args"] = []
    elif task.key == "permission":
        root["contract"]["permissions"].append(dict(right="read", region="app/unapproved"))
    elif task.key == "repair":
        output = root["outputs"][0]
        if profile == REGIONAL:
            del output["out"]
        else:
            del output[1]
        return Reply("```json\n" + canonical_json(document).decode() + "\n```")
    return Reply(canonical_json(document).decode())


def external(command, request):
    """Call an explicitly configured, trusted executable via stdin/stdout."""
    response = subprocess.run(
        [command], input=canonical_json(request), capture_output=True, check=True, timeout=120,
    )
    if len(response.stdout) > 256_000:
        raise ValueError("provider response exceeds protocol limit")
    payload = json.loads(response.stdout)
    if not isinstance(payload, dict) or payload.get("model") != request["model"] or not isinstance(payload.get("text"), str):
        raise ValueError("provider must return requested model and text")
    for name in ("input_tokens", "output_tokens"):
        value = payload.get(name)
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"invalid provider metric {name}")
    if payload.get("output_tokens", 0) is not None and payload.get("output_tokens", 0) > request["max_output_tokens"]:
        raise ValueError("provider exceeded the output token budget")
    for name in ("model_ms", "cost_usd"):
        value = payload.get(name)
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
            raise ValueError(f"invalid provider metric {name}")
    return Reply(payload["text"], *(payload.get(field) for field in
                                   ("input_tokens", "output_tokens", "model_ms", "cost_usd")))
