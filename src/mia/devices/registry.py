"""Universal DeviceRegistry routing actions across Android, Desktop, IoT, and Simulated devices."""

from __future__ import annotations

from mia.config import MiaSettings
from mia.devices.android_adb import AndroidAdbDriver
from mia.devices.base import DeviceDriver
from mia.devices.desktop import DesktopDriver
from mia.devices.iot_homeassistant import HomeAssistantDriver
from mia.devices.simulator import SimulatorDriver
from mia.models import ActionRequest, ActionResult, DeviceInfo, RiskTier


class DeviceRegistry:
    """Manages active DeviceDrivers and resolves device IDs + risk tiers."""

    def __init__(self) -> None:
        self._drivers: list[DeviceDriver] = []

    def register(self, driver: DeviceDriver) -> None:
        self._drivers.append(driver)

    def list_devices(self) -> list[DeviceInfo]:
        devices: list[DeviceInfo] = []
        for drv in self._drivers:
            devices.extend(drv.list_devices())
        return devices

    def find_device(self, device_id: str) -> tuple[DeviceDriver, DeviceInfo] | None:
        for drv in self._drivers:
            for dev in drv.list_devices():
                if dev.id == device_id:
                    return drv, dev
        return None

    def infer_risk_tier(self, request: ActionRequest) -> RiskTier:
        """Promote risk tier to match declared capability metadata (never downgrade)."""
        found = self.find_device(request.device_id)
        if not found:
            return request.risk_tier
        _, info = found
        order = [RiskTier.READ_ONLY, RiskTier.LOW_IMPACT, RiskTier.SENSITIVE, RiskTier.CRITICAL]
        best = request.risk_tier
        for cap in info.capabilities:
            if cap.name == request.action:
                if order.index(cap.risk_tier) > order.index(best):
                    best = cap.risk_tier
                break
        return best

    def preferred_device(self, kind: str, fallback_id: str, required_action: str | None = None) -> str:
        """Prefer an online real device of the given kind over simulator fallback."""
        devices = self.list_devices()
        for dev in devices:
            if not dev.online or dev.driver == "simulator":
                continue
            if dev.kind != kind:
                continue
            if required_action and not any(c.name == required_action for c in dev.capabilities):
                continue
            return dev.id
        return fallback_id

    async def execute(self, request: ActionRequest) -> ActionResult:
        found = self.find_device(request.device_id)
        if found is None:
            return ActionResult(
                request_id=request.id,
                device_id=request.device_id,
                action=request.action,
                ok=False,
                message=f"No connected device found with id '{request.device_id}'.",
            )
        drv, _ = found
        return await drv.execute(request)

    @classmethod
    def from_settings(cls, settings: MiaSettings) -> DeviceRegistry:
        registry = cls()
        if settings.enable_simulator:
            registry.register(SimulatorDriver())
        if settings.enable_adb:
            registry.register(AndroidAdbDriver(serial=settings.adb_serial))
        if settings.enable_desktop:
            registry.register(DesktopDriver(allowlist=settings.desktop_allowlist))
        if settings.home_assistant_url and settings.home_assistant_token:
            registry.register(HomeAssistantDriver(settings.home_assistant_url, settings.home_assistant_token))
        return registry
