import flet as ft
import sys
import os
import argparse

# Add the utils directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))

from ui.main_window import SCADAMainWindow

def main(page: ft.Page):
    # Create the SCADA main window
    scada_app = SCADAMainWindow(page)
    
    # Build the UI and add it to the page
    ui = scada_app.build()
    page.add(ui)
    
    # Set window properties
    page.title = "津工电子上位机监控系统 - Web版"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = ft.ScrollMode.AUTO
    
    # Apply custom theme
    page.theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=ft.Colors.BLUE,
            secondary=ft.Colors.GREEN,
            surface=ft.Colors.WHITE,
            background=ft.Colors.GREY_100,
        ),
        font_family="Microsoft YaHei",
    )
    
    # 启动时钟更新任务
    if hasattr(scada_app, 'clock_task'):
        # 如果时钟任务还没有启动，则启动它
        try:
            if scada_app.clock_task is None or scada_app.clock_task.done():
                scada_app.clock_task = page.run_task(scada_app.update_clock)
        except:
            # 如果出现任何问题，重新启动任务
            scada_app.clock_task = page.run_task(scada_app.update_clock)

if __name__ == "__main__":
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="SCADA监控系统 - Web版")
    parser.add_argument("--port", type=int, default=8000, help="Web服务器端口 (默认: 8000)")
    
    args = parser.parse_args()
    
    # 在Windows上避免asyncio资源清理警告
    import asyncio
    import sys
    
    if sys.platform == "win32":
        # Windows上的特殊处理
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    # Run the Flet app in web server mode
    ft.app(target=main, port=args.port, view=ft.AppView.WEB_BROWSER, host="localhost")