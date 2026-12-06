import flet as ft
from src.frontend.api import BackendClient
from src.frontend.pages.chat import ChatApp


def main(page: ft.Page):
    app = ChatApp(page, BackendClient())
    page.run_task(app.run)


def run() -> None:
    ft.run(main)


if __name__ == "__main__":
    run()
