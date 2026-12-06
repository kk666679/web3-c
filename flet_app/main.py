from __future__ import annotations
import flet as ft

from ai_elements.file_tree import FileTreeState
from ai_elements.reasoning import ReasoningState
from ai_elements.stack_trace import parse_stack_trace, format_frame
from ai_elements.terminal import TerminalState

from flet_app.file_tree import FileTree, FileTreeFolder, FileTreeFile
from flet_app.reasoning import Reasoning
from flet_app.tool import Tool


def main(page: ft.Page):
    page.title = "AI Elements — Python"
    page.padding = 20

    # ---- File tree -----------------------------------------------------
    tree_state = FileTreeState(
        default_expanded={"src", "src/components"},
        on_select=lambda p: page.update(),
    )

    file_tree = FileTree(
        tree_state,
        children=[
            FileTreeFolder("src", "src", tree_state, children=[
                FileTreeFolder("src/components", "components", tree_state, children=[
                    FileTreeFile("src/components/button.tsx", "button.tsx", tree_state),
                    FileTreeFile("src/components/card.tsx",   "card.tsx",   tree_state),
                ]),
                FileTreeFile("src/app.tsx", "app.tsx", tree_state),
            ]),
            FileTreeFile("package.json", "package.json", tree_state),
        ],
        expand=True,
    )

    # ---- Reasoning -----------------------------------------------------
    reasoning_state = ReasoningState(is_streaming=True, default_open=True)
    reasoning = Reasoning(
        reasoning_state,
        content="I should first inspect the package.json to understand dependencies.",
    )

    # ---- Tool ----------------------------------------------------------
    tool = Tool(
        type="tool-search",
        state="output-available",
        input_data={"q": "react hooks"},
        output={"results": ["useState", "useEffect"]},
    )

    # ---- Stack trace ---------------------------------------------------
    trace = parse_stack_trace(
        "TypeError: Cannot read properties of undefined (reading 'foo')\n"
        "    at renderButton (src/button.tsx:12:5)\n"
        "    at Array.map (<anonymous>)\n"
        "    at renderApp (src/app.tsx:8:3)\n"
        "    at node:internal/main/run_main_module:23:47"
    )
    trace_lines = [
        ft.Text(
            f"{trace.error_type}: {trace.error_message}",
            weight=ft.FontWeight.BOLD, color=ft.Colors.ERROR, size=12,
        ),
        *[ft.Text(format_frame(f), size=11, font_family="monospace") for f in trace.frames],
    ]

    # ---- Terminal ------------------------------------------------------
    term_state = TerminalState()
    term_output = ft.Text(value="", selectable=True, font_family="monospace", size=12)
    term_state.on_change = lambda: (setattr(term_output, "value", term_state.output), page.update())
    term_state.append("$ npm test\n")
    term_state.append("running 42 tests...\n")
    term_state.append("ok\n")

    def stop_streaming(_):
        reasoning_state.update_streaming(False)
        reasoning.set_streaming(False)

    page.add(
        ft.Text("AI Elements (Python/Flet)", size=24, weight=ft.FontWeight.BOLD),
        ft.Row(
            spacing=24,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Column([
                    ft.Text("FileTree", weight=ft.FontWeight.BOLD),
                    ft.Container(file_tree)
                ]),
                ft.Column(
                    spacing=12,
                    expand=True,
                    controls=[
                        ft.Text("Reasoning", weight=ft.FontWeight.BOLD),
                        reasoning,
                        ft.ElevatedButton("Stop stream", on_click=stop_streaming),
                        ft.Text("Tool", weight=ft.FontWeight.BOLD),
                        tool,
                        ft.Text("StackTrace", weight=ft.FontWeight.BOLD),
                        ft.Container(
                            ft.Column(trace_lines, spacing=2),
                            padding=12, border_radius=8,
                            bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
                        ),
                        ft.Text("Terminal", weight=ft.FontWeight.BOLD),
                        ft.Container(
                            ft.Column([term_output]),
                            padding=12, border_radius=8, bgcolor=ft.Colors.BLACK87,
                        ),
                    ],
                ),
            ],
        ),
    )


if __name__ == "__main__":
    ft.app(target=main)
