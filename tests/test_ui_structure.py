from __future__ import annotations

from pathlib import Path


def test_index_has_required_panels_and_controls():
    html = Path("index.html").read_text(encoding="utf-8")
    required_ids = [
        "explorerPanel", "explorerToggle", "editorPane", "editorToggle",
        "previewPane", "previewToggle", "composer", "assistantToggle",
        "reasoningToggle", "chainToggle", "planToggle", "confirmationToggle",
        "topSearchBtn", "repoBtn", "settingsBtn", "newFileBtn", "refreshTreeBtn",
        "refreshPreview", "openPreview", "topPreviewBtn", "deployBtn",
        "toggleEditBtn", "copyCodeBtn", "formatBtn", "sendBtn", "clearChat",
        "collapseChat", "aeModelPill", "aeMicPill", "aeAttachPill", "aeOpenChatBtn",
        "aePersonaChip", "aeContextPill", "aeRefreshBtn", "collapseCardsBtn",
        "settingsModal", "settingsClose", "settingsDone", "settingsReset",
    ]
    missing = [i for i in required_ids if f'id="{i}"' not in html]
    assert not missing, f"missing ids: {missing}"


def test_index_has_interactive_handlers():
    html = Path("index.html").read_text(encoding="utf-8")
    required_snippets = [
        "window.aeAction = aeAction",
        "function togglePanel(name)",
        "function setAllAeCards(collapsed)",
        "data-ae-action=\"sandbox.run\"",
        "/api/actions/deploy",
        "initAeCardToggles()",
    ]
    for s in required_snippets:
        assert s in html, s
