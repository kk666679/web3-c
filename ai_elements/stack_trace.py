from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Optional

STACK_FRAME_WITH_PARENS = re.compile(r"^at\s+(.+?)\s+\((.+):(\d+):(\d+)\)$")
STACK_FRAME_WITHOUT_FN = re.compile(r"^at\s+(.+):(\d+):(\d+)$")
ERROR_TYPE_RE          = re.compile(r"^(\w+Error|Error):\s*(.*)$")
AT_PREFIX              = re.compile(r"^at\s+")


@dataclass
class StackFrame:
    raw: str
    function_name: Optional[str]
    file_path: Optional[str]
    line_number: Optional[int]
    column_number: Optional[int]
    is_internal: bool


@dataclass
class ParsedStackTrace:
    error_type: Optional[str]
    error_message: str
    frames: list[StackFrame]
    raw: str


def _is_internal(p: str) -> bool:
    return "node_modules" in p or p.startswith("node:") or "internal/" in p


def parse_stack_frame(line: str) -> StackFrame:
    trimmed = line.strip()

    m = STACK_FRAME_WITH_PARENS.match(trimmed)
    if m:
        fn, fp, ln, cn = m.groups()
        return StackFrame(
            raw=trimmed, function_name=fn, file_path=fp,
            line_number=int(ln) if ln else None,
            column_number=int(cn) if cn else None,
            is_internal=_is_internal(fp),
        )

    m = STACK_FRAME_WITHOUT_FN.match(trimmed)
    if m:
        fp, ln, cn = m.groups()
        return StackFrame(
            raw=trimmed, function_name=None, file_path=fp,
            line_number=int(ln) if ln else None,
            column_number=int(cn) if cn else None,
            is_internal=_is_internal(fp),
        )

    return StackFrame(
        raw=trimmed, function_name=None, file_path=None,
        line_number=None, column_number=None,
        is_internal="node_modules" in trimmed or "node:" in trimmed,
   )


def parse_stack_trace(trace: str) -> ParsedStackTrace:
    lines = [l for l in trace.split("\n") if l.strip()]
    if not lines:
        return ParsedStackTrace(None, trace, [], trace)

    first = lines[0].strip()
    error_type: Optional[str] = None
    error_message = first
    m = ERROR_TYPE_RE.match(first)
    if m:
        error_type, error_message = m.group(1), (m.group(2) or "")

    frames = [
        parse_stack_frame(l) for l in lines[1:]
        if l.strip().startswith("at ")
    ]
    return ParsedStackTrace(error_type, error_message, frames, trace)


def visible_frames(trace: ParsedStackTrace, show_internal: bool = True) -> list[StackFrame]:
    return trace.frames if show_internal else [f for f in trace.frames if not f.is_internal]


def format_frame(frame: StackFrame) -> str:
    if frame.file_path:
        s = f"at {frame.function_name + ' ' if frame.function_name else ''}({frame.file_path}"
        if frame.line_number is not None:
            s += f":{frame.line_number}"
            if frame.column_number is not None:
                s += f":{frame.column_number}"
        return s + ")"
    return frame.raw
