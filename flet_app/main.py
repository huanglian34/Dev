import flet as ft
import sys
import os
import argparse
import threading
import time
import webbrowser
import logging
import subprocess
import platform

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variable to track if web server is running
web_server_running = False
web_server_process = None

# Add the utils directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))

from ui.main_window import SCADAMainWindow

def main(page: ft.Page):
    # Set window properties first
    page.title = "津工电子上位机监控系统"
    page.window_width = 1200
    page.window_height = 800
    page.window_min_width = 800
    page.window_min_height = 600
    # 移除页面级别的滚动设置，避免与控件级别的滚动设置冲突
    
    # Create the SCADA main window
    scada_app = SCADAMainWindow(page)
    
    # Build the UI and add it to the page
    ui = scada_app.build()
    page.add(ui)
    
    # 页面加载完成后初始化选中第一个导航项
    def on_page_load(e):
        scada_app._on_nav_item_clicked(0)
    
    page.on_load = on_page_load
    
    # 确保时钟任务启动
    if hasattr(scada_app, 'clock_task'):
        # 如果时钟任务还没有启动，则启动它
        try:
            if scada_app.clock_task is None or scada_app.clock_task.done():
                scada_app.clock_task = page.run_task(scada_app.update_clock)
        except:
            # 如果出现任何问题，重新启动任务
            scada_app.clock_task = page.run_task(scada_app.update_clock)

def is_port_in_use(port):
    """Check if a port is already in use"""
    import socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('localhost', port))
        sock.close()
        return result == 0
    except Exception:
        return False

def start_web_server(port=8000):
    """Start the Flet web server in a separate process"""
    global web_server_running, web_server_process
    if web_server_running:
        logger.info("Web server is already running")
        return None
    
    # 检查端口是否已被占用
    if is_port_in_use(port):
        logger.warning(f"Port {port} is already in use")
        return None
    
    try:
        # Get the current Python executable
        python_executable = sys.executable
        
        # Get the current script path
        script_path = os.path.abspath(__file__)
        
        # Start web server in a separate process
        web_server_process = subprocess.Popen([
            python_executable, 
            script_path, 
            "--web", 
            f"--port={port}"
        ])
        
        web_server_running = True
        logger.info(f"Web server process started with PID {web_server_process.pid}")
        return web_server_process
    except Exception as e:
        logger.error(f"Failed to start web server: {e}")
        return None

def stop_web_server():
    """Stop the Flet web server"""
    global web_server_running, web_server_process
    if not web_server_running:
        logger.info("Web server is not running")
        return False
    
    try:
        if web_server_process:
            web_server_process.terminate()
            web_server_process.wait(timeout=5)  # Wait up to 5 seconds for graceful shutdown
            logger.info("Web server process stopped")
        
        web_server_running = False
        web_server_process = None
        return True
    except subprocess.TimeoutExpired:
        # Force kill if graceful shutdown fails
        if web_server_process:
            web_server_process.kill()
            web_server_process.wait()
            logger.warning("Web server process force killed")
        
        web_server_running = False
        web_server_process = None
        return True
    except Exception as e:
        logger.error(f"Failed to stop web server: {e}")
        return False
if __name__ == "__main__":
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="SCADA监控系统")
    parser.add_argument("--web", action="store_true", help="以Web服务器模式运行")
    parser.add_argument("--port", type=int, default=8000, help="Web服务器端口 (默认: 8000)")
    
    args = parser.parse_args()
    
    if args.web:
        # Run in web server mode
        # 使用host="localhost"确保只绑定到本地接口
        ft.app(target=main, port=args.port, view=ft.AppView.WEB_BROWSER, host="localhost")
    else:
        # Run in desktop mode
        # 在Windows上避免asyncio资源清理警告
        import asyncio
        import sys
        
        if sys.platform == "win32":
            # Windows上的特殊处理
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
        ft.app(target=main)