from __future__ import annotations
from dataclasses import dataclass
from typing import Literal, Optional

from .tool import ToolState


@dataclass
class Approval:
    id: str
    approved: Optional[bool] = None
    reason: Optional[str] = None


def container_visible(state: ToolState, approval: Optional[Approval]) -> bool:
    if approval is None:
        return False
    return state not in ("input-streaming", "input-available")


def request_visible(state: ToolState) -> bool:
    return state == "approval-requested"


def _response_state(state: ToolState) -> bool:
    return state in ("approval-responded", "output-denied", "output-available")


def accepted_visible(state: ToolState, approval: Optional[Approval]) -> bool:
    return _response_state(state) and approval is not None and approval.approved is True


def rejected_visible(state: ToolState, approval: Optional[Approval]) -> bool:
    return _response_state(state) and approval is not None and approval.approved is False


def actions_visible(state: ToolState) -> bool:
    return state == "approval-requested"
