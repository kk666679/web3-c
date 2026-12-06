from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Optional

DEVICE_ID_REGEX = re.compile(r"\(([\da-fA-F]{4}:[\da-fA-F]{4})\)$")


@dataclass
class AudioDevice:
    device_id: str
    label: str
    kind: str = "audioinput"


def parse_mic_label(label: str) -> tuple[str, Optional[str]]:
    """Split `Headset Mic (1234:ABCD)` -> (`Headset Mic `, `1234:ABCD`)."""
    m = DEVICE_ID_REGEX.search(label)
    if m is None:
        return label, None
    return DEVICE_ID_REGEX.sub("", label), m.group(1)


def format_mic_label(label: str) -> str:
    name, device_id = parse_mic_label(label)
    return name if device_id is None else f"{name} ({device_id})"


# Injected enumerator — supply a browser adapter when running under Pyodide,
# or a fake one for tests.
EnumerateDevices = Callable[[], Awaitable[list[AudioDevice]]]
RequestPermission = Callable[[], Awaitable[None]]


@dataclass
class MicSelectorState:
    devices: list[AudioDevice] = field(default_factory=list)
    loading: bool = True
    error: Optional[str] = None
    has_permission: bool = False
    value: Optional[str] = None
    open: bool = False

    def select(self, device_id: str) -> None:
        self.value = device_id
        self.open = False

    @property
    def current_device(self) -> Optional[AudioDevice]:
        if self.value is None:
            return None
        return next((d for d in self.devices if d.device_id == self.value), None)

    def display_value(self) -> str:
        dev = self.current_device
        if dev is None:
            return "Select microphone..."
        return format_mic_label(dev.label)

    async def load(self, enumerate_devices: EnumerateDevices) -> None:
        self.loading = True
        self.error = None
        try:
            all_devices = await enumerate_devices()
            self.devices = [d for d in all_devices if d.kind == "audioinput"]
        except Exception as exc:
            self.error = str(exc) or "Failed to get audio devices"
        finally:
            self.loading = False

    async def load_with_permission(
        self,
        enumerate_devices: EnumerateDevices,
        request_permission: RequestPermission,
    ) -> None:
        if self.loading:
            return
        self.loading = True
        self.error = None
        try:
            await request_permission()
            all_devices = await enumerate_devices()
            self.devices = [d for d in all_devices if d.kind == "audioinput"]
            self.has_permission = True
        except Exception as exc:
            self.error = str(exc) or "Failed to get audio devices"
        finally:
            self.loading = False
