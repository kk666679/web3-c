from __future__ import annotations

import importlib
from pathlib import Path

import pytest


def test_flet_renderer_modules_import_when_flet_available():
    pytest.importorskip("flet")
    modules = [
        "flet_app.agent",
        "flet_app.attachments",
        "flet_app.audio_player",
        "flet_app.base",
        "flet_app.chain_of_thought",
        "flet_app.code_block",
        "flet_app.commit",
        "flet_app.confirmation",
        "flet_app.context",
        "flet_app.environment_variables",
        "flet_app.file_tree",
        "flet_app.image",
        "flet_app.inline_citation",
        "flet_app.jsx_preview",
        "flet_app.message",
        "flet_app.mic_selector",
        "flet_app.model_selector",
        "flet_app.open_in_chat",
        "flet_app.package_info",
        "flet_app.persona",
        "flet_app.plan",
        "flet_app.queue",
        "flet_app.reasoning",
        "flet_app.schema_display",
        "flet_app.shimmer",
        "flet_app.snippet",
        "flet_app.stack_trace",
        "flet_app.terminal",
        "flet_app.tool",
        "flet_app.web_preview",
    ]
    for mod in modules:
        importlib.import_module(mod)


def test_flet_package_import_is_lazy_without_renderers():
    # Package __init__ should not require importing renderer submodules.
    init = Path("flet_app/__init__.py").read_text(encoding="utf-8")
    assert "from .file_tree" not in init
    assert "__all__" in init
