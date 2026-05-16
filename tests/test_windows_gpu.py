"""Tests for Windows GPU detection."""

from __future__ import annotations

import json
import subprocess

from whichllm.hardware import windows


def test_detect_windows_amd_gpu(monkeypatch):
    output = json.dumps(
        {
            "Name": "AMD Radeon RX 9060 XT",
            "AdapterRAM": 16 * 1024**3,
        }
    )

    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 0, stdout=output, stderr="")

    monkeypatch.setattr(windows.subprocess, "run", fake_run)

    gpus = windows.detect_windows_gpus()

    assert len(gpus) == 1
    assert gpus[0].name == "AMD Radeon RX 9060 XT"
    assert gpus[0].vendor == "amd"
    assert gpus[0].vram_bytes == 16 * 1024**3


def test_detect_windows_intel_gpu_list(monkeypatch):
    output = json.dumps(
        [
            {
                "Name": "Intel(R) Arc(TM) Graphics",
                "AdapterRAM": None,
            },
            {
                "Name": "Microsoft Basic Display Adapter",
                "AdapterRAM": 0,
            },
        ]
    )

    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 0, stdout=output, stderr="")

    monkeypatch.setattr(windows.subprocess, "run", fake_run)

    gpus = windows.detect_windows_gpus()

    assert len(gpus) == 1
    assert gpus[0].name == "Intel(R) Arc(TM) Graphics"
    assert gpus[0].vendor == "intel"
    assert gpus[0].vram_bytes == 0


def test_detect_windows_gpu_returns_empty_on_command_failure(monkeypatch):
    def fake_run(*args, **kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(windows.subprocess, "run", fake_run)

    assert windows.detect_windows_gpus() == []
