from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal, Optional

QueueTodoStatus = Literal["pending", "completed"]


@dataclass
class QueueMessagePart:
    type: str
    text: Optional[str] = None
    url: Optional[str] = None
    filename: Optional[str] = None
    media_type: Optional[str] = None


@dataclass
class QueueMessage:
    id: str
    parts: list[QueueMessagePart] = field(default_factory=list)


@dataclass
class QueueTodo:
    id: str
    title: str
    description: Optional[str] = None
    status: QueueTodoStatus = "pending"


@dataclass
class QueueState:
    messages: list[QueueMessage] = field(default_factory=list)
    todos: list[QueueTodo] = field(default_factory=list)
    section_open: bool = True
