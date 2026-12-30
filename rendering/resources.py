"""Pure-stdlib host CPU, RAM, and disk resource monitor."""

from __future__ import annotations

import ctypes
import os
import platform
import shutil
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.common import RenderProfile
from rendering.profiles import list_render_profiles


class HostResourceSnapshot(BaseModel):
    """Observed host hardware resources and render-profile advisories."""

    model_config = ConfigDict(extra="forbid")

    os_platform: str
    cpu_logical_cores: int
    total_ram_gb: float | None = None
    available_ram_gb: float | None = None
    ram_used_percent: float | None = None
    disk_path: str
    disk_total_gb: float
    disk_free_gb: float
    disk_used_percent: float
    profile_suitability: dict[str, dict[str, object]]


def _read_memory_gb() -> tuple[float | None, float | None, float | None]:
    """Read total/available physical RAM using stdlib only (Windows + Linux)."""
    if platform.system() == "Windows":
        class _MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        mem = _MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
            total_gb = round(mem.ullTotalPhys / (1024 ** 3), 2)
            avail_gb = round(mem.ullAvailPhys / (1024 ** 3), 2)
            return total_gb, avail_gb, float(mem.dwMemoryLoad)
        return None, None, None

    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        values: dict[str, int] = {}
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                values[parts[0].rstrip(":")] = int(parts[1])
        total_kb = values.get("MemTotal")
        avail_kb = values.get("MemAvailable", values.get("MemFree"))
        if total_kb and avail_kb is not None:
            total_gb = round(total_kb / (1024 ** 2), 2)
            avail_gb = round(avail_kb / (1024 ** 2), 2)
            used_pct = round(((total_kb - avail_kb) / total_kb) * 100.0, 1)
            return total_gb, avail_gb, used_pct

    return None, None, None


def inspect_host_resources(target_path: Path = Path(".")) -> HostResourceSnapshot:
    """Measure CPU cores, RAM, and disk space without extra dependencies."""
    resolved = Path(target_path).resolve()
    probe_dir = resolved if resolved.exists() else Path(".")
    usage = shutil.disk_usage(probe_dir)
    disk_total = round(usage.total / (1024 ** 3), 2)
    disk_free = round(usage.free / (1024 ** 3), 2)
    disk_used_pct = round(((usage.total - usage.free) / usage.total) * 100.0, 1) if usage.total else 0.0

    total_ram, avail_ram, ram_used_pct = _read_memory_gb()
    suitability: dict[str, dict[str, object]] = {}

    for prof in list_render_profiles():
        warnings: list[str] = []
        if total_ram is not None and total_ram < prof.min_ram_gb:
            warnings.append(
                f"Host RAM ({total_ram} GB) is below recommended {prof.min_ram_gb} GB for '{prof.profile.value}'."
            )
        if disk_free < prof.min_disk_free_gb:
            warnings.append(
                f"Free disk ({disk_free} GB) is below recommended {prof.min_disk_free_gb} GB."
            )
        if prof.profile == RenderProfile.HIGH_QUALITY and prof.cloud_recommended:
            warnings.append("Cloud rendering recommended (optional; requires explicit approval).")

        suitability[prof.profile.value] = {
            "recommended_locally": (total_ram is None or total_ram >= prof.min_ram_gb) and disk_free >= prof.min_disk_free_gb,
            "warnings": warnings,
        }

    return HostResourceSnapshot(
        os_platform=platform.platform(),
        cpu_logical_cores=os.cpu_count() or 1,
        total_ram_gb=total_ram,
        available_ram_gb=avail_ram,
        ram_used_percent=ram_used_pct,
        disk_path=str(probe_dir),
        disk_total_gb=disk_total,
        disk_free_gb=disk_free,
        disk_used_percent=disk_used_pct,
        profile_suitability=suitability,
    )
