"""Safe local Workstation / Desktop driver with strict app allowlist."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess

from mia.devices.base import DeviceDriver
from mia.models import ActionRequest, ActionResult, DeviceCapability, DeviceInfo, RiskTier


class DesktopDriver(DeviceDriver):
    """Provides safe system telemetry and allowlisted application launching."""

    driver_name = "desktop"

    def __init__(self, allowlist: list[str] | None = None) -> None:
        self.allowlist = set(allowlist or [])

    def list_devices(self) -> list[DeviceInfo]:
        return [
            DeviceInfo(
                id="desktop-local",
                name=f"Local Workstation ({platform.system()})",
                kind="desktop",
                driver=self.driver_name,
                online=True,
                state={
                    "system": platform.system(),
                    "release": platform.release(),
                    "machine": platform.machine(),
                    "cpu_count": os.cpu_count() or 1,
                    "allowlist": sorted(self.allowlist),
                },
                capabilities=[
                    DeviceCapability(name="status", description="Read OS & CPU count.", risk_tier=RiskTier.READ_ONLY),
                    DeviceCapability(name="open_app", description="Launch an allowlisted executable.", risk_tier=RiskTier.SENSITIVE, parameters_schema={"app": "string"}),
                ],
            )
        ]

    async def execute(self, request: ActionRequest) -> ActionResult:
        if request.action == "status":
            load = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.0
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=request.action,
                ok=True,
                message=f"{platform.system()} {platform.release()} (CPUs: {os.cpu_count()}, load1m: {load:.2f}).",
                data={"system": platform.system(), "cpus": os.cpu_count(), "load1m": round(load, 2)},
            )
        if request.action == "open_app":
            app = str(request.params.get("app", "")).strip()
            if app not in self.allowlist:
                return ActionResult(
                    request_id=request.id,
                    device_id=request.device_id,
                    action=request.action,
                    ok=False,
                    message=f"App '{app}' is not in MIA_DESKTOP_ALLOWLIST.",
                )
            binary = shutil.which(app)
            if not binary:
                return ActionResult(request_id=request.id, device_id=request.device_id, action=request.action, ok=False, message=f"Executable '{app}' not found.")
            subprocess.Popen([binary], shell=False)
            return ActionResult(request_id=request.id, device_id=request.device_id, action=request.action, ok=True, message=f"Launched '{app}'.")
        return ActionResult(request_id=request.id, device_id=request.device_id, action=request.action, ok=False, message=f"Unsupported desktop action '{request.action}'.")
