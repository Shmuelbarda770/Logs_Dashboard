import flet as ft
import subprocess
import threading
from collections import deque
from datetime import datetime

class LogsDashboard:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Logs Dashboard"
        self.page.horizontal_alignment = ft.CrossAxisAlignment.START
        self.window_is_open = False

        self.active_log_views = deque()
        self.old_active_log_views = deque()
        self.opened_container_names = set()

        

        self.action_buttons = ft.Column(
            controls=[
                ft.Text("Containers", weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_100),
                ft.Divider(),
            ],
            spacing=10
        )
        self.create_row_and_column()
        self.load_menu()
        self.page.add(self.show_main_row())


    def create_row_and_column(self):
        self.menu_column_containers_name = ft.Column(expand=True, scroll=ft.ScrollMode.ALWAYS)

        self.menu_column = ft.Column(
            controls=[
                self.action_buttons,
                ft.Container(
                    content=self.menu_column_containers_name,
                    expand=True
                )
            ],
            width=300,
            spacing=10,
            expand=False
        )

        self.content_column_logs_data = ft.Row(wrap=True, expand=True)


    def show_main_row(self):
        return ft.Row(
        controls=[
            self.menu_column, 
            self.content_column_logs_data
        ],
        expand=True
    )

    def load_menu(self, containers=None):
        self.menu_column_containers_name.controls.clear()
        if containers is None:
            containers = self.get_all_containers()

        if not containers:
            self.menu_column_containers_name.controls.append(
                ft.Text("No containers found", color=ft.Colors.RED)
            )
        else:
            for container in containers:
                name = container["name"]
                status = container["status"]

                if "Up" in status:
                    circle_color = ft.Colors.GREEN_400
                else:
                    circle_color = ft.Colors.RED_400

                btn_row = ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Container(
                                        content=ft.Icon(
                                            name=ft.Icons.CIRCLE,
                                            color=circle_color,
                                            size=12
                                        ),
                                        margin=ft.margin.only(left=5)
                                    ),
                                    ft.Container(
                                        content=ft.TextButton(
                                            text=name,
                                            style=ft.ButtonStyle(
                                                padding=0,
                                                color=ft.Colors.BLUE_GREY_100,
                                                overlay_color=ft.Colors.with_opacity(0.1, ft.Colors.INDIGO_100)
                                            ),
                                            on_click=lambda e, container_name=name: self.show_logs(container_name)
                                        ),
                                        expand=True
                                    )
                                ],
                                alignment=ft.MainAxisAlignment.START,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER
                            ),
                            ft.Container(
                                content=ft.Row(
                                    controls=[
                                        ft.IconButton(
                                            icon=ft.Icons.PLAY_ARROW,
                                            icon_color=ft.Colors.GREEN_ACCENT_700,
                                            icon_size=18,
                                            tooltip="Start",
                                            on_click=lambda e, cn=name: self.control_container(cn, "start"),
                                            style=ft.ButtonStyle(
                                                bgcolor=ft.Colors.GREEN_200,
                                                shape=ft.CircleBorder(),
                                                padding=8
                                            )
                                        ),
                                        ft.IconButton(
                                            icon=ft.Icons.STOP,
                                            icon_color=ft.Colors.RED_ACCENT_700,
                                            icon_size=18,
                                            tooltip="Stop",
                                            on_click=lambda e, cn=name: self.control_container(cn, "stop"),
                                            style=ft.ButtonStyle(
                                                bgcolor=ft.Colors.RED_200,
                                                shape=ft.CircleBorder(),
                                                padding=8
                                            )
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_EVENLY
                                ),
                                margin=ft.margin.only(top=5)
                            )
                        ],
                        spacing=5,
                        tight=True
                    ),
                    bgcolor=ft.Colors.GREY_900,
                    padding=15,
                    margin=ft.margin.only(bottom=10),
                    border_radius=12,
                    border=ft.border.all(1, ft.Colors.BLUE_GREY_700),
                    shadow=ft.BoxShadow(
                        spread_radius=0,
                        blur_radius=6,
                        color=ft.Colors.BLUE_GREY_800,
                        offset=ft.Offset(1, 1),
                    ),
                    animate=ft.Animation(300, ft.AnimationCurve.EASE_IN_OUT)
                )
                self.menu_column_containers_name.controls.append(btn_row)

        self.page.update
    def control_container(self, container_name, action, image=None):
        container_row = None
        for control in self.menu_column_containers_name.controls:
            if isinstance(control, ft.Container):
                col = control.content
                if col and col.controls and isinstance(col.controls[0], ft.Row):
                    text_btn = col.controls[0].controls[1].content
                    if text_btn.text == container_name:
                        container_row = control
                        break

        if not container_row:
            print(f"Container {container_name} not found in UI")
            return

        loading_ring = ft.ProgressRing(width=20, height=20)
        container_row.content.controls.insert(0, loading_ring)

        buttons_row = container_row.content.controls[1]
        for btn in buttons_row.controls:
            btn.disabled = True

        self.page.update()

        def worker():
            try:
                if action == "start":
                    result = subprocess.run(
                        ["docker", "ps", "-a", "--format", "{{.Names}}"],
                        stdout=subprocess.PIPE,
                        text=True
                    )
                    containers = result.stdout.strip().splitlines()
                    if container_name in containers:
                        subprocess.run(["docker", "start", container_name])
                    elif image:
                        subprocess.run(["docker", "run", "-d", "--name", container_name, image])

                elif action == "stop":
                    subprocess.run(["docker", "stop", container_name])


            except Exception as e:
                print(f"Error {action} {container_name}: {e}")

            finally:
                container_row.content.controls.remove(loading_ring)
                for btn in buttons_row.controls:
                    btn.disabled = False
                self.load_menu()
                self.page.update()

                

        threading.Thread(target=worker, daemon=True).start()

        

    def get_all_containers(self):
        result = subprocess.run(
            ["docker", "ps", "-a", "--format", "{{.Names}}::{{.Status}}"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        containers = []
        for line in result.stdout.strip().splitlines():
            if "::" in line:
                name, status = line.split("::", 1)
                containers.append({"name": name, "status": status})
        return containers


    def return_size_windows_to_short(self, opened_container_names):
        for container_name in opened_container_names:
            for name, control in self.active_log_views:
                if name == container_name:
                    control.width = 500
                    control.height = 280
                    break
        self.page.update()
    def show_logs(self, container_name):
        self.content_column_logs_data.controls.clear()
        self.active_log_views.clear()
        self.opened_container_names.clear()

        logs_text = ft.Text(
    value=f"Loading logs for: {container_name}\n",
    selectable=True,
    color=ft.Colors.BLUE_GREY_100,
    size=16,
    font_family="Consolas"
)

        logs_column = ft.Column(controls=[logs_text], scroll=ft.ScrollMode.AUTO, expand=True)

        logs_container = ft.Container(
            content=logs_column,
            bgcolor=ft.Colors.GREY_900,
            padding=10,
            border_radius=10,
            height=600,
            width=1000,
            border=ft.border.all(1, ft.Colors.BLUE_GREY_700),
        )

        self.active_log_views.append((container_name, logs_container))
        self.opened_container_names.add(container_name)
        self.content_column_logs_data.controls.append(logs_container)
        self.page.update()

        threading.Thread(
            target=self.stream_logs_to,
            args=(container_name, logs_text),
            daemon=True
        ).start()



    def handler_window_log(self, e):
        if not self.window_is_open:
            self.window_is_open = True
            self.grow_window_log(e)
        else:
            self.window_is_open = False
            self.content_column_logs_data.controls.clear()
            for name, control in self.old_active_log_views:
                control.width = 500
                control.height = 280
                self.content_column_logs_data.controls.append(control)
            self.active_log_views = deque(self.old_active_log_views)
            self.opened_container_names = {name for name, _ in self.old_active_log_views}
            self.page.update()

    def grow_window_log(self, e):
        clicked_container = e.control

        clicked_name = None
        for name, container in self.active_log_views:
            if container == clicked_container:
                clicked_name = name
                break

        if clicked_name is None:
            return

        self.old_active_log_views = self.active_log_views.copy()

        self.content_column_logs_data.controls = [
            container for name, container in self.active_log_views if name == clicked_name
        ]
        self.active_log_views = deque([(clicked_name, clicked_container)])
        self.opened_container_names = {clicked_name}

        clicked_container.width = 1000
        clicked_container.height = 600
        self.page.update()

    def stream_logs_to(self, container_name, logs_text_control, stats_text_control=None, update_stats_callback=None):
        try:
            proc = subprocess.Popen(
                ["docker", "logs", "-f", container_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )
            
            for line in proc.stdout:
                line = line.strip()
                timestamp = datetime.now().strftime("  %Y-%m-%d %H:%M:%S ") + " ➔ " + line + "\n"
                logs_text_control.value += timestamp


                self.page.update()
        except Exception as e:
            logs_text_control.value += f"\n[ERROR] {e}"
            self.page.update()

def main(page: ft.Page):
    dashboard = LogsDashboard(page)

ft.app(target=main)