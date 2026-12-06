import asyncio
from typing import Any
import flet as ft
from src.backend.schemas import ChatOut, ChatSummary, ModelChoice
from src.frontend.api import BackendClient
from src.frontend.components.providers_dialog import ProviderDialog
from src.frontend.theme import SIDEBAR_WIDTH
from src.frontend.widgets.bubbles import message_bubble, pending_bubbles
from src.frontend.util import snack


class ChatApp:
    def __init__(self, page: ft.Page, client: BackendClient) -> None:
        self.page = page
        self.page.title = "pybase"

        self.client = client

        self.chats: list[ChatSummary] = []
        self.model_choices: list[ModelChoice] = []
        self.current_chat: ChatOut | None = None
        self._sending = False

        self.chat_list = ft.ListView(expand=True, spacing=4)
        self.chat_title = ft.Text(self.page.title, size=18, weight=ft.FontWeight.BOLD)

        self.chat_model_picker = ft.Dropdown(
            label="Model",
            options=[],
            width=300,
            dense=True,
            on_select=self._on_chat_model_change,
        )

        self.messages_view = ft.ListView(expand=True, spacing=8, auto_scroll=True)

        self.input_field = ft.TextField(
            hint_text="Type a message…",
            multiline=True,
            min_lines=1,
            max_lines=5,
            shift_enter=True,
            expand=True,
            on_submit=self._on_submit,
        )

        self.send_button = ft.IconButton(
            icon=ft.icons.Icons.SEND, tooltip="Send", on_click=self._on_send_click
        )

        self.status_text = ft.Text("", size=12, color=ft.Colors.GREY_400)

    async def run(self) -> None:
        self.page.theme_mode = ft.ThemeMode.DARK
        self.page.padding = 0
        self.page.spacing = 0
        self.build_ui()
        await self.refresh_all()

    def build_ui(self) -> None:
        sidebar = ft.Container(
            width=SIDEBAR_WIDTH,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border(right=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
            padding=ft.Padding.all(12),
            content=ft.Column(
                spacing=10,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(self.page.title, size=20, weight=ft.FontWeight.BOLD),
                            ft.IconButton(
                                icon=ft.icons.Icons.SETTINGS_OUTLINED,
                                tooltip="Manage providers",
                                on_click=self._open_providers_dialog,
                            ),
                        ],
                    ),
                    ft.FilledButton(
                        "New chat", icon=ft.icons.Icons.ADD, on_click=self._on_new_chat
                    ),
                    ft.Divider(height=1),
                    ft.Text("Chats", size=13, color=ft.Colors.GREY_400),
                    self.chat_list,
                ],
            ),
        )

        header = ft.Container(
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
            border=ft.Border(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        tight=True,
                        spacing=2,
                        controls=[self.chat_title, self.status_text],
                    ),
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            self.chat_model_picker,
                            ft.IconButton(
                                icon=ft.icons.Icons.DELETE_OUTLINE,
                                tooltip="Delete chat",
                                on_click=self._on_delete_chat,
                            ),
                        ],
                    ),
                ],
            ),
        )

        composer = ft.Container(
            padding=ft.Padding.all(12),
            border=ft.Border(top=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
            content=ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.END,
                controls=[self.input_field, self.send_button],
            ),
        )

        main_pane = ft.Column(
            expand=True,
            spacing=0,
            controls=[header, self.messages_view, composer],
        )

        self.page.add(
            ft.Row(
                expand=True,
                spacing=0,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[sidebar, ft.VerticalDivider(width=1), main_pane],
            )
        )

    async def blocking_call(self, fn: Any, *args: Any, **kwargs: Any) -> Any:
        return await asyncio.to_thread(fn, *args, **kwargs)

    async def refresh_all(self) -> None:
        self.chats, self.model_choices = await asyncio.gather(
            self.blocking_call(self.client.list_chats),
            self.blocking_call(self.client.list_model_choices),
        )

        self._rebuild_model_options()
        self._rebuild_chat_list()
        self.page.update()

    def _rebuild_model_options(self) -> None:
        self.chat_model_picker.options = [
            ft.DropdownOption(key=c.key, text=c.label) for c in self.model_choices
        ]

        self._sync_chat_model_picker()

    def _sync_chat_model_picker(self) -> None:
        chat = self.current_chat

        if chat is None:
            self.chat_model_picker.value = None
            self.chat_model_picker.disabled = True
            return

        self.chat_model_picker.disabled = False
        key = f"{chat.provider_id}:{chat.model}"

        if key in {c.key for c in self.model_choices}:
            self.chat_model_picker.value = key
        else:
            self.chat_model_picker.options = [
                *self.chat_model_picker.options,
                ft.DropdownOption(key=key, text=f"{chat.model} (unreachable?)"),
            ]

            self.chat_model_picker.value = key

    def _rebuild_chat_list(self) -> None:
        current_id = self.current_chat.id if self.current_chat else None
        self.chat_list.controls = [
            ft.ListTile(
                dense=True,
                selected=c.id == current_id,
                title=ft.Text(c.title, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                subtitle=ft.Text(c.model, size=11, color=ft.Colors.GREY_400),
                on_click=lambda _e, chat_id=c.id: self._select_chat(chat_id),
            )
            for c in self.chats
        ]

    async def _on_new_chat(self, _e: ft.ControlEvent) -> None:
        choice = self.model_choices[0] if self.model_choices else None
        if choice is None:
            snack(self.page, "Add a provider and model first (Providers…).")
            return
        
        try:
            chat = await self.blocking_call(
                self.client.create_chat, choice.provider_id, choice.model_id
            )
        except Exception as exc:
            snack(self.page, str(exc))
            return
        
        await self.refresh_all()
        await self._select_chat(chat.id)

    async def _select_chat(self, chat_id: int) -> None:
        try:
            chat = await self.blocking_call(self.client.get_chat, chat_id)
        except Exception as exc:
            snack(self.page, str(exc))
            return
        
        self.current_chat = chat
        self.chat_title.value = chat.title
        
        provider_name = next(
            (c.provider_name for c in self.model_choices if c.provider_id == chat.provider_id),
            f"provider #{chat.provider_id}",
        )

        self.status_text.value = f"{provider_name} · {chat.model}"
        self._sync_chat_model_picker()
        self._rebuild_chat_list()
        self._render_messages(chat.messages)
        self.page.update()

    async def _on_chat_model_change(self, e: ft.ControlEvent) -> None:
        chat = self.current_chat
        if chat is None:
            return
        
        choice = next(
            (c for c in self.model_choices if c.key == e.control.value), None
        )
        
        if choice is None:
            return
        
        try:
            updated = await self.blocking_call(
                self.client.update_chat,
                chat.id,
                provider_id=choice.provider_id,
                model=choice.model_id,
            )
        except Exception as exc:
            snack(self.page, str(exc))
            self._sync_chat_model_picker()
            self.page.update()
            return
        
        self.current_chat = updated
        self.status_text.value = f"{choice.provider_name} · {choice.model_name}"
        
        self.chats = [
            ChatSummary(
                id=s.id,
                title=s.title,
                provider_id=updated.provider_id if s.id == updated.id else s.provider_id,
                model=updated.model if s.id == updated.id else s.model,
                created_at=s.created_at,
                updated_at=updated.updated_at if s.id == updated.id else s.updated_at,
                message_count=s.message_count,
            )
            for s in self.chats
        ]

        self._rebuild_chat_list()
        self.page.update()

    async def _on_delete_chat(self, _e: ft.ControlEvent) -> None:
        chat = self.current_chat
        if chat is None:
            return

        try:
            await self.blocking_call(self.client.delete_chat, chat.id)
        except Exception as exc:
            snack(self.page, str(exc))
            return

        self.current_chat = None
        self.chat_title.value = self.page.title
        self.status_text.value = ""
        self._render_messages([])

        await self.refresh_all()

    def _render_messages(self, messages: list[Any]) -> None:
        self.messages_view.controls = [message_bubble(m.role, m.content) for m in messages]

    async def _on_submit(self, _e: ft.ControlEvent) -> None:
        await self._send()

    async def _on_send_click(self, _e: ft.ControlEvent) -> None:
        await self._send()

    async def _send(self) -> None:
        if self._sending or self.current_chat is None:
            return
        
        content = (self.input_field.value or "").strip()
        if not content:
            return

        chat_id = self.current_chat.id
        self._sending = True
        self.input_field.value = ""
        self.send_button.disabled = True
        self.status_text.value = "Thinking…"

        self.messages_view.controls.extend(pending_bubbles(content))
        self.page.update()

        try:
            await self.blocking_call(self.client.send_message, chat_id, content)
            refreshed = await self.blocking_call(self.client.get_chat, chat_id)
        except Exception as exc:
            del self.messages_view.controls[-2:]
            snack(self.page, str(exc))
        else:
            if self.current_chat is not None and self.current_chat.id == chat_id:
                self.current_chat = refreshed
                self.chat_title.value = refreshed.title
                self._render_messages(refreshed.messages)

            self.chats = await self.blocking_call(self.client.list_chats)
            self._rebuild_chat_list()
        finally:
            self._sending = False
            self.send_button.disabled = False

            if self.current_chat is not None:
                provider_name = next(
                    (
                        c.provider_name
                        for c in self.model_choices
                        if c.provider_id == self.current_chat.provider_id
                    ),
                    f"provider #{self.current_chat.provider_id}",
                )

                self.status_text.value = f"{provider_name} · {self.current_chat.model}"

            self.page.update()

    async def _open_providers_dialog(self, _e: ft.ControlEvent) -> None:
        dialog = ProviderDialog(self.page, self.client, self.refresh_all)
        await dialog.open()
