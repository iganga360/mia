"""Safe cross-platform Workstation / Desktop driver (Linux, macOS, Windows)."""

from __future__ import annotations

import os
import platform
import re
import shutil
import socket
import subprocess
import webbrowser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from mia.devices.base import DeviceDriver
from mia.models import ActionRequest, ActionResult, DeviceCapability, DeviceInfo, RiskTier


def is_safe_url(raw_url: str) -> bool:
    """Allow only absolute http/https URLs to prevent local file or JS URI execution."""
    parsed = urlparse(raw_url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _read_local_battery() -> dict[str, Any] | None:
    """Best-effort battery telemetry on Linux and macOS without extra dependencies."""
    sys_name = platform.system()
    if sys_name == "Linux":
        power_dir = Path("/sys/class/power_supply")
        if power_dir.exists():
            for entry in sorted(power_dir.glob("BAT*")):
                cap_file = entry / "capacity"
                status_file = entry / "status"
                if cap_file.exists():
                    try:
                        pct = int(cap_file.read_text(encoding="utf-8").strip())
                        st = status_file.read_text(encoding="utf-8").strip().lower() if status_file.exists() else "unknown"
                        return {"battery": pct, "charging": st == "charging", "status": st}
                    except (OSError, ValueError):
                        continue
    elif sys_name == "Darwin" and shutil.which("pmset"):
        try:
            proc = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=5, shell=False)
            m = re.search(r"(\d{1,3})%", proc.stdout)
            if m:
                charging = "charging" in proc.stdout.lower() and "discharging" not in proc.stdout.lower()
                return {"battery": int(m.group(1)), "charging": charging, "status": "charging" if charging else "discharging"}
        except (OSError, subprocess.SubprocessError):
            return None
    return None


class DesktopDriver(DeviceDriver):
    """Provides safe cross-platform system telemetry, notifications, URL open, clipboard, and allowlisted app launching."""

    driver_name = "desktop"

    def __init__(self, allowlist: list[str] | None = None) -> None:
        self.allowlist = set(allowlist or [])

    def list_devices(self) -> list[DeviceInfo]:
        sys_name = platform.system()
        disk = shutil.disk_usage(Path.home())
        return [
            DeviceInfo(
                id="desktop-local",
                name=f"Local Workstation ({sys_name})",
                kind="desktop",
                driver=self.driver_name,
                online=True,
                state={
                    "system": sys_name,
                    "release": platform.release(),
                    "machine": platform.machine(),
                    "hostname": socket.gethostname(),
                    "python": platform.python_version(),
                    "cpu_count": os.cpu_count() or 1,
                    "disk_free_gb": round(disk.free / (1024**3), 1),
                    "allowlist": sorted(self.allowlist),
                },
                capabilities=[
                    DeviceCapability(name="status", description="Read OS, CPU, load, and disk telemetry.", risk_tier=RiskTier.READ_ONLY),
                    DeviceCapability(name="battery", description="Read laptop battery level if available.", risk_tier=RiskTier.READ_ONLY),
                    DeviceCapability(name="notify", description="Show a native desktop notification.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"title": "string", "message": "string"}),
                    DeviceCapability(name="open_url", description="Open a safe http(s) URL in the default browser.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"url": "string"}),
                    DeviceCapability(name="clipboard_write", description="Copy text to system clipboard.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"text": "string"}),
                    DeviceCapability(name="open_app", description="Launch an allowlisted executable.", risk_tier=RiskTier.SENSITIVE, parameters_schema={"app": "string"}),
                ],
            )
        ]

    async def execute(self, request: ActionRequest) -> ActionResult:
        action = request.action
        params = request.params

        if action == "status":
            load = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.0
            disk = shutil.disk_usage(Path.home())
            free_gb = round(disk.free / (1024**3), 1)
            total_gb = round(disk.total / (1024**3), 1)
            data = {
                "system": platform.system(),
                "release": platform.release(),
                "machine": platform.machine(),
                "cpus": os.cpu_count() or 1,
                "load1m": round(load, 2),
                "disk_free_gb": free_gb,
                "disk_total_gb": total_gb,
            }
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=action,
                ok=True,
                message=(
                    f"{data['system']} {data['release']} ({data['machine']}, "
                    f"CPUs: {data['cpus']}, load1m: {data['load1m']:.2f}, disk free: {free_gb}/{total_gb} GB)."
                ),
                data=data,
            )

        if action == "battery":
            batt = _read_local_battery()
            if batt is None:
                return ActionResult(
                    request_id=request.id,
                    device_id=request.device_id,
                    action=action,
                    ok=False,
                    message="No battery sensor detected on this workstation.",
                )
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=action,
                ok=True,
                message=f"Workstation battery is {batt['battery']}% ({batt['status']}).",
                data=batt,
            )

        if action == "open_url":
            url = str(params.get("url", "")).strip()
            if not is_safe_url(url):
                return ActionResult(
                    request_id=request.id,
                    device_id=request.device_id,
                    action=action,
                    ok=False,
                    message=f"Rejected unsafe URL '{url}'. Only http:// and https:// URLs are allowed.",
                )
            opened = webbrowser.open(url, new=2)
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=action,
                ok=bool(opened),
                message=f"Opened {url} in default browser." if opened else f"No browser available to open {url}.",
                data={"url": url},
            )

        if action == "notify":
            title = str(params.get("title", "Mia")).strip()[:100]
            message = str(params.get("message", "")).strip()[:400]
            if not message:
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message="Notification message cannot be empty.")
            sys_name = platform.system()
            if sys_name == "Linux" and shutil.which("notify-send"):
                proc = subprocess.run(["notify-send", title, message], capture_output=True, text=True, timeout=5, shell=False)
                ok = proc.returncode == 0
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=ok, message="Notification sent." if ok else proc.stderr.strip()[:160])
            if sys_name == "Darwin" and shutil.which("osascript"):
                safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
                safe_msg = message.replace("\\", "\\\\").replace('"', '\\"')
                script = f'display notification "{safe_msg}" with title "{safe_title}"'
                proc = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=5, shell=False)
                ok = proc.returncode == 0
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=ok, message="Notification sent." if ok else proc.stderr.strip()[:160])
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=action,
                ok=False,
                message=f"Desktop notifications unavailable on {sys_name} in this environment.",
            )

        if action == "clipboard_write":
            text = str(params.get("text", ""))[:8000]
            sys_name = platform.system()
            cmd: list[str] | None = None
            if sys_name == "Darwin" and shutil.which("pbcopy"):
                cmd = ["pbcopy"]
            elif sys_name == "Linux":
                if shutil.which("wl-copy"):
                    cmd = ["wl-copy"]
                elif shutil.which("xclip"):
                    cmd = ["xclip", "-selection", "clipboard"]
            elif sys_name == "Windows" and shutil.which("clip"):
                cmd = ["clip"]
            if cmd is None:
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message=f"No clipboard tool found on {sys_name}.")
            proc = subprocess.run(cmd, input=text, text=True, capture_output=True, timeout=5, shell=False)
            ok = proc.returncode == 0
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=action,
                ok=ok,
                message="Copied text to clipboard." if ok else proc.stderr.strip()[:160],
                data={"length": len(text)},
            )

        if action == "open_app":
            app = str(params.get("app", "")).strip()
            if app not in self.allowlist:
                return ActionResult(
                    request_id=request.id,
                    device_id=request.device_id,
                    action=action,
                    ok=False,
                    message=f"App '{app}' is not in MIA_DESKTOP_ALLOWLIST.",
                )
            binary = shutil.which(app)
            if not binary:
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message=f"Executable '{app}' not found.")
            subprocess.Popen([binary], shell=False)
            return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=True, message=f"Launched '{app}'.")

        return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message=f"Unsupported desktop action '{action}'.")
