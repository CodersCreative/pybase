from typing import Any
import flet as ft

SIDEBAR_WIDTH = 300

USER_BG = "#1f3a5f"
ASSISTANT_BG = "#26272b"
SYSTEM_BG = "#2d2b1f"


def _md_text(size: float, **kwargs: Any) -> ft.TextStyle:
    kwargs.setdefault("color", ft.Colors.WHITE)
    return ft.TextStyle(size=size, **kwargs)


MD_STYLE = ft.MarkdownStyleSheet(
    p_text_style=_md_text(14),
    h1_text_style=_md_text(22, weight=ft.FontWeight.BOLD),
    h2_text_style=_md_text(19, weight=ft.FontWeight.BOLD),
    h3_text_style=_md_text(16, weight=ft.FontWeight.BOLD),
    h4_text_style=_md_text(14, weight=ft.FontWeight.BOLD),
    h5_text_style=_md_text(13, weight=ft.FontWeight.BOLD),
    h6_text_style=_md_text(12, weight=ft.FontWeight.BOLD),
    code_text_style=_md_text(13, font_family="monospace", color=ft.Colors.AMBER_200),
    codeblock_decoration=ft.BoxDecoration(bgcolor="#1e1e1e", border_radius=8),
    blockquote_decoration=ft.BoxDecoration(
        border=ft.Border(left=ft.BorderSide(3, ft.Colors.GREY_500))
    ),
    blockquote_text_style=_md_text(14, italic=True, color=ft.Colors.GREY_300),
    a_text_style=_md_text(14, color=ft.Colors.LIGHT_BLUE_300),
    list_bullet_text_style=_md_text(14),
    table_head_text_style=_md_text(13, weight=ft.FontWeight.BOLD),
    table_body_text_style=_md_text(13),
)
