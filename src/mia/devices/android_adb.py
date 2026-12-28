"""Safe Android ADB driver (phones, tablets, Android TV) using shell=False and strict validation."""

from __future__ import annotations

import re
import shutil
import subprocess

from mia.devices.base import DeviceDriver
from mia.models import ActionRequest, ActionResult, DeviceCapability, DeviceInfo, RiskTier

_PACKAGE_RE = re.compile(r"^[a-zA-Z0-9_]+(\.[a-zA-Z0-9_]+)*$")
_SERIAL_RE = re.compile(r"^[a-zA-Z0-9._:-]+$")
_ALLOWED_KEYS = {
    "HOME": "KEYCODE_HOME",
    "BACK": "KEYCODE_BACK",
    "RECENTS": "KEYCODE_APP_SWITCH",
    "VOLUME_UP": "KEYCODE_VOLUME_UP",
    "VOLUME_DOWN": "KEYCODE_VOLUME_DOWN",
    "PLAY_PAUSE": "KEYCODE_MEDIA_PLAY_PAUSE",
    "POWER": "KEYCODE_POWER",
}


class AndroidAdbDriver(DeviceDriver):
    """Controls real Android hardware over USB or Wireless ADB with strict input guards."""

    driver_name = "android_adb"

    def __init__(self, serial: str | None = None) -> None:
        if serial and not _SERIAL_RE.match(serial):
            raise ValueError(f"Invalid ADB serial: {serial!r}")
        self.serial = serial
        self.adb_bin = shutil.which("adb")

    def _run(self, *args: str) -> tuple[bool, str]:
        if not self.adb_bin:
            return False, "adb binary not found on PATH."
        cmd = [self.adb_bin]
        if self.serial:
            cmd.extend(["-s", self.serial])
        cmd.extend(args)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15, shell=False)
        out = (proc.stdout or proc.stderr).strip()
        return proc.returncode == 0, out

    def _device_id(self) -> str:
        return f"adb:{self.serial}" if self.serial else "adb:default"

    def list_devices(self) -> list[DeviceInfo]:
        if not self.adb_bin:
            return []
        ok, out = self._run("devices")
        if not ok:
            return []
        lines = [line.strip() for line in out.splitlines()[1:] if line.strip() and "\tdevice" in line]
        if not lines:
            return []
        results: list[DeviceInfo] = []
        for line in lines:
            serial = line.split("\t")[0]
            if self.serial and serial != self.serial:
                continue
            results.append(
                DeviceInfo(
                    id=f"adb:{serial}",
                    name=f"Android Device ({serial})",
                    kind="android",
                    driver=self.driver_name,
                    online=True,
                    state={"serial": serial},
                    capabilities=[
                        DeviceCapability(name="battery", description="Read battery via dumpsys.", risk_tier=RiskTier.READ_ONLY),
                        DeviceCapability(name="open_app", description="Launch Android package via monkey.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"app": "package_name"}),
                        DeviceCapability(name="keyevent", description="Send safe Android keyevent.", risk_tier=RiskTier.LOW_IMPACT, parameters_schema={"key": "HOME|BACK|RECENTS|VOLUME_UP|VOLUME_DOWN|PLAY_PAUSE"}),
                        DeviceCapability(name="tap", description="Tap validated screen coordinates.", risk_tier=RiskTier.SENSITIVE, parameters_schema={"x": "integer", "y": "integer"}),
                        DeviceCapability(name="swipe", description="Swipe validated coordinates.", risk_tier=RiskTier.SENSITIVE),
                        DeviceCapability(name="input_text", description="Type safe text into focused field.", risk_tier=RiskTier.SENSITIVE),
                    ],
                )
            )
        return results

    async def execute(self, request: ActionRequest) -> ActionResult:
        action = request.action
        params = request.params
        if action == "battery":
            ok, out = self._run("shell", "dumpsys", "battery")
            level = None
            for line in out.splitlines():
                if "level:" in line:
                    level = line.split(":", 1)[1].strip()
                    break
            return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=ok, message=f"Battery level: {level}%" if level else out[:160], data={"level": level})
        if action == "open_app":
            pkg = str(params.get("app", "")).strip()
            if not _PACKAGE_RE.match(pkg):
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message=f"Invalid Android package name: {pkg!r}")
            ok, out = self._run("shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")
            return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=ok, message=out[:200] or f"Launched {pkg}.")
        if action == "keyevent":
            key = str(params.get("key", "HOME")).upper()
            if key not in _ALLOWED_KEYS:
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message=f"Disallowed keyevent '{key}'.")
            ok, out = self._run("shell", "input", "keyevent", _ALLOWED_KEYS[key])
            return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=ok, message=f"Sent {key}." if ok else out[:160])
        if action == "tap":
            x, y = int(params.get("x", -1)), int(params.get("y", -1))
            if not (0 <= x <= 10000 and 0 <= y <= 10000):
                return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message="Coordinates out of safe bounds.")
            ok, out = self._run("shell", "input", "tap", str(x), str(y))
            return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=ok, message=f"Tapped ({x}, {y})." if ok else out[:160])
        if action == "input_text":
            raw = str(params.get("text", "")).strip()[:200]
            safe = re.sub(r"[^a-zA-Z0-9 .,_@!?-]", "", raw).replace(" ", "%s")
            ok, out = self._run("shell", "input", "text", safe)
            return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=ok, message="Typed text." if ok else out[:160])
        return ActionResult(request_id=request.id, device_id=request.device_id, action=action, ok=False, message=f"Unsupported ADB action '{action}'.")
