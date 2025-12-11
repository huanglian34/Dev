import flet as ft
import sys
import os
import asyncio
import time
from datetime import datetime
import threading
import subprocess
import socket
import logging

# Initialize logger
logger = logging.getLogger(__name__)
# Add the utils directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))

# Initialize variables for optional imports
ModbusClient = None
DatabaseManager = None
DeviceScanner = None
ScannerThread = None

# We'll import the modules in the __init__ method to avoid circular imports

class SCADAMainWindow:
    def __init__(self, page: ft.Page):
        """Initialize the main window"""
        self.page = page
        self.page.title = "SCADA桌面监控系统"
        self.page.window_width = 1200
        self.page.window_height = 800
        
        # 设置主题
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.theme = ft.Theme(
            color_scheme=ft.ColorScheme(
                primary=ft.Colors.BLUE,
                secondary=ft.Colors.GREEN,
                surface=ft.Colors.WHITE,
                background=ft.Colors.GREY_100,
            ),
            font_family="Microsoft YaHei",
        )
        
        # 注册页面关闭事件处理器
        self.page.window_destroy = self.on_window_close
        
        # 初始化Modbus客户端和数据库管理器
        # Import modules here to avoid circular imports
        global ModbusClient, DatabaseManager, DeviceScanner, ScannerThread
        try:
            from utils.modbus_client import ModbusClient
            from utils.database import DatabaseManager
            from utils.scanner import DeviceScanner, ScannerThread
        except ImportError as e:
            logger.error(f"导入模块失败: {e}")
            
        self.modbus_client = ModbusClient() if ModbusClient else None
        self.db_manager = DatabaseManager() if DatabaseManager else None
        
        # 初始化设备扫描器
        self.scanner = DeviceScanner() if DeviceScanner else None
        if self.scanner:
            self.scanner.add_callback('device_found', self.on_device_found)
            self.scanner.add_callback('scan_finished', self.on_scan_finished)
            self.scanner.add_callback('log_message', self.log_message)
        
        # 扫描相关变量
        self.scanner_thread = None
        self.found_devices_set = set()
        
        # 连接状态变量
        self.is_connected = False
        self.is_recording = False
        self.recording_id = None
        
        # 自动刷新变量
        self.is_auto_refreshing = False
        self.auto_refresh_task = None
        
        # 图表数据存储
        self.chart_data = {
            'timestamps': [],
            'in1_current': [],
            'in1_voltage': [],
            'battery1_voltage': [],
            'temperature': []
        }
        
        # UI控件初始化
        self.ip_input = ft.TextField(label="IP地址", value="192.168.1.10", expand=True)
        self.port_input = ft.TextField(label="端口", value="502", width=100)
        self.connection_button = ft.ElevatedButton("连接", on_click=self.toggle_connection, width=100)
        self.scan_button = ft.ElevatedButton("扫描设备", on_click=self.scan_devices, width=100)
        
        self.refresh_button = ft.ElevatedButton("刷新数据", on_click=self.refresh_data, width=100)
        # 将文本输入框改为滑动控件
        self.refresh_interval = ft.Slider(min=1, max=60, divisions=59, value=5, width=200, label="间隔: {value}秒")
        self.auto_refresh_button = ft.ElevatedButton("启动自动刷新", on_click=self.toggle_auto_refresh, width=150)
        
        self.record_name_input = ft.TextField(label="记录名称", value="", width=200)
        self.start_record_button = ft.ElevatedButton("开始记录", on_click=self.start_recording, width=100, disabled=True)
        self.stop_record_button = ft.ElevatedButton("停止记录", on_click=self.stop_recording, width=100, disabled=True)
        
        # 扫描结果容器
        self.scan_results_container = ft.GridView(
            controls=[],
            expand=True,
            runs_count=6,
            max_extent=180,
            spacing=8,
            run_spacing=8
            # 注意：GridView本身支持滚动，不需要额外的滚动属性
        )
        
        # 数据标签初始化
        # 二号板数据标签
        self.in1_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in1_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.in2_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in2_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.in3_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in3_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.in4_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in4_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.in5_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in5_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.in6_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in6_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.in7_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in7_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.in8_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in8_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.in9_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in9_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.in10_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.in10_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.ac_current_label = ft.Text("-- A", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_600)
        self.vbat_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        
        # 环境监测数据标签
        self.temperature_label = ft.Text("-- ℃", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_600)
        self.humidity_label = ft.Text("-- %RH", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        
        # 安全状态标签
        self.door_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_700)
        self.water_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_700)
        self.ac_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_700)
        
        # BMS数据标签
        self.battery1_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.battery2_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.battery3_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.battery4_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.battery5_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.battery6_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.battery7_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.battery8_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        
        # BMS系统参数标签
        self.total_voltage_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_600)
        self.current_label = ft.Text("--.-- A", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        self.temperature1_label = ft.Text("--.- ℃", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_600)
        self.temperature2_label = ft.Text("--.- ℃", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_600)
        
        # BMS状态信息标签
        self.balance_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_700)
        self.charge_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_700)
        self.battery_percentage_label = ft.Text("-- %", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_600)
        
        # 日志和状态控件
        self.log_text = ft.TextField(multiline=True, read_only=True, expand=True, width=600, height=400)
        self.clear_log_button = ft.ElevatedButton("清除日志", on_click=self.clear_logs, width=100)
        
        # 保存数据查看控件
        self.recordings_dropdown = ft.Dropdown(
            label="选择记录",
            options=[],
            width=300,
        )
        self.refresh_recordings_button = ft.IconButton(
            icon=ft.Icons.REFRESH,
            tooltip="刷新记录列表",
            on_click=self.refresh_recordings_list
        )
        self.export_record_button = ft.ElevatedButton(
            "导出记录",
            icon=ft.Icons.DOWNLOAD,
            on_click=self.export_selected_record,
            disabled=True
        )
        self.view_record_button = ft.ElevatedButton(
            "查看记录",
            icon=ft.Icons.VIEW_AGENDA,
            on_click=self.view_selected_record,
            disabled=True
        )
        self.recordings_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("时间戳")),
                ft.DataColumn(ft.Text("IN1电流(mA)")),
                ft.DataColumn(ft.Text("IN1电压(V)")),
                ft.DataColumn(ft.Text("电池1电压(V)")),
                ft.DataColumn(ft.Text("温度(℃)")),
            ],
            rows=[],
            expand=True,
        )
        
        # 状态栏组件 - 添加图标控件
        self.connection_status_icon = ft.Icon(name=ft.Icons.CIRCLE, color=ft.Colors.RED, size=16)
        self.connection_status_label = ft.Text("未连接", color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)
        self.auto_refresh_status_label = ft.Text("自动刷新: 已停止", size=14, color=ft.Colors.GREY_700)
        self.recording_status_label = ft.Text("记录: 未记录", size=14, color=ft.Colors.GREY_700)
        
        # 扫描状态图标
        self.scan_status_icon = ft.Icon(name=ft.Icons.SEARCH, color=ft.Colors.GREY_600, size=16)
        
        # Web服务控件
        self.web_server_status_label = ft.Text("Web服务: 已停止", size=14, color=ft.Colors.GREY_700)
        self.web_server_address_label = ft.Text("", size=12, color=ft.Colors.BLUE_700)
        self.web_port_input = ft.TextField(label="端口", value="8000", width=100, text_align=ft.TextAlign.RIGHT)
        self.start_web_button = ft.ElevatedButton("启动Web服务", on_click=self.start_web_server, width=120)
        self.stop_web_button = ft.ElevatedButton("停止Web服务", on_click=self.stop_web_server, width=120, disabled=True)
        self.copy_ip_button = ft.IconButton(icon=ft.Icons.CONTENT_COPY, tooltip="复制IP地址", on_click=self.copy_ip_address)
        
        # Content area reference for tab switching
        self.content_area = None
        self.tab_contents = []
        
        # Clock update task
        self.clock_task = None
        
        # Web server process
        self.web_server_process = None
        
    def build(self):
        """Build the main UI layout with improved coordination"""
        # Create navigation with long bar shaped buttons for compact layout
        navigation_items = [
            {
                "icon": ft.Icons.SETTINGS_OUTLINED,
                "selected_icon": ft.Icons.SETTINGS,
                "label": "连接配置",
                "index": 0
            },
            {
                "icon": ft.Icons.CONTROL_CAMERA_OUTLINED,
                "selected_icon": ft.Icons.CONTROL_CAMERA,
                "label": "控制面板",
                "index": 1
            },
            {
                "icon": ft.Icons.DASHBOARD_OUTLINED,
                "selected_icon": ft.Icons.DASHBOARD,
                "label": "二号板数据",
                "index": 2
            },
            {
                "icon": ft.Icons.BATTERY_FULL_OUTLINED,
                "selected_icon": ft.Icons.BATTERY_FULL,
                "label": "BMS数据",
                "index": 3
            },
            {
                "icon": ft.Icons.SHOW_CHART_OUTLINED,
                "selected_icon": ft.Icons.SHOW_CHART,
                "label": "数据趋势图",
                "index": 4
            },
            {
                "icon": ft.Icons.MESSAGE_OUTLINED,
                "selected_icon": ft.Icons.MESSAGE,
                "label": "通信日志",
                "index": 5
            },
            {
                "icon": ft.Icons.VIEW_LIST_OUTLINED,
                "selected_icon": ft.Icons.VIEW_LIST,
                "label": "保存数据",
                "index": 6
            }
        ]
        
        # Create long bar shaped buttons
        nav_buttons = []
        self.nav_buttons_controls = []  # Store references for selection management
        for i, item in enumerate(navigation_items):
            # 设置第一个按钮为选中状态
            if i == 0:
                bgcolor = ft.Colors.BLUE_100  # 选中时设置更明显的蓝色背景
                border = ft.border.only(left=ft.BorderSide(4, ft.Colors.BLUE))  # 添加一个左侧的高亮条
            else:
                bgcolor = ft.Colors.TRANSPARENT  # 未选中时保持透明背景
                border = None  # 初始化时无边框
                
            button = ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Icon(item["icon"], size=20),
                        ft.Text(item["label"], size=14, weight=ft.FontWeight.W_500)
                    ],
                    spacing=10,
                    alignment=ft.MainAxisAlignment.START
                ),
                padding=ft.padding.symmetric(horizontal=15, vertical=12),
                border_radius=8,
                ink=True,
                on_click=self._make_nav_click_handler(item["index"]),
                bgcolor=bgcolor,
                width=200,
                border=border
            )
            nav_buttons.append(button)
            self.nav_buttons_controls.append(button)
        
        # Create a column of long bar shaped buttons
        navigation_rail = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Container(
                        content=ft.IconButton(
                            icon=ft.Icons.REFRESH,
                            tooltip="手动刷新数据",
                            on_click=self.refresh_data,
                            icon_size=20
                        ),
                        alignment=ft.alignment.center,
                        padding=ft.padding.all(5)
                    ),
                    *nav_buttons  # 展开原有的导航按钮列表
                ],
                spacing=8,
                expand=True,
                scroll=ft.ScrollMode.AUTO
            ),
            padding=ft.padding.only(top=10),
            expand=True
        )
        
        # Create tab contents
        self.tab_contents = [
            self.build_connection_tab(),
            self.build_control_tab(),
            self.build_board_data_tab(),
            self.build_bms_data_tab(),
            self.build_chart_tab(),
            self.build_log_tab(),
            self.build_saved_data_tab(),
        ]
        
        # Create the main content area
        self.content_area = ft.Container(
            content=self.tab_contents[0],
            expand=True,
            padding=20,
            # 确保内容区域正确填充可用空间
        )
        
        # Create status info panel
        status_panel = ft.Column(
            controls=[
                ft.Text("状态信息", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
                ft.Row(
                    controls=[
                        self.connection_status_icon,
                        self.connection_status_label,
                    ],
                    spacing=8,
                    alignment=ft.MainAxisAlignment.START
                ),
                ft.Row(
                    controls=[
                        self.scan_status_icon,
                        ft.Text("扫描状态", size=14, color=ft.Colors.GREY_700),
                    ],
                    spacing=8,
                    alignment=ft.MainAxisAlignment.START
                ),
                ft.Row(
                    controls=[
                        ft.Icon(name=ft.Icons.AUTORENEW, size=16, color=ft.Colors.BLUE),
                        self.auto_refresh_status_label,
                    ],
                    spacing=8,
                    alignment=ft.MainAxisAlignment.START
                ),
                ft.Row(
                    controls=[
                        ft.Icon(name=ft.Icons.SAVE, size=16, color=ft.Colors.GREEN),
                        self.recording_status_label,
                    ],
                    spacing=8,
                    alignment=ft.MainAxisAlignment.START
                ),
                ft.Divider(height=20),
                ft.Row(
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.REFRESH,
                            tooltip="手动刷新数据",
                            on_click=self.refresh_data,
                            icon_size=20
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER
                ),
            ],
            spacing=12,
            expand=True,
        )
        
        # Create clock display
        self.clock_time = ft.Text(size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800)
        self.clock_date = ft.Text(size=13, color=ft.Colors.GREY_700)
        
        clock_panel = ft.Column(
            controls=[
                ft.Container(
                    content=ft.Icon(ft.Icons.ACCESS_TIME, size=20, color=ft.Colors.BLUE_400),
                    alignment=ft.alignment.center
                ),
                ft.Container(
                    content=self.clock_time,
                    alignment=ft.alignment.center
                ),
                ft.Container(
                    content=self.clock_date,
                    alignment=ft.alignment.center
                ),
            ],
            spacing=3,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        )
        
        # Reorder panels to put clock at the very top, then status info, then navigation
        left_panel = ft.Column(
            controls=[
                # Clock display panel at the very top
                ft.Container(
                    content=clock_panel,
                    height=90,
                    padding=10,
                    border_radius=8,
                    bgcolor=ft.Colors.GREY_50,
                    alignment=ft.alignment.center,
                ),
                # Status info panel below clock
                ft.Container(
                    content=status_panel,
                    expand=False,  # 固定高度以确保导航栏有足够空间
                    height=180,
                    padding=15,
                    border_radius=8,
                    bgcolor=ft.Colors.BLUE_50,
                ),
                # Navigation rail at the bottom
                ft.Container(
                    content=navigation_rail,
                    expand=True,  # 让导航栏自动填充剩余空间
                ),
            ],
            expand=True,
            spacing=15,
        )
        
        # Main layout - fixed left navigation, flexible right content
        main_row = ft.Row(
            controls=[
                ft.Container(
                    content=left_panel,
                    width=220,  # Increased width for long bar shaped icons
                    bgcolor=ft.Colors.WHITE,
                    border=ft.border.all(1, ft.Colors.GREY_300),
                    border_radius=8,
                    padding=10,
                ),
                ft.VerticalDivider(width=1, color=ft.Colors.GREY_300),
                self.content_area,  # Flexible content area
            ],
            expand=True,
        )
        
        # Start the clock update task
        self.clock_task = self.page.run_task(self.update_clock)
        
        # Return the main row instead of adding it to the page
        return main_row
        
    async def _delayed_init_nav_selection(self):
        """延迟初始化导航栏选中状态"""
        await asyncio.sleep(0.1)  # 延迟100毫秒
        self._on_nav_item_clicked(0)
    
    async def update_clock(self):
        """Update the clock display every second"""
        while True:
            try:
                now = datetime.now()
                # Format time as HH:MM:SS
                time_str = now.strftime("%H:%M:%S")
                # Format date as YYYY-MM-DD Weekday
                weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
                date_str = f"{now.strftime('%Y年%m月%d日')} {weekdays[now.weekday()]}"
                
                # Update clock display
                self.clock_time.value = time_str
                self.clock_date.value = date_str
                
                # Update the UI
                self.clock_time.update()
                self.clock_date.update()
            except Exception as e:
                # 如果出现异常，记录错误但继续运行
                print(f"时钟更新错误: {e}")
                pass
            
            # Wait for 1 second
            await asyncio.sleep(1)
            
    def tab_changed(self, e):
        """Handle tab change event"""
        selected_index = e.control.selected_index
        if self.content_area and len(self.tab_contents) > selected_index:
            self.content_area.content = self.tab_contents[selected_index]
            self.content_area.update()
        elif not self.content_area:
            print("Warning: content_area is None in tab_changed")
        elif len(self.tab_contents) <= selected_index:
            print(f"Warning: tab_contents index {selected_index} out of range in tab_changed, length is {len(self.tab_contents)}")
        
    def _on_nav_item_clicked(self, index):
        """Handle navigation item click event for long bar shaped buttons"""
        # Update button styles to show selection
        for i, button in enumerate(self.nav_buttons_controls):
            if i == index:
                button.bgcolor = ft.Colors.BLUE_100  # 选中时设置更明显的蓝色背景
                # 添加一个左侧的高亮条
                button.border = ft.border.only(left=ft.BorderSide(4, ft.Colors.BLUE))
            else:
                button.bgcolor = ft.Colors.TRANSPARENT  # 未选中时保持透明背景
                button.border = None  # 移除未选中项的边框
            
            # 更新每个按钮的显示
            button.update()
        
        # Update content area
        if self.content_area and len(self.tab_contents) > index:
            self.content_area.content = self.tab_contents[index]
            self.content_area.update()
        elif not self.content_area:
            print("Warning: content_area is None")
        elif len(self.tab_contents) <= index:
            print(f"Warning: tab_contents index {index} out of range, length is {len(self.tab_contents)}")
        
        # 更新整个页面以确保所有更改都被应用
        self.page.update()
        
    def _make_nav_click_handler(self, index):
        """Create a click handler for navigation items to avoid closure issues"""
        def handler(e):
            self._on_nav_item_clicked(index)
        return handler
        
    def build_connection_tab(self):
        """Build the connection configuration tab"""
        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Text("连接配置", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                    padding=ft.Padding(0, 0, 0, 10)
                ),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        self.ip_input,
                                        self.port_input,
                                        self.connection_button,
                                        self.scan_button
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                                ),
                            ],
                            spacing=10
                        ),
                        padding=20
                    )
                ),
                ft.Container(
                    content=ft.Text("扫描结果:", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
                    padding=ft.Padding(0, 10, 0, 10)
                ),
                ft.Container(
                    content=self.scan_results_container,
                    expand=True,
                    border=ft.border.all(1, ft.Colors.GREY_300),
                    border_radius=8,
                    padding=10,
                    bgcolor=ft.Colors.WHITE,
                )
            ],
            expand=True,
            spacing=20,
            scroll=ft.ScrollMode.AUTO  # 允许自由滚动，确保内容完整显示
        )
    
    def build_control_tab(self):
        """Build the control panel tab"""
        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Text("系统控制面板", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                    padding=ft.Padding(0, 0, 0, 10)
                ),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("数据刷新控制", size=18, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 5)
                                ),
                                self.refresh_button,
                                ft.Row(
                                    controls=[
                                        ft.Container(
                                            content=ft.Text("自动刷新间隔(秒):", size=16, color=ft.Colors.BLACK87),
                                            padding=ft.Padding(0, 10, 0, 5)
                                        ),
                                        self.refresh_interval,
                                        self.auto_refresh_button
                                    ],
                                    spacing=10,
                                    alignment=ft.MainAxisAlignment.START
                                )
                            ],
                            spacing=10
                        ),
                        padding=20
                    )
                ),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("数据记录控制", size=18, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 5)
                                ),
                                self.record_name_input,
                                ft.Row(
                                    controls=[
                                        self.start_record_button,
                                        self.stop_record_button
                                    ]
                                ),
                                ft.Container(
                                    content=self.recording_status_label,
                                    padding=ft.Padding(0, 10, 0, 0)
                                )
                            ],
                            spacing=10
                        ),
                        padding=20
                    )
                ),
                # Web服务控制部分
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("Web服务控制", size=18, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 5)
                                ),
                                ft.Row(
                                    controls=[
                                        self.web_port_input,
                                        self.start_web_button,
                                        self.stop_web_button,
                                        self.copy_ip_button
                                    ],
                                    alignment=ft.MainAxisAlignment.START,
                                    spacing=10
                                ),
                                ft.Container(
                                    content=ft.Column(
                                        controls=[
                                            self.web_server_status_label,
                                            self.web_server_address_label
                                        ],
                                        spacing=5
                                    ),
                                    padding=ft.Padding(0, 10, 0, 0)
                                )
                            ],
                            spacing=10
                        ),
                        padding=20
                    )
                )
            ],
            expand=True,
            spacing=20,
            scroll=ft.ScrollMode.AUTO  # 允许自由滚动，确保内容完整显示
        )
    
    def build_board_data_tab(self):
        """Build the board data monitoring tab with modern card layout"""
        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Text("二号板数据监控", size=26, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                    padding=ft.Padding(0, 0, 0, 15)
                ),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("电源监测 (IN1-IN10)", size=20, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 10)
                                ),
                                # 使用响应式GridView布局展示独立的数据项方块
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("IN1 电流", self.in1_current_label, 'blue'),
                                        self._create_data_card("IN1 电压", self.in1_voltage_label, 'green'),
                                        self._create_data_card("IN2 电流", self.in2_current_label, 'blue'),
                                        self._create_data_card("IN2 电压", self.in2_voltage_label, 'green'),
                                        self._create_data_card("IN3 电流", self.in3_current_label, 'blue'),
                                        self._create_data_card("IN3 电压", self.in3_voltage_label, 'green'),
                                        self._create_data_card("IN4 电流", self.in4_current_label, 'blue'),
                                        self._create_data_card("IN4 电压", self.in4_voltage_label, 'green'),
                                        self._create_data_card("IN5 电流", self.in5_current_label, 'blue'),
                                        self._create_data_card("IN5 电压", self.in5_voltage_label, 'green'),
                                        self._create_data_card("IN6 电流", self.in6_current_label, 'blue'),
                                        self._create_data_card("IN6 电压", self.in6_voltage_label, 'green'),
                                        self._create_data_card("IN7 电流", self.in7_current_label, 'blue'),
                                        self._create_data_card("IN7 电压", self.in7_voltage_label, 'green'),
                                        self._create_data_card("IN8 电流", self.in8_current_label, 'blue'),
                                        self._create_data_card("IN8 电压", self.in8_voltage_label, 'green'),
                                        self._create_data_card("IN9 电流", self.in9_current_label, 'blue'),
                                        self._create_data_card("IN9 电压", self.in9_voltage_label, 'green'),
                                        self._create_data_card("IN10 电流", self.in10_current_label, 'blue'),
                                        self._create_data_card("IN10 电压", self.in10_voltage_label, 'green'),
                                        self._create_data_card("AC 电流", self.ac_current_label, 'orange'),
                                        self._create_data_card("VBAT 电压", self.vbat_voltage_label, 'green'),
                                    ],
                                    expand=True,
                                    runs_count=0,  # 设置为0以启用自适应列数
                                    max_extent=190,  # 增加卡片最大宽度
                                    spacing=15,
                                    run_spacing=15,
                                    child_aspect_ratio=1.7  # 调整宽高比使卡片更美观
                                )
                            ],
                            spacing=20,
                            expand=True
                        ),
                        padding=25,
                        expand=True
                    ),
                    elevation=3,
                    expand=True
                ),
                # 添加环境监测数据部分
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("环境监测", size=20, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 10)
                                ),
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("温度", self.temperature_label, 'red'),
                                        self._create_data_card("湿度", self.humidity_label, 'blue'),
                                    ],
                                    expand=True,
                                    runs_count=0,  # 设置为0以启用自适应列数
                                    max_extent=190,  # 增加卡片最大宽度
                                    spacing=15,
                                    run_spacing=15,
                                    child_aspect_ratio=1.7  # 调整宽高比使卡片更美观
                                )
                            ],
                            spacing=20,
                            expand=True
                        ),
                        padding=25,
                        expand=True
                    ),
                    elevation=3,
                    expand=True
                ),
                # 添加安全状态部分
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("安全状态", size=20, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 10)
                                ),
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("门禁状态", self.door_status_label, 'purple'),
                                        self._create_data_card("水浸状态", self.water_status_label, 'purple'),
                                        self._create_data_card("市电状态", self.ac_status_label, 'purple'),
                                    ],
                                    expand=True,
                                    runs_count=0,  # 设置为0以启用自适应列数
                                    max_extent=190,  # 增加卡片最大宽度
                                    spacing=15,
                                    run_spacing=15,
                                    child_aspect_ratio=1.7  # 调整宽高比使卡片更美观
                                )
                            ],
                            spacing=20,
                            expand=True
                        ),
                        padding=25,
                        expand=True
                    ),
                    elevation=3,
                    expand=True
                )
            ],
            expand=True,
            spacing=25,
            scroll=ft.ScrollMode.AUTO  # 允许自由滚动，确保内容完整显示
        )
    
    def _create_data_card(self, title, value_label, color_scheme='blue'):
        """Create a data card with title and value with hover effects"""
        # Define color schemes
        color_schemes = {
            'blue': {'primary': ft.Colors.BLUE_800, 'secondary': ft.Colors.BLUE_50, 'accent': ft.Colors.BLUE_300},
            'green': {'primary': ft.Colors.GREEN_800, 'secondary': ft.Colors.GREEN_50, 'accent': ft.Colors.GREEN_300},
            'red': {'primary': ft.Colors.RED_800, 'secondary': ft.Colors.RED_50, 'accent': ft.Colors.RED_300},
            'orange': {'primary': ft.Colors.ORANGE_800, 'secondary': ft.Colors.ORANGE_50, 'accent': ft.Colors.ORANGE_300},
            'purple': {'primary': ft.Colors.PURPLE_800, 'secondary': ft.Colors.PURPLE_50, 'accent': ft.Colors.PURPLE_300},
        }
        
        colors = color_schemes.get(color_scheme, color_schemes['blue'])
        
        # Create container for hover effect
        container = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=13, weight=ft.FontWeight.W_600, color=colors['primary']),
                    value_label,
                ],
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER
            ),
            padding=15,
            width=160,
            height=95,
            border_radius=12,
            animate_scale=ft.Animation(300, ft.AnimationCurve.EASE_IN_OUT),
            animate_size=ft.Animation(300, ft.AnimationCurve.EASE_IN_OUT),
        )
        
        # Create card with hover effects
        card = ft.Card(
            content=container,
            elevation=2,
            surface_tint_color=colors['secondary'],
        )
        
        # Add mouse event handlers for hover effects
        def on_hover(e):
            if e.data == "true":  # Mouse enter
                container.scale = 1.03
                card.elevation = 6
                container.bgcolor = ft.Colors.with_opacity(0.1, colors['accent'])
            else:  # Mouse leave
                container.scale = 1.0
                card.elevation = 2
                container.bgcolor = None
            self.page.update()
        
        card.on_hover = on_hover
        return card
        
    def build_bms_data_tab(self):
        """Build the BMS data monitoring tab with modern card layout"""
        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Text("BMS保护板数据监控", size=26, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                    padding=ft.Padding(0, 0, 0, 15)
                ),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("电池电压 (1-8)", size=20, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 10)
                                ),
                                # 使用响应式GridView布局展示独立的电池数据方块
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("电池1", self.battery1_label, 'green'),
                                        self._create_data_card("电池2", self.battery2_label, 'green'),
                                        self._create_data_card("电池3", self.battery3_label, 'green'),
                                        self._create_data_card("电池4", self.battery4_label, 'green'),
                                        self._create_data_card("电池5", self.battery5_label, 'green'),
                                        self._create_data_card("电池6", self.battery6_label, 'green'),
                                        self._create_data_card("电池7", self.battery7_label, 'green'),
                                        self._create_data_card("电池8", self.battery8_label, 'green'),
                                    ],
                                    expand=True,
                                    runs_count=0,  # 设置为0以启用自适应列数
                                    max_extent=190,  # 增加卡片最大宽度
                                    spacing=15,
                                    run_spacing=15,
                                    child_aspect_ratio=1.7  # 调整宽高比使卡片更美观
                                )
                            ],
                            spacing=20,
                            expand=True
                        ),
                        padding=25,
                        expand=True
                    ),
                    elevation=3,
                    expand=True
                ),
                # 添加BMS系统参数部分
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("系统参数", size=20, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 10)
                                ),
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("总电压", self.total_voltage_label, 'green'),
                                        self._create_data_card("电流", self.current_label, 'blue'),
                                        self._create_data_card("温度1", self.temperature1_label, 'red'),
                                        self._create_data_card("温度2", self.temperature2_label, 'red'),
                                    ],
                                    expand=True,
                                    runs_count=0,  # 设置为0以启用自适应列数
                                    max_extent=190,  # 增加卡片最大宽度
                                    spacing=15,
                                    run_spacing=15,
                                    child_aspect_ratio=1.7  # 调整宽高比使卡片更美观
                                )
                            ],
                            spacing=20,
                            expand=True
                        ),
                        padding=25,
                        expand=True
                    ),
                    elevation=3,
                    expand=True
                ),
                # 添加BMS状态信息部分
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("状态信息", size=20, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 10)
                                ),
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("均衡状态", self.balance_status_label, 'purple'),
                                        self._create_data_card("充放电状态", self.charge_status_label, 'orange'),
                                        self._create_data_card("电量百分比", self.battery_percentage_label, 'blue'),
                                    ],
                                    expand=True,
                                    runs_count=0,  # 设置为0以启用自适应列数
                                    max_extent=190,  # 增加卡片最大宽度
                                    spacing=15,
                                    run_spacing=15,
                                    child_aspect_ratio=1.7  # 调整宽高比使卡片更美观
                                )
                            ],
                            spacing=20,
                            expand=True
                        ),
                        padding=25,
                        expand=True
                    ),
                    elevation=3,
                    expand=True
                )
            ],
            expand=True,
            spacing=30,  # 增加卡片间距
            scroll=ft.ScrollMode.AUTO  # 允许自由滚动，确保内容完整显示
        )
    
    def build_chart_tab(self):
        """Build the data chart tab using Flet LineChart"""
        # 创建示例数据
        data_points = [
            ft.LineChartDataPoint(0, 10),
            ft.LineChartDataPoint(1, 20),
            ft.LineChartDataPoint(2, 30),
            ft.LineChartDataPoint(3, 15),
            ft.LineChartDataPoint(4, 25),
        ]
        
        # 创建线条数据
        line_data = ft.LineChartData(
            data_points=data_points,
            stroke_width=2,
            color=ft.Colors.BLUE,
            curved=True,
        )
        
        # 创建图表
        chart = ft.LineChart(
            data_series=[line_data],
            border=ft.border.all(1, ft.Colors.GREY_300),
            horizontal_grid_lines=ft.ChartGridLines(
                color=ft.Colors.GREY_300, width=1, dash_pattern=[5, 5]
            ),
            vertical_grid_lines=ft.ChartGridLines(
                color=ft.Colors.GREY_300, width=1, dash_pattern=[5, 5]
            ),
            tooltip_bgcolor=ft.Colors.with_opacity(0.8, ft.Colors.GREY_100),
            min_y=0,
            max_y=40,
            min_x=0,
            max_x=5,
            expand=True,
        )
        
        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Text("数据趋势图", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                    padding=ft.Padding(0, 0, 0, 10)
                ),
                ft.Card(
                    content=ft.Container(
                        content=chart,
                        alignment=ft.alignment.center,
                        expand=True,
                        padding=20,
                        border_radius=8,
                        height=500,
                    ),
                    elevation=3,
                ),
                ft.Container(
                    content=ft.Row(
                        controls=[
                            ft.ElevatedButton("刷新图表", on_click=self._refresh_chart, width=100),
                            ft.Text("提示: 图表每5秒自动更新一次", size=14, color=ft.Colors.GREY_600)
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=20
                    ),
                    padding=ft.Padding(0, 20, 0, 0)
                )
            ],
            expand=True,
            alignment=ft.MainAxisAlignment.START,
            spacing=20,
            scroll=ft.ScrollMode.AUTO  # 允许自由滚动，确保内容完整显示
        )
        
    def build_log_tab(self):
        """Build the communication log tab with enhanced styling"""
        # 增加日志文本框的高度和字体大小
        self.log_text.size = 12
        self.log_text.width = None  # 移除固定宽度
        
        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Text("通信日志:", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
                    padding=ft.Padding(0, 0, 0, 10)
                ),
                ft.Container(
                    content=self.log_text,
                    expand=True,
                    border=ft.border.all(1, ft.Colors.GREY_400),
                    border_radius=8,
                    bgcolor=ft.Colors.WHITE,
                    padding=10,  # 增加内边距
                ),
                ft.Container(
                    content=self.clear_log_button,
                    alignment=ft.alignment.center_right,
                    padding=ft.Padding(0, 10, 0, 0)
                )
            ],
            expand=True,
            spacing=15,  # 增加间距
            scroll=ft.ScrollMode.AUTO  # 允许自由滚动，确保内容完整显示
        )
            
    def copy_ip_address(self, e):
        """Copy the web server IP address to clipboard"""
        import pyperclip
        try:
            ip_address = self.web_server_address_label.value.replace("访问地址: ", "")
            pyperclip.copy(ip_address)
            self.show_message("IP地址已复制到剪贴板", "info")
        except Exception as ex:
            logger.error(f"复制IP地址失败: {ex}")
            self.show_message("复制IP地址失败", "error")
    
    def start_web_server(self, e):
        """Start the web server"""
        try:
            # 检查是否已有Web服务在运行，如果有则自动关闭
            if self.check_existing_web_servers(auto_close=True):
                # 如果有现有服务在运行，自动关闭后继续启动
                self.web_server_status_label.value = "Web服务: 正在关闭现有服务..."
                self.web_server_status_label.color = ft.Colors.ORANGE_700
                self.page.update()
                
                # 等待现有服务关闭
                import time
                time.sleep(1)
            
            # 更新UI状态
            self.start_web_button.disabled = True
            self.stop_web_button.disabled = False
            self.web_server_status_label.value = "Web服务: 启动中..."
            self.web_server_status_label.color = ft.Colors.ORANGE_700
            self.page.update()
            
            # 使用localhost以确保仅本地访问
            local_ip = "localhost"
            
            # 获取用户输入的端口
            try:
                port = int(self.web_port_input.value)
                if port <= 0 or port > 65535:
                    port = 8000  # 如果端口无效，使用默认端口
                    self.web_port_input.value = "8000"
            except ValueError:
                port = 8000  # 如果输入不是数字，使用默认端口
                self.web_port_input.value = "8000"
            self.page.update()
            
            # 在新线程中启动Web服务，避免阻塞UI
            import threading
            import subprocess
            import sys
            import os
            
            def launch_web_server():
                try:
                    # 获取当前Python解释器路径
                    python_executable = sys.executable
                    
                    # 获取主程序文件路径
                    main_script = os.path.join(os.path.dirname(os.path.dirname(__file__)), "main.py")
                    main_script = os.path.abspath(main_script)
                    
                    # 启动一个新的Web服务进程
                    process = subprocess.Popen([
                        python_executable,
                        main_script,
                        "--web",
                        f"--port={port}"
                    ])
                    
                    # 保存进程引用以便后续停止
                    self.web_server_process = process
                    
                    # 更新状态
                    self.web_server_status_label.value = "Web服务: 运行中"
                    self.web_server_status_label.color = ft.Colors.GREEN_700
                    self.web_server_address_label.value = f"访问地址: http://{local_ip}:{port}"
                    self.page.update()
                    
                    logger.info(f"Web服务已启动，访问地址: http://{local_ip}:{port}")
                    self.log_message(f"Web服务已启动，可在浏览器中访问: http://{local_ip}:{port}")
                    
                    # 在浏览器中打开Web服务URL
                    self.page.launch_url(f"http://{local_ip}:{port}")
                except Exception as ex:
                    logger.error(f"启动Web服务失败: {ex}")
                    self.web_server_status_label.value = "Web服务: 启动失败"
                    self.web_server_status_label.color = ft.Colors.RED_700
                    self.start_web_button.disabled = False
                    self.stop_web_button.disabled = True
                    self.page.update()
                    self.log_message(f"启动Web服务失败: {str(ex)}")
            
            # 启动新线程
            web_thread = threading.Thread(target=launch_web_server, daemon=True)
            web_thread.start()
            
        except Exception as ex:
            logger.error(f"启动Web服务失败: {ex}")
            self.web_server_status_label.value = "Web服务: 启动失败"
            self.web_server_status_label.color = ft.Colors.RED_700
            self.start_web_button.disabled = False
            self.stop_web_button.disabled = True
            self.page.update()
            self.log_message(f"启动Web服务失败: {str(ex)}")
    
    def stop_web_server(self, e):
        """Stop the web server"""
        try:
            # 尝试停止Web服务进程
            if hasattr(self, 'web_server_process') and self.web_server_process:
                try:
                    self.web_server_process.terminate()
                    self.web_server_process.wait(timeout=5)  # 等待最多5秒优雅关闭
                    logger.info("Web服务进程已停止")
                except subprocess.TimeoutExpired:
                    # 如果优雅关闭失败，则强制杀死进程
                    self.web_server_process.kill()
                    self.web_server_process.wait()
                    logger.warning("Web服务进程已被强制终止")
                except Exception as proc_ex:
                    logger.error(f"停止Web服务进程时出错: {proc_ex}")
                finally:
                    self.web_server_process = None
            
            # 更新UI状态
            self.stop_web_button.disabled = True
            self.start_web_button.disabled = False
            self.web_server_status_label.value = "Web服务: 已停止"
            self.web_server_status_label.color = ft.Colors.GREY_700
            self.web_server_address_label.value = ""
            self.page.update()
            
            logger.info("Web服务已停止")
            self.log_message("Web服务已停止")
        except Exception as ex:
            logger.error(f"停止Web服务失败: {ex}")
            self.log_message(f"停止Web服务失败: {str(ex)}")
            
    def check_existing_web_servers(self, auto_close=False):
        """Check for existing Flet web servers and optionally close them"""
        try:
            # 检查常用端口是否已被占用
            import socket
            
            # 获取用户输入的端口
            try:
                port = int(self.web_port_input.value)
                if port <= 0 or port > 65535:
                    port = 8000
            except ValueError:
                port = 8000
            
            # 检查端口是否已被占用
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            
            if result == 0:
                warning_msg = f"检测到端口 {port} 已被占用，可能有Web服务正在运行。"
                if auto_close:
                    # 自动关闭现有服务并继续启动
                    warning_msg += "正在自动关闭现有服务并启动新的Web服务。"
                    self.log_message(warning_msg)
                    logger.warning(warning_msg)
                    # 尝试停止现有服务
                    self.stop_web_server(None)
                    # 等待一点时间让端口释放
                    import time
                    time.sleep(1)
                    return False  # 返回False表示可以继续启动
                else:
                    # 仅警告用户
                    warning_msg += "建议先停止现有服务再启动新的Web服务。"
                    self.log_message(warning_msg)
                    logger.warning(warning_msg)
                    return True  # 返回True表示检测到现有服务
            
            return False
        except Exception as ex:
            logger.error(f"检查现有Web服务时出错: {ex}")
            self.log_message(f"检查现有Web服务时出错: {str(ex)}")
            return False
    
    def build_saved_data_tab(self):
        """Build the saved data viewing tab"""
        # 初始化记录列表
        self.refresh_recordings_list(None)
        
        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Text("保存数据查看", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                    padding=ft.Padding(0, 0, 0, 10)
                ),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("记录选择", size=18, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 5)
                                ),
                                ft.Row(
                                    controls=[
                                        self.recordings_dropdown,
                                        self.refresh_recordings_button,
                                        self.view_record_button,
                                        self.export_record_button,
                                    ],
                                    alignment=ft.MainAxisAlignment.START,
                                    spacing=10
                                ),
                            ],
                            spacing=10
                        ),
                        padding=20
                    )
                ),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Container(
                                    content=ft.Text("记录数据", size=18, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_700),
                                    padding=ft.Padding(0, 0, 0, 5)
                                ),
                                ft.Container(
                                    content=self.recordings_table,
                                    expand=True,
                                    border=ft.border.all(1, ft.Colors.GREY_300),
                                    border_radius=8,
                                    padding=10,
                                    bgcolor=ft.Colors.WHITE,
                                ),
                            ],
                            spacing=10,
                            expand=True
                        ),
                        padding=20,
                        expand=True
                    ),
                    expand=True
                )
            ],
            expand=True,
            spacing=20,
            scroll=ft.ScrollMode.AUTO  # 允许自由滚动，确保内容完整显示
        )
    
    def build_status_bar(self):
        """Build the status bar"""
        return ft.Row(
            controls=[
                self.connection_status_label,
                ft.Container(expand=True),
                self.auto_refresh_status_label,
                self.recording_status_label
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
        )
    
    def refresh_recordings_list(self, e):
        """Refresh the recordings dropdown list"""
        if not self.db_manager:
            self.log_message("数据库管理器不可用")
            return
            
        try:
            # 获取记录会话列表
            recordings = self.db_manager.get_recordings()
            
            # 清空现有选项
            self.recordings_dropdown.options.clear()
            
            # 添加记录选项
            for recording in recordings:
                recording_id, name, start_time, end_time = recording
                self.recordings_dropdown.options.append(
                    ft.dropdown.Option(key=str(recording_id), text=f"{name} ({start_time})")
                )
            
            # 如果有记录，启用查看和导出按钮
            if self.recordings_dropdown.options:
                self.view_record_button.disabled = False
                self.export_record_button.disabled = False
            else:
                self.view_record_button.disabled = True
                self.export_record_button.disabled = True
                
            self.page.update()
            
        except Exception as ex:
            self.log_message(f"刷新记录列表出错: {str(ex)}")
    
    def view_selected_record(self, e):
        """View the selected recording data"""
        if not self.db_manager:
            self.log_message("数据库管理器不可用")
            return
            
        if not self.recordings_dropdown.value:
            self.log_message("请先选择一个记录")
            return
            
        try:
            recording_id = int(self.recordings_dropdown.value)
            
            # 获取记录数据
            records = self.db_manager.get_recording_data(recording_id)
            
            # 清空现有行
            self.recordings_table.rows.clear()
            
            # 添加数据行
            for record in records:
                timestamp, \
                in1_current, in1_voltage, in2_current, in2_voltage, \
                in3_current, in3_voltage, in4_current, in4_voltage, \
                in5_current, in5_voltage, in6_current, in6_voltage, \
                in7_current, in7_voltage, in8_current, in8_voltage, \
                in9_current, in9_voltage, in10_current, in10_voltage, \
                ac_current, vbat_voltage, temperature, humidity, \
                door_status, water_status, ac_status, \
                battery1_voltage, battery2_voltage, battery3_voltage, battery4_voltage, \
                battery5_voltage, battery6_voltage, battery7_voltage, battery8_voltage, \
                total_voltage, current, temperature1, temperature2, \
                balance_status, charge_discharge_status, battery_percentage = record
                
                # 添加一行数据（这里只显示部分关键数据）
                self.recordings_table.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(str(timestamp))),
                            ft.DataCell(ft.Text(str(in1_current))),
                            ft.DataCell(ft.Text(str(in1_voltage))),
                            ft.DataCell(ft.Text(str(battery1_voltage))),
                            ft.DataCell(ft.Text(str(temperature))),
                        ]
                    )
                )
            
            self.page.update()
            self.log_message(f"成功加载记录数据，共 {len(records)} 条记录")
            
        except Exception as ex:
            self.log_message(f"查看记录数据出错: {str(ex)}")
    
    def export_selected_record(self, e):
        """Export the selected recording to Excel"""
        if not self.db_manager:
            self.log_message("数据库管理器不可用")
            return
            
        if not self.recordings_dropdown.value:
            self.log_message("请先选择一个记录")
            return
            
        try:
            # 弹出文件保存对话框
            def save_file_dialog(e):
                # 在实际应用中，这里应该弹出文件保存对话框
                # 但由于Flet的限制，我们使用一个固定的文件名
                recording_id = int(self.recordings_dropdown.value)
                file_path = f"record_{recording_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
                
                # 导出记录
                if self.db_manager.export_recording_to_excel(recording_id, file_path):
                    self.log_message(f"成功导出记录到 {file_path}")
                else:
                    self.log_message("导出记录失败")
            
            save_file_dialog(None)
            
        except Exception as ex:
            self.log_message(f"导出记录出错: {str(ex)}")
    
    # Event handlers
    def toggle_connection(self, e):
        """Toggle connection to the Modbus server"""
        if not self.is_connected:
            self.connect_to_server()
        else:
            self.disconnect_from_server()
            
    def connect_to_server(self):
        """Connect to the Modbus server"""
        if not self.modbus_client:
            self.log_message("Modbus客户端不可用")
            return
            
        ip = self.ip_input.value
        port = int(self.port_input.value)
        
        if self.modbus_client.connect(ip, port):
            self.is_connected = True
            self.connection_button.text = "断开"
            self.start_record_button.disabled = False
            self.connection_status_label.value = "已连接"
            self.connection_status_label.color = ft.Colors.GREEN
            # 更新连接状态图标
            self.connection_status_icon.color = ft.Colors.GREEN
            self.log_message(f"成功连接到服务器 {ip}:{port}")
        else:
            self.log_message(f"连接服务器失败 {ip}:{port}")
            
        self.page.update()
        
    def disconnect_from_server(self):
        """Disconnect from the Modbus server"""
        if self.modbus_client:
            self.modbus_client.disconnect()
        self.is_connected = False
        self.connection_button.text = "连接"
        self.start_record_button.disabled = True
        self.stop_recording()
        self.connection_status_label.value = "未连接"
        self.connection_status_label.color = ft.Colors.RED
        # 更新连接状态图标
        self.connection_status_icon.color = ft.Colors.RED
        self.log_message("已断开服务器连接")
        self.page.update()
        
    def refresh_data(self, e=None):
        """Refresh data from the Modbus server"""
        if not self.is_connected:
            self.log_message("请先连接到服务器")
            return
            
        if not self.modbus_client or not self.db_manager:
            self.log_message("Modbus客户端或数据库管理器不可用")
            return
            
        try:
            # Read board data
            board_data = self.modbus_client.read_board_data()
            if board_data:
                self.update_board_data_display(board_data)
                self.log_message("二号板数据刷新成功")
                # 收集图表数据
                self._collect_chart_data(board_data, None)
            else:
                self.log_message("读取二号板数据失败")
                
            # Read BMS data
            bms_data = self.modbus_client.read_bms_data()
            if bms_data:
                self.update_bms_data_display(bms_data)
                self.log_message("BMS数据刷新成功")
                # 收集图表数据
                self._collect_chart_data(None, bms_data)
            else:
                self.log_message("读取BMS数据失败")
                
            # Save data to database if recording
            if self.is_recording and self.recording_id:
                self.db_manager.save_data(self.recording_id, board_data or {}, bms_data or {})
                
            # 更新图表（如果在图表标签页）
            self._update_chart_if_needed()
                
        except Exception as ex:
            self.log_message(f"刷新数据出错: {str(ex)}")
            
        self.page.update()
        
    def update_board_data_display(self, data):
        """Update board data display"""
        # Update power monitoring data (IN1-IN10)
        self.in1_current_label.value = f"{data.get('IN1_current', '--')} mA"
        self.in1_voltage_label.value = f"{data.get('IN1_voltage', '--.----')} V"
        self.in2_current_label.value = f"{data.get('IN2_current', '--')} mA"
        self.in2_voltage_label.value = f"{data.get('IN2_voltage', '--.----')} V"
        self.in3_current_label.value = f"{data.get('IN3_current', '--')} mA"
        self.in3_voltage_label.value = f"{data.get('IN3_voltage', '--.----')} V"
        self.in4_current_label.value = f"{data.get('IN4_current', '--')} mA"
        self.in4_voltage_label.value = f"{data.get('IN4_voltage', '--.----')} V"
        self.in5_current_label.value = f"{data.get('IN5_current', '--')} mA"
        self.in5_voltage_label.value = f"{data.get('IN5_voltage', '--.----')} V"
        self.in6_current_label.value = f"{data.get('IN6_current', '--')} mA"
        self.in6_voltage_label.value = f"{data.get('IN6_voltage', '--.----')} V"
        self.in7_current_label.value = f"{data.get('IN7_current', '--')} mA"
        self.in7_voltage_label.value = f"{data.get('IN7_voltage', '--.----')} V"
        self.in8_current_label.value = f"{data.get('IN8_current', '--')} mA"
        self.in8_voltage_label.value = f"{data.get('IN8_voltage', '--.----')} V"
        self.in9_current_label.value = f"{data.get('IN9_current', '--')} mA"
        self.in9_voltage_label.value = f"{data.get('IN9_voltage', '--.----')} V"
        self.in10_current_label.value = f"{data.get('IN10_current', '--')} mA"
        self.in10_voltage_label.value = f"{data.get('IN10_voltage', '--.----')} V"
        self.ac_current_label.value = f"{data.get('AC_current', '--')} A"
        self.vbat_voltage_label.value = f"{data.get('VBAT_voltage', '--.----')} V"
        
        # Update environmental monitoring data
        temp_value = data.get('temperature_value')
        if temp_value is not None:
            temp_text = f"+{temp_value}" if temp_value >= 0 else f"{temp_value}"
            self.temperature_label.value = f"{temp_text} ℃"
        else:
            self.temperature_label.value = "-- ℃"
            
        self.humidity_label.value = f"{data.get('humidity', '--')} %RH"
        
        # Update safety status
        door_status = data.get('door_status')
        door_text = '打开' if door_status == 1 else '关闭' if door_status == 0 else '--'
        self.door_status_label.value = door_text
        
        water_status = data.get('water_status')
        water_text = '有水' if water_status == 1 else '无水' if water_status == 0 else '--'
        self.water_status_label.value = water_text
        
        ac_status = data.get('ac_status')
        ac_text = '备用电源' if ac_status == 1 else '主电源' if ac_status == 0 else '--'
        self.ac_status_label.value = ac_text
        
    def update_bms_data_display(self, data):
        """Update BMS data display"""
        # Update battery voltage
        self.battery1_label.value = f"{data.get('battery1_voltage', '--.---')} V"
        self.battery2_label.value = f"{data.get('battery2_voltage', '--.---')} V"
        self.battery3_label.value = f"{data.get('battery3_voltage', '--.---')} V"
        self.battery4_label.value = f"{data.get('battery4_voltage', '--.---')} V"
        self.battery5_label.value = f"{data.get('battery5_voltage', '--.---')} V"
        self.battery6_label.value = f"{data.get('battery6_voltage', '--.---')} V"
        self.battery7_label.value = f"{data.get('battery7_voltage', '--.---')} V"
        self.battery8_label.value = f"{data.get('battery8_voltage', '--.---')} V"
        
        # Update system parameters
        self.total_voltage_label.value = f"{data.get('total_voltage', '--.---')} V"
        self.current_label.value = f"{data.get('current', '--.--')} A"
        self.temperature1_label.value = f"{data.get('temperature1', '--.-')} ℃"
        self.temperature2_label.value = f"{data.get('temperature2', '--.-')} ℃"
        
        # Update status information
        balance_status = data.get('balance_status')
        balance_text = '正在平衡' if balance_status == 1 else '未平衡' if balance_status == 0 else '--'
        self.balance_status_label.value = balance_text
        
        charge_status = data.get('charge_discharge_status')
        charge_map = {1: '充电', 2: '放电', 3: '空闲'}
        charge_text = charge_map.get(charge_status, '--')
        self.charge_status_label.value = charge_text
        
        self.battery_percentage_label.value = f"{data.get('battery_percentage', '--')} %"
        
    def _collect_chart_data(self, board_data, bms_data):
        """Collect data for charts"""
        import time
        timestamp = time.strftime("%H:%M:%S")
        
        # 限制数据点数量，只保留最近100个数据点
        if len(self.chart_data['timestamps']) >= 100:
            self.chart_data['timestamps'].pop(0)
            self.chart_data['in1_current'].pop(0)
            self.chart_data['in1_voltage'].pop(0)
            self.chart_data['battery1_voltage'].pop(0)
            self.chart_data['temperature'].pop(0)
            
        # 添加新的数据点
        self.chart_data['timestamps'].append(timestamp)
        
        if board_data:
            self.chart_data['in1_current'].append(board_data.get('IN1_current', 0))
            self.chart_data['in1_voltage'].append(board_data.get('IN1_voltage', 0))
            temp_value = board_data.get('temperature_value', 0)
            self.chart_data['temperature'].append(temp_value if temp_value is not None else 0)
            
        if bms_data:
            self.chart_data['battery1_voltage'].append(bms_data.get('battery1_voltage', 0))
            
        # 如果某个数据系列为空，则用默认值填充
        if len(self.chart_data['in1_current']) < len(self.chart_data['timestamps']):
            self.chart_data['in1_current'].append(0)
        if len(self.chart_data['in1_voltage']) < len(self.chart_data['timestamps']):
            self.chart_data['in1_voltage'].append(0)
        if len(self.chart_data['battery1_voltage']) < len(self.chart_data['timestamps']):
            self.chart_data['battery1_voltage'].append(0)
        if len(self.chart_data['temperature']) < len(self.chart_data['timestamps']):
            self.chart_data['temperature'].append(0)
            
    def _generate_chart_image(self):
        """Generate chart image using Flet LineChart component"""
        # 创建空的图表数据占位符
        # 返回空图表的base64编码字符串
        return ""
    
    def toggle_auto_refresh(self, e):
        """Toggle auto refresh"""
        if not self.is_connected:
            self.log_message("请先连接到服务器")
            return
            
        if not self.is_auto_refreshing:
            # 启动自动刷新
            try:
                # 从滑动控件获取值
                interval = int(self.refresh_interval.value)
                if interval <= 0:
                    interval = 5  # 默认5秒
                    self.refresh_interval.value = 5
            except ValueError:
                interval = 5
                self.refresh_interval.value = 5
                
            self.is_auto_refreshing = True
            self.auto_refresh_button.text = "停止自动刷新"
            self.auto_refresh_status_label.value = f"自动刷新: 运行中 ({interval}秒)"
            self.log_message(f"启动自动刷新，间隔 {interval} 秒")
            self.page.update()
            
            # 启动定时器
            self._start_auto_refresh_timer(interval)
        else:
            # 停止自动刷新
            self.is_auto_refreshing = False
            self.auto_refresh_button.text = "启动自动刷新"
            self.auto_refresh_status_label.value = "自动刷新: 已停止"
            self.log_message("停止自动刷新")
            
            # 停止定时器
            if self.auto_refresh_task:
                # 取消任务
                self.auto_refresh_task.cancel()
                self.auto_refresh_task = None
                
            self.page.update()
            
    def _start_auto_refresh_timer(self, interval):
        """Start the auto refresh timer"""
        async def refresh_loop():
            while self.is_auto_refreshing and self.is_connected:
                self.refresh_data()
                await asyncio.sleep(interval)
                
        # 启动异步循环并保存任务引用
        self.auto_refresh_task = self.page.run_task(refresh_loop)
        
    def select_device(self, ip, port):
        """Select a device and populate the connection fields"""
        self.ip_input.value = ip
        self.port_input.value = str(port)
        self.log_message(f"已选择设备: {ip}:{port}")
        self.page.update()
        
    def start_recording(self, e):
        """Start data recording"""
        if not self.is_connected:
            self.log_message("请先连接到服务器")
            return
            
        if not self.db_manager:
            self.log_message("数据库管理器不可用")
            return
            
        try:
            recording_name = self.record_name_input.value or f"记录_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Start recording in database
            self.recording_id = self.db_manager.start_recording(recording_name)
            self.is_recording = True
            
            self.start_record_button.disabled = True
            self.stop_record_button.disabled = False
            
            self.recording_status_label.value = f"记录: {recording_name}"
            self.log_message(f"开始数据记录: {recording_name}")
        except Exception as ex:
            self.log_message(f"开始记录出错: {str(ex)}")
            
        self.page.update()
        
    def stop_recording(self, e=None):
        """Stop data recording"""
        if not self.db_manager:
            self.log_message("数据库管理器不可用")
            return
            
        try:
            if self.is_recording:
                # Stop recording in database
                self.db_manager.stop_recording(self.recording_id)
                self.is_recording = False
                self.recording_id = None
                
                self.start_record_button.disabled = False
                self.stop_record_button.disabled = True
                
                self.recording_status_label.value = "记录: 未记录"
                self.log_message("数据记录已停止")
        except Exception as ex:
            self.log_message(f"停止记录出错: {str(ex)}")
            
        self.page.update()
        
    def scan_devices(self, e):
        """Scan for Modbus devices"""
        if not self.scanner:
            self.log_message("设备扫描功能不可用")
            return
            
        # 更新扫描状态图标
        self.scan_status_icon.name = ft.Icons.HOURGLASS_EMPTY
        self.scan_status_icon.color = ft.Colors.ORANGE
        self.page.update()
            
        # 获取基础IP地址
        ip_input = self.ip_input.value
        if not ip_input:
            self.log_message("请输入IP地址")
            # 恢复扫描状态图标
            self.scan_status_icon.name = ft.Icons.SEARCH
            self.scan_status_icon.color = ft.Colors.GREY
            self.page.update()
            return
            
        try:
            port = int(self.port_input.value)
        except ValueError:
            self.log_message("端口号必须是数字")
            # 恢复扫描状态图标
            self.scan_status_icon.name = ft.Icons.SEARCH
            self.scan_status_icon.color = ft.Colors.GREY
            self.page.update()
            return
            
        # 提取基础IP地址段
        ip_parts = ip_input.split('.')
        if len(ip_parts) != 4:
            self.log_message('无效的IP地址格式')
            # 恢复扫描状态图标
            self.scan_status_icon.name = ft.Icons.SEARCH
            self.scan_status_icon.color = ft.Colors.GREY
            self.page.update()
            return
            
        base_ip_prefix = '.'.join(ip_parts[:3])
        base_ip = f"{base_ip_prefix}.1"  # 使用.x.1作为基础IP进行扫描
            
        # 清空之前的扫描结果
        self.scan_results_container.controls.clear()
        self.found_devices_set.clear()
        
        # 启动扫描线程 - 优化参数：减少超时时间到0.1秒，减少扫描范围到1-50，减少并发线程数到10
        self.scanner_thread = ScannerThread(self.scanner, base_ip, port, timeout=0.1, ip_range=(1, 50), max_workers=10)
        self.scanner_thread.start()
        
        self.log_message(f"开始扫描设备 {base_ip_prefix}.*:{port} (超时: 0.1秒, 范围: 1-50, 并发: 10线程)")        
    def on_device_found(self, ip, port):
        """Callback when a device is found - 使用线程安全的方式更新UI"""
        try:
            # 检查是否已经添加过该设备
            device_key = f"{ip}:{port}"
            if device_key not in self.found_devices_set:
                self.found_devices_set.add(device_key)
                
                # 记录调试信息
                self.log_message(f"发现设备: {ip}:{port}")
                
                # 创建独立的设备卡片
                device_card = ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text(f"设备地址: {ip}:{port}", size=14, weight=ft.FontWeight.BOLD),
                                ft.ElevatedButton(
                                    "选择设备", 
                                    on_click=lambda _: self.select_device(ip, port),
                                    width=80,
                                    height=30
                                )
                            ],
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER
                        ),
                        padding=10,
                        width=160,
                        height=100
                    ),
                    elevation=3
                )
                
                # 直接更新UI，不使用异步调用
                self.scan_results_container.controls.append(device_card)
                self.page.update()
                
                # 记录调试信息
                self.log_message(f"已添加设备卡片: {ip}:{port}，当前共有 {len(self.scan_results_container.controls)} 个设备")
        except Exception as e:
            self.log_message(f"添加设备卡片时出错: {str(e)}")
            
    def on_scan_finished(self, devices):
        """Callback when scan is finished"""
        try:
            self.log_message(f"设备扫描完成，共发现 {len(devices)} 个设备")
            self.log_message(f"扫描结果显示容器中有 {len(self.scan_results_container.controls)} 个控件")
            # 更新扫描状态图标为完成状态
            self.scan_status_icon.name = ft.Icons.CHECK_CIRCLE
            self.scan_status_icon.color = ft.Colors.GREEN
            self.page.update()
        except Exception as e:
            self.log_message(f"扫描完成处理时出错: {str(e)}")
            
    def select_device(self, ip, port):
        """Select a device and populate the connection fields"""
        self.ip_input.value = ip
        self.port_input.value = str(port)
        self.log_message(f"已选择设备: {ip}:{port}")
        self.page.update()
        
    def log_message(self, message):
        """Add a message to the log with enhanced formatting"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]  # 包含毫秒
        log_entry = f"[{timestamp}] {message}\n"
        self.log_text.value = log_entry + self.log_text.value
        self.page.update()
        
    def log_communication(self, direction, device_addr, function_code, data=None):
        """Log detailed communication information"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]  # 包含毫秒
        if direction == "TX":
            direction_text = "发送"
            color = "#27ae60"  # 绿色
        else:
            direction_text = "接收"
            color = "#2980b9"  # 蓝色
            
        if data:
            log_entry = f"[{timestamp}] [{direction_text}] 设备:{device_addr} 功能码:{function_code} 数据:{data}\n"
        else:
            log_entry = f"[{timestamp}] [{direction_text}] 设备:{device_addr} 功能码:{function_code}\n"
            
        # 使用不同颜色显示发送和接收的消息
        colored_log = f"<font color='{color}'>{log_entry.strip()}</font>\n"
        
        # 由于TextField不支持HTML，我们还是使用普通文本
        self.log_text.value = log_entry + self.log_text.value
        self.page.update()
        
    def clear_logs(self, e):
        """Clear log messages"""
        self.log_text.value = ""
        self.log_message("日志已清除")
        self.page.update()
        
    def _refresh_chart(self, e):
        """Refresh chart manually"""
        # 图表会自动更新，这里只需记录日志
        self.log_message("图表已刷新")
        
    def _update_chart_if_needed(self):
        """Update chart if the chart tab is active"""
        try:
            # 检查当前是否在图表标签页
            if hasattr(self.page, 'controls') and len(self.page.controls) > 0:
                main_control = self.page.controls[0]
                if hasattr(main_control, 'controls') and len(main_control.controls) > 2:
                    tabs_control = main_control.controls[2]
                    if hasattr(tabs_control, 'tabs') and len(tabs_control.tabs) > 4:
                        # 如果当前选中的标签是图表标签（索引4）
                        if tabs_control.selected_index == 4:
                            self._refresh_chart(None)
        except Exception as ex:
            # 静默处理错误，避免影响主程序
            pass
            
    def on_window_close(self):
        """Handle window close event to clean up resources"""
        try:
            # 停止自动刷新任务
            if self.auto_refresh_task:
                self.auto_refresh_task.cancel()
                self.auto_refresh_task = None
            
            # 停止时钟更新任务
            if hasattr(self, 'clock_task') and self.clock_task:
                try:
                    self.clock_task.cancel()
                except:
                    pass
                finally:
                    self.clock_task = None
            
            # 停止Web服务器
            if hasattr(self, 'web_server_process') and self.web_server_process:
                try:
                    self.web_server_process.terminate()
                    self.web_server_process.wait(timeout=2)
                except:
                    pass
                finally:
                    self.web_server_process = None
            
            # 停止扫描线程
            if hasattr(self, 'scanner_thread') and self.scanner_thread:
                try:
                    if self.scanner_thread.is_alive():
                        self.scanner_thread.join(timeout=1)
                except:
                    pass
                finally:
                    self.scanner_thread = None
                    
            # 断开Modbus连接
            if hasattr(self, 'modbus_client') and self.modbus_client:
                try:
                    self.modbus_client.disconnect()
                except:
                    pass
        except Exception as e:
            logger.error(f"Error during window close: {e}")
        finally:
            # 确保页面更新
            try:
                self.page.update()
            except:
                pass

