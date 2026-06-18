#!/usr/bin/env python3
"""Read-only helper for inspecting NS3_Factory without writing to it."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path


DEFAULT_ROOT = Path(r"D:\Desktop\NS3_Factory")
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", "build", "build-vs", ".run_tmp"}


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


class NS3FactoryReadonlyAdapter:
    def __init__(self, root: str | Path | None = None, workspace_output: str | Path | None = None) -> None:
        self.root = Path(root or os.environ.get("NS3_FACTORY_ROOT", DEFAULT_ROOT)).resolve()
        self.workspace_output = Path(workspace_output or Path(__file__).resolve().parents[1] / "results" / "ns3_factory_adapted").resolve()
        self.workspace_output.mkdir(parents=True, exist_ok=True)
        self.command_log = self.workspace_output / "adapter_command_log.txt"

    def assert_readonly_target(self, path: Path) -> None:
        resolved = path.resolve()
        try:
            resolved.relative_to(self.root)
        except ValueError:
            return
        raise RuntimeError(f"refusing to write inside NS3_FACTORY_ROOT: {resolved}")

    def safe_write_text(self, relative_or_abs: str | Path, text: str) -> Path:
        path = Path(relative_or_abs)
        if not path.is_absolute():
            path = self.workspace_output / path
        self.assert_readonly_target(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def copy_from_root(self, source: str | Path, dest_relative: str | Path) -> Path:
        source_path = Path(source)
        if not source_path.is_absolute():
            source_path = self.root / source_path
        source_path = source_path.resolve()
        source_path.relative_to(self.root)
        dest = self.workspace_output / dest_relative
        self.assert_readonly_target(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, dest)
        return dest

    def walk_files(self, suffixes: tuple[str, ...] | None = None, name_contains: tuple[str, ...] = (), limit: int = 50000) -> list[Path]:
        if not self.root.exists():
            return []
        out: list[Path] = []
        visited = 0
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for filename in filenames:
                visited += 1
                path = Path(dirpath) / filename
                name = filename.lower()
                if suffixes and path.suffix.lower() not in suffixes:
                    continue
                if name_contains and not any(tok.lower() in name for tok in name_contains):
                    continue
                out.append(path)
                if len(out) >= limit or visited >= limit:
                    return out
            if visited >= limit:
                return out
        return out

    def find_python_tool(self, name: str) -> Path | None:
        matches = self.walk_files(suffixes=(".py",), name_contains=(name,), limit=5000)
        return matches[0] if matches else None

    def find_executables(self, name_contains: tuple[str, ...], limit: int = 100) -> list[Path]:
        matches = self.walk_files(suffixes=(".exe",), name_contains=name_contains, limit=50000)
        filtered = [path for path in matches if ".venv" not in path.parts and "node_modules" not in path.parts]
        return filtered[:limit]

    def snapshot(self, sample_hash_count: int = 20) -> dict[str, object]:
        files = self.walk_files(limit=50000)
        latest = 0
        total_size = 0
        hashes = []
        for path in files:
            try:
                stat = path.stat()
            except OSError:
                continue
            latest = max(latest, int(stat.st_mtime_ns))
            total_size += int(stat.st_size)
            if len(hashes) < sample_hash_count and stat.st_size <= 2_000_000:
                try:
                    hashes.append({"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
                except OSError:
                    pass
        return {
            "root": str(self.root),
            "exists": self.root.exists(),
            "file_count_limited": len(files),
            "total_size_limited": total_size,
            "latest_mtime_ns_limited": latest,
            "sample_hashes": hashes,
            "created_utc_hint": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

    def log_command(self, command: list[str], cwd: str | Path | None = None, executed: bool = False, returncode: int | None = None, note: str = "") -> None:
        self.command_log.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "command": command,
            "cwd": str(cwd or self.root),
            "executed": executed,
            "returncode": returncode,
            "note": note,
            "time_utc_hint": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        with self.command_log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def run_readonly_command(self, command: list[str], cwd: str | Path | None = None, timeout_s: int = 60) -> subprocess.CompletedProcess:
        cwd_path = Path(cwd or self.root).resolve()
        before = self.snapshot(sample_hash_count=0)
        result = subprocess.run(command, cwd=str(cwd_path), text=True, capture_output=True, timeout=timeout_s)
        after = self.snapshot(sample_hash_count=0)
        self.log_command(command, cwd_path, True, result.returncode, "readonly command executed; caller must inspect snapshot delta")
        if before.get("latest_mtime_ns_limited") != after.get("latest_mtime_ns_limited") or before.get("file_count_limited") != after.get("file_count_limited"):
            raise RuntimeError("external command appears to have modified NS3_FACTORY_ROOT; refusing result")
        return result

    def write_command_artifacts(self, stem: str, result: subprocess.CompletedProcess | None = None, error: str = "") -> dict[str, str]:
        artifacts: dict[str, str] = {}
        if result is not None:
            stdout_path = self.safe_write_text(f"{stem}.stdout.txt", result.stdout or "")
            stderr_path = self.safe_write_text(f"{stem}.stderr.txt", result.stderr or "")
            artifacts["stdout"] = str(stdout_path)
            artifacts["stderr"] = str(stderr_path)
        if error:
            error_path = self.safe_write_text(f"{stem}.error.txt", error)
            artifacts["error"] = str(error_path)
        return artifacts
