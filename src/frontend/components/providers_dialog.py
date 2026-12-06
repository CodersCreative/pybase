"""AlertDialog for listing, adding, editing and deleting providers."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

import flet as ft

from src.backend.models import ProviderKind
from src.backend.schemas import ProviderOut
from src.frontend.api import BackendClient
from src.frontend.util import snack

OnChanged = Callable[[], Awaitable[None]]


class ProviderDialog:
    """Modal dialog for provider CRUD."""

    def __init__(self, page: ft.Page, client: BackendClient, on_changed: OnChanged) -> None:
        self.page = page
        self.client = client
        self.on_changed = on_changed
        self.providers: list[ProviderOut] = []
        self._editing_id: int | None = None

        self.name_field = ft.TextField(label="Name", dense=True)
        
        self.kind_dropdown = ft.Dropdown(
            label="Type",
            value="ollama",
            options=[
                ft.DropdownOption(key="ollama", text="Ollama"),
                ft.DropdownOption(key="openai", text="OpenAI"),
            ],
            dense=True,
        )
        
        self.url_field = ft.TextField(
            label="Base URL", hint_text="http://localhost:11434", dense=True
        )
        
        self.key_field = ft.TextField(
            label="API key (optional)",
            password=True,
            can_reveal_password=True,
            dense=True,
        )

        self.list_view = ft.ListView(height=180, spacing=4)

        self.submit_button = ft.FilledButton("Add", icon=ft.icons.Icons.ADD, on_click=self._save)
        self.cancel_edit_button = ft.TextButton("Cancel edit", on_click=self._cancel_edit)
        self.cancel_edit_button.visible = False

        self.control = ft.AlertDialog(
            modal=True,
            title=ft.Text("Providers"),
            content=ft.Container(
                width=480,
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        self.list_view,
                        ft.Divider(height=1),
                        ft.Text("Add provider", size=13, color=ft.Colors.GREY_400),
                        self.name_field,
                        self.kind_dropdown,
                        self.url_field,
                        self.key_field,
                        ft.Row(
                            alignment=ft.MainAxisAlignment.END,
                            spacing=8,
                            controls=[
                                self.cancel_edit_button,
                                ft.TextButton("Close", on_click=self._close),
                                self.submit_button,
                            ],
                        ),
                    ],
                ),
            ),
        )

    async def open(self) -> None:
        self.page.show_dialog(self.control)
        await self._load()

    def _close(self, _e: ft.ControlEvent) -> None:
        self.page.pop_dialog()

    async def _load(self) -> None:
        try:
            self.providers = await asyncio.to_thread(self.client.list_providers)
        except Exception as exc:
            snack(self.page, str(exc))
            self.providers = []

        self._rebuild()
        self.page.update()

    def _rebuild(self) -> None:
        self.list_view.controls = [
            ft.ListTile(
                dense=True,
                title=ft.Text(p.name),
                subtitle=ft.Text(f"{p.kind} · {p.base_url}", size=11),
                trailing=ft.Row(
                    tight=True,
                    spacing=0,
                    controls=[
                        ft.IconButton(
                            icon=ft.icons.Icons.EDIT_OUTLINED,
                            tooltip="Edit",
                            on_click=lambda _e, pid=p.id: self._edit(pid),
                        ),
                        ft.IconButton(
                            icon=ft.icons.Icons.DELETE_OUTLINE,
                            tooltip="Delete",
                            on_click=lambda _e, pid=p.id: self._delete(pid),
                        ),
                    ],
                ),
            )
            for p in self.providers
        ]

    def _edit(self, provider_id: int) -> None:
        provider = next((p for p in self.providers if p.id == provider_id), None)
        if provider is None:
            return
        
        self._editing_id = provider.id
        self.name_field.value = provider.name
        self.kind_dropdown.value = provider.kind
        self.url_field.value = provider.base_url
        self.key_field.value = provider.api_key
        self.submit_button.text = "Save changes"
        self.submit_button.icon = ft.icons.Icons.CHECK
        self.cancel_edit_button.visible = True
        self.page.update()

    def _cancel_edit(self, _e: ft.ControlEvent) -> None:
        self._editing_id = None
        self.name_field.value = ""
        self.kind_dropdown.value = "ollama"
        self.url_field.value = ""
        self.key_field.value = ""
        self.submit_button.text = "Add"
        self.submit_button.icon = ft.icons.Icons.ADD
        self.cancel_edit_button.visible = False
        self.page.update()

    async def _save(self, _e: ft.ControlEvent) -> None:
        name = (self.name_field.value or "").strip()
        base_url = (self.url_field.value or "").strip()
        
        if not name or not base_url:
            snack(self.page, "Name and base URL are required.")
            return
        
        kind = ProviderKind(self.kind_dropdown.value or "ollama")
        api_key = (self.key_field.value or "").strip() or None
        
        try:
            if self._editing_id is None:
                await asyncio.to_thread(
                    self.client.create_provider, name, kind, base_url, api_key
                )
            else:
                await asyncio.to_thread(
                    self.client.update_provider,
                    self._editing_id,
                    name=name,
                    kind=kind,
                    base_url=base_url,
                    api_key=api_key,
                )
        except Exception as exc:
            snack(self.page, str(exc))
            return
        
        self._cancel_edit(_e)
        await self._load()
        await self.on_changed()

    async def _delete(self, provider_id: int) -> None:
        try:
            await asyncio.to_thread(self.client.delete_provider, provider_id)
        except Exception as exc:
            snack(self.page, str(exc))
            return
        
        await self._load()
        await self.on_changed()
