"""Abstract universal DeviceDriver contract (MCP-aligned)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from mia.models import ActionRequest, ActionResult, DeviceInfo


class DeviceDriver(ABC):
    """Base contract for controlling any physical or virtual device."""

    driver_name: str = "base"

    @abstractmethod
    def list_devices(self) -> list[DeviceInfo]:
        """Return currently registered devices managed by this driver."""

    @abstractmethod
    async def execute(self, request: ActionRequest) -> ActionResult:
        """Execute a validated ActionRequest against one of this driver's devices."""
