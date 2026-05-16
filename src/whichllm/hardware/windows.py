"""Windows GPU detection via Win32_VideoController."""

from __future__ import annotations

import json
import logging
import subprocess

from whichllm.constants import GPU_BANDWIDTH
from whichllm.hardware.types import GPUInfo

logger = logging.getLogger(__name__)


def _lookup_bandwidth(name: str) -> float | None:
    name_upper = name.upper()
    for key in sorted(GPU_BANDWIDTH, key=len, reverse=True):
        if key.upper() in name_upper:
            return GPU_BANDWIDTH[key]
    return None


def _vendor_from_name(name: str) -> str | None:
    name_lower = name.lower()
    if any(token in name_lower for token in ("amd", "radeon")):
        return "amd"
    if "intel" in name_lower:
        return "intel"
    return None


def _parse_adapter_ram(value: object) -> int:
    if value is None:
        return 0
    try:
        ram = int(value)
    except (TypeError, ValueError):
        return 0
    return max(ram, 0)


def detect_windows_gpus() -> list[GPUInfo]:
    """Detect non-NVIDIA Windows GPUs. Returns empty list on failure."""
    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "Get-CimInstance Win32_VideoController | "
                    "Select-Object Name,AdapterRAM | ConvertTo-Json"
                ),
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.SubprocessError, OSError) as e:
        logger.debug(f"Windows GPU detection failed: {e}")
        return []

    if result.returncode != 0 or not result.stdout.strip():
        return []

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        logger.debug("Failed to parse Windows GPU JSON")
        return []

    entries = data if isinstance(data, list) else [data]
    gpus: list[GPUInfo] = []
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("Name") or "").strip()
        if not name:
            continue
        vendor = _vendor_from_name(name)
        if vendor is None:
            continue
        vram_bytes = _parse_adapter_ram(entry.get("AdapterRAM"))
        key = f"{vendor}:{name}:{vram_bytes}"
        if key in seen:
            continue
        seen.add(key)
        gpus.append(
            GPUInfo(
                name=name,
                vendor=vendor,
                vram_bytes=vram_bytes,
                memory_bandwidth_gbps=_lookup_bandwidth(name),
            )
        )
    return gpus
