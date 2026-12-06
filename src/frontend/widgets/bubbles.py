import flet as ft

from src.frontend.theme import (
    ASSISTANT_BG,
    SYSTEM_BG,
    USER_BG,
    MD_STYLE,
)

BUBBLE_MAX_WIDTH = 640

_BUBBLE_NAMES = {
    "user": ("user", USER_BG, ft.MainAxisAlignment.END),
    "assistant": ("assistant", ASSISTANT_BG, ft.MainAxisAlignment.START),
}


def _bubble_container(bg: str, content: ft.Control) -> ft.Container:
    return ft.Container(
        bgcolor=bg,
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
        width=BUBBLE_MAX_WIDTH,
        margin=ft.Margin.symmetric(horizontal=16, vertical=2),
        content=content,
    )


def _labeled_bubble(name: str, body: ft.Control, bg: str) -> ft.Container:
    return _bubble_container(
        bg,
        ft.Column(
            tight=True,
            spacing=2,
            controls=[ft.Text(name, size=11, color=ft.Colors.GREY_400), body],
        ),
    )


def message_bubble(role: str, content: str) -> ft.Control:
    name, bg, align = _BUBBLE_NAMES.get(
        role, ("system", SYSTEM_BG, ft.MainAxisAlignment.CENTER)
    )

    body: ft.Control = ft.Markdown(
        content,
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_FLAVORED,
        shrink_wrap=True,
        md_style_sheet=MD_STYLE,
    )

    return ft.Row(alignment=align, controls=[_labeled_bubble(name, body, bg)])


def pending_bubbles(content: str) -> list[ft.Control]:
    user_body: ft.Control = ft.Markdown(
        content,
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_FLAVORED,
        shrink_wrap=True,
        md_style_sheet=MD_STYLE,
    )

    assistant_body = ft.Row(
        tight=True,
        spacing=8,
        controls=[
            ft.ProgressRing(width=16, height=16, stroke_width=2),
            ft.Text("…", color=ft.Colors.GREY_400),
        ],
    )

    return [
        ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[_labeled_bubble("user", user_body, USER_BG)],
        ),
        ft.Row(
            alignment=ft.MainAxisAlignment.START,
            controls=[_labeled_bubble("assistant", assistant_body, ASSISTANT_BG)],
        ),
    ]
