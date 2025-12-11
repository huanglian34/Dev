import flet as ft
import sys
import os
import asyncio
from datetime import datetime

# Add the utils directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))

try:
    from utils.modbus_client import ModbusClient
    from utils.database import DatabaseManager
    from utils.scanner import DeviceScanner, ScannerThread
except ImportError:
    # Handle the case where the modules are not available
    ModbusClient = None
    DatabaseManager = None
    DeviceScanner = None
    ScannerThread = None

class SCADAMainWindow:
    def __init__(self, page: ft.Page):
        """Initialize the main window"""
        self.page = page
        self.page.title = "SCADA桌面监控系统"
        self.page.window_width = 1200
        self.page.window_height = 800
        
        # 初始化Modbus客户端和数据库管理器
        self.modbus_client = ModbusClient()
        self.db_manager = DatabaseManager()
        
        # 初始化设备扫描器
        self.scanner = DeviceScanner()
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
        
        # 图表控件引用
        self.line_chart = None
        
        # UI控件初始化
        self.ip_input = ft.TextField(label="IP地址", value="192.168.1.10", expand=True)
        self.port_input = ft.TextField(label="端口", value="502", width=100)
        self.connection_button = ft.ElevatedButton("连接", on_click=self.toggle_connection, width=100)
        self.scan_button = ft.ElevatedButton("扫描设备", on_click=self.scan_devices, width=100)
        
        self.refresh_button = ft.ElevatedButton("刷新数据", on_click=self.refresh_data, width=100)
        self.refresh_interval = ft.TextField(label="间隔(秒)", value="5", width=100)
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
        )
        
        # 数据标签初始化
        # 二号板数据标签
        self.in1_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in1_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.in2_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in2_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.in3_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in3_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.in4_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in4_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.in5_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in5_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.in6_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in6_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.in7_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in7_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.in8_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in8_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.in9_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in9_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.in10_current_label = ft.Text("-- mA", size=14, weight=ft.FontWeight.BOLD)
        self.in10_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        self.ac_current_label = ft.Text("-- A", size=14, weight=ft.FontWeight.BOLD)
        self.vbat_voltage_label = ft.Text("--.---- V", size=14, weight=ft.FontWeight.BOLD)
        
        # 环境监测数据标签
        self.temperature_label = ft.Text("-- ℃", size=14, weight=ft.FontWeight.BOLD)
        self.humidity_label = ft.Text("-- %RH", size=14, weight=ft.FontWeight.BOLD)
        
        # 安全状态标签
        self.door_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD)
        self.water_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD)
        self.ac_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD)
        
        # BMS数据标签
        self.battery1_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD)
        self.battery2_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD)
        self.battery3_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD)
        self.battery4_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD)
        self.battery5_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD)
        self.battery6_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD)
        self.battery7_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD)
        self.battery8_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD)
        
        # BMS系统参数标签
        self.total_voltage_label = ft.Text("--.--- V", size=14, weight=ft.FontWeight.BOLD)
        self.current_label = ft.Text("--.-- A", size=14, weight=ft.FontWeight.BOLD)
        self.temperature1_label = ft.Text("--.- ℃", size=14, weight=ft.FontWeight.BOLD)
        self.temperature2_label = ft.Text("--.- ℃", size=14, weight=ft.FontWeight.BOLD)
        
        # BMS状态信息标签
        self.balance_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD)
        self.charge_status_label = ft.Text("--", size=14, weight=ft.FontWeight.BOLD)
        self.battery_percentage_label = ft.Text("-- %", size=14, weight=ft.FontWeight.BOLD)
        
        # 日志和状态控件
        self.log_text = ft.TextField(multiline=True, read_only=True, expand=True, width=600, height=400)
        self.clear_log_button = ft.ElevatedButton("清除日志", on_click=self.clear_logs, width=100)
        
        # 状态栏组件 - 添加图标控件
        self.connection_status_icon = ft.Icon(name=ft.Icons.CIRCLE, color=ft.Colors.RED, size=16)
        self.connection_status_label = ft.Text("未连接", color=ft.Colors.RED, weight=ft.FontWeight.BOLD)
        self.auto_refresh_status_label = ft.Text("自动刷新: 已停止", size=14)
        self.recording_status_label = ft.Text("记录: 未记录", size=14)
        
        # 扫描状态图标
        self.scan_status_icon = ft.Icon(name=ft.Icons.SEARCH, color=ft.Colors.GREY, size=16)
        
    def build(self):
        """Build the main UI layout"""
        # Create tabs
        tabs = ft.Tabs(
            selected_index=0,
            animation_duration=300,
            tabs=[
                ft.Tab(
                    text="连接配置",
                    content=self.build_connection_tab()
                ),
                ft.Tab(
                    text="控制面板",
                    content=self.build_control_tab()
                ),
                ft.Tab(
                    text="二号板数据",
                    content=self.build_board_data_tab()
                ),
                ft.Tab(
                    text="BMS数据",
                    content=self.build_bms_data_tab()
                ),
                ft.Tab(
                    text="数据趋势图",
                    content=self.build_chart_tab()
                ),
                ft.Tab(
                    text="通信日志",
                    content=self.build_log_tab()
                ),
            ],
            expand=1,
        )
        
        # Main layout - 使用简单的Column布局，将状态信息放在顶部
        main_column = ft.Column(
            controls=[
                # Top status bar with connection status and refresh button
                ft.Container(
                    content=ft.Row(
                        controls=[
                            ft.Row(
                                controls=[
                                    self.connection_status_icon,
                                    self.connection_status_label,
                                ],
                                spacing=5,
                                alignment=ft.MainAxisAlignment.START
                            ),
                            ft.Container(expand=True),
                            ft.Row(
                                controls=[
                                    self.scan_status_icon,
                                    self.auto_refresh_status_label,
                                ],
                                spacing=5,
                                alignment=ft.MainAxisAlignment.END
                            ),
                            ft.IconButton(
                                icon=ft.Icons.REFRESH,
                                tooltip="手动刷新数据",
                                on_click=self.refresh_data,
                                icon_size=20
                            )
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    bgcolor=ft.Colors.WHITE,
                    border=ft.border.all(1, ft.Colors.GREY_300),
                    border_radius=5,
                    padding=ft.padding.symmetric(horizontal=10, vertical=5),
                    width=None,  # Allow full width
                    height=50,
                ),
                # Main content area
                ft.Divider(),
                tabs,
            ],
            expand=True
        )
        
        return main_column
    
    def build_connection_tab(self):
        """Build the connection configuration tab"""
        return ft.Column(
            controls=[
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
                ft.Text("扫描结果:", size=16, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=self.scan_results_container,
                    expand=True
                )
            ],
            expand=True,
            spacing=20
        )
    
    def build_control_tab(self):
        """Build the control panel tab"""
        return ft.Column(
            controls=[
                ft.Text("系统控制面板", size=24, weight=ft.FontWeight.BOLD),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text("数据刷新控制", size=18, weight=ft.FontWeight.W_600),
                                self.refresh_button,
                                ft.Row(
                                    controls=[
                                        ft.Text("自动刷新间隔(秒):", size=16),
                                        self.refresh_interval,
                                        self.auto_refresh_button
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN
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
                                ft.Text("数据记录控制", size=18, weight=ft.FontWeight.W_600),
                                self.record_name_input,
                                ft.Row(
                                    controls=[
                                        self.start_record_button,
                                        self.stop_record_button
                                    ]
                                ),
                                self.recording_status_label
                            ],
                            spacing=10
                        ),
                        padding=20
                    )
                )
            ],
            expand=True,
            spacing=20
        )
    
    def build_board_data_tab(self):
        """Build the board data monitoring tab"""
        return ft.Column(
            controls=[
                ft.Text("二号板数据监控", size=24, weight=ft.FontWeight.BOLD),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text("电源监测 (IN1-IN10)", size=18, weight=ft.FontWeight.W_600),
                                # 使用GridView布局展示独立的数据项方块
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("IN1 电流", self.in1_current_label),
                                        self._create_data_card("IN1 电压", self.in1_voltage_label),
                                        self._create_data_card("IN2 电流", self.in2_current_label),
                                        self._create_data_card("IN2 电压", self.in2_voltage_label),
                                        self._create_data_card("IN3 电流", self.in3_current_label),
                                        self._create_data_card("IN3 电压", self.in3_voltage_label),
                                        self._create_data_card("IN4 电流", self.in4_current_label),
                                        self._create_data_card("IN4 电压", self.in4_voltage_label),
                                        self._create_data_card("IN5 电流", self.in5_current_label),
                                        self._create_data_card("IN5 电压", self.in5_voltage_label),
                                        self._create_data_card("IN6 电流", self.in6_current_label),
                                        self._create_data_card("IN6 电压", self.in6_voltage_label),
                                        self._create_data_card("IN7 电流", self.in7_current_label),
                                        self._create_data_card("IN7 电压", self.in7_voltage_label),
                                        self._create_data_card("IN8 电流", self.in8_current_label),
                                        self._create_data_card("IN8 电压", self.in8_voltage_label),
                                        self._create_data_card("IN9 电流", self.in9_current_label),
                                        self._create_data_card("IN9 电压", self.in9_voltage_label),
                                        self._create_data_card("IN10 电流", self.in10_current_label),
                                        self._create_data_card("IN10 电压", self.in10_voltage_label),
                                        self._create_data_card("AC 电流", self.ac_current_label),
                                        self._create_data_card("VBAT 电压", self.vbat_voltage_label),
                                    ],
                                    expand=True,
                                    runs_count=5,
                                    max_extent=160,
                                    spacing=8,
                                    run_spacing=8
                                )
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
            spacing=20
        )
    
    def _create_data_card(self, title, value_label):
        """Create a data card with title and value"""
        return ft.Card(
            content=ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text(title, size=12, weight=ft.FontWeight.W_500, color=ft.Colors.GREY_700),
                        value_label,
                    ],
                    spacing=3,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER
                ),
                padding=10,
                width=150,
                height=80
            ),
            elevation=2
        )
    
    def build_bms_data_tab(self):
        """Build the BMS data monitoring tab"""
        return ft.Column(
            controls=[
                ft.Text("BMS保护板数据监控", size=24, weight=ft.FontWeight.BOLD),
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text("电池电压 (1-8)", size=18, weight=ft.FontWeight.W_600),
                                # 使用GridView布局展示独立的电池数据方块
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("电池1", self.battery1_label),
                                        self._create_data_card("电池2", self.battery2_label),
                                        self._create_data_card("电池3", self.battery3_label),
                                        self._create_data_card("电池4", self.battery4_label),
                                        self._create_data_card("电池5", self.battery5_label),
                                        self._create_data_card("电池6", self.battery6_label),
                                        self._create_data_card("电池7", self.battery7_label),
                                        self._create_data_card("电池8", self.battery8_label),
                                    ],
                                    expand=True,
                                    runs_count=5,
                                    max_extent=160,
                                    spacing=8,
                                    run_spacing=8
                                )
                            ],
                            spacing=10,
                            expand=True
                        ),
                        padding=20,
                        expand=True
                    ),
                    expand=True
                ),
                # 添加BMS系统参数部分
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text("系统参数", size=18, weight=ft.FontWeight.W_600),
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("总电压", self.total_voltage_label),
                                        self._create_data_card("电流", self.current_label),
                                        self._create_data_card("温度1", self.temperature1_label),
                                        self._create_data_card("温度2", self.temperature2_label),
                                    ],
                                    expand=True,
                                    runs_count=5,
                                    max_extent=160,
                                    spacing=8,
                                    run_spacing=8
                                )
                            ],
                            spacing=10,
                            expand=True
                        ),
                        padding=20,
                        expand=True
                    ),
                    expand=True
                ),
                # 添加BMS状态信息部分
                ft.Card(
                    content=ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text("状态信息", size=18, weight=ft.FontWeight.W_600),
                                ft.GridView(
                                    controls=[
                                        self._create_data_card("均衡状态", self.balance_status_label),
                                        self._create_data_card("充放电状态", self.charge_status_label),
                                        self._create_data_card("电量百分比", self.battery_percentage_label),
                                    ],
                                    expand=True,
                                    runs_count=5,
                                    max_extent=160,
                                    spacing=8,
                                    run_spacing=8
                                )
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
            spacing=20
        )
    
    def build_chart_tab(self):
        """Build the data chart tab"""
        # 创建折线图控件
        self.line_chart = ft.LineChart(
            data_series=[
                ft.LineChartData(
                    data_points=[],
                    stroke_width=2,
                    color=ft.Colors.BLUE,
                    curved=True,
                    stroke_cap_round=True,
                ),
            ],
            left_axis=ft.ChartAxis(
                labels_size=40,
                title=ft.Text("数值"),
            ),
            bottom_axis=ft.ChartAxis(
                labels_size=30,
                title=ft.Text("时间"),
            ),
            tooltip_bgcolor=ft.Colors.with_opacity(0.8, ft.Colors.GREY_800),
            expand=True,
        )
        
        return ft.Column(
            controls=[
                ft.Text("数据趋势图", size=24, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=self.line_chart,
                    alignment=ft.alignment.center,
                    expand=True,
                    padding=20
                ),
                ft.Row(
                    controls=[
                        ft.ElevatedButton("刷新图表", on_click=self._refresh_flet_chart, width=100),
                        ft.Text("提示: 图表会根据当前数据自动更新", size=14, color=ft.Colors.GREY)
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=20
                )
            ],
            expand=True,
            alignment=ft.MainAxisAlignment.START,
            spacing=20
        )
        
    def build_log_tab(self):
        """Build the communication log tab"""
        return ft.Column(
            controls=[
                ft.Text("通信日志:", size=16, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=self.log_text,
                    expand=True,
                    border=ft.border.all(1, ft.Colors.GREY),
                    border_radius=5
                ),
                self.clear_log_button
            ],
            expand=True,
            spacing=10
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
            else:
                self.log_message("读取二号板数据失败")
                
            # Read BMS data
            bms_data = self.modbus_client.read_bms_data()
            if bms_data:
                self.update_bms_data_display(bms_data)
                self.log_message("BMS数据刷新成功")
            else:
                self.log_message("读取BMS数据失败")
                
            # Save data to database if recording
            if self.is_recording and self.recording_id:
                self.db_manager.save_data(self.recording_id, board_data or {}, bms_data or {})
                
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
        
    def _refresh_flet_chart(self, e):
        """Refresh Flet chart with current data"""
        # 这里应该从数据源获取最新的数据并更新图表
        # 由于这是一个示例，我们生成一些模拟数据
        import random
        from datetime import datetime
        
        # 生成模拟数据点
        data_points = []
        for i in range(10):
            data_points.append(
                ft.LineChartDataPoint(
                    x=i,
                    y=random.randint(10, 100),
                    tooltip=f"时间: {i}s\n数值: {random.randint(10, 100)}"
                )
            )
            
        # 更新图表数据
        if self.line_chart and self.line_chart.data_series:
            self.line_chart.data_series[0].data_points = data_points
            self.line_chart.update()
            
        self.log_message("Flet图表已刷新")
        
    def toggle_auto_refresh(self, e):
        """Toggle auto refresh"""
        if not self.is_connected:
            self.log_message("请先连接到服务器")
            return
            
        if not self.is_auto_refreshing:
            # 启动自动刷新
            try:
                interval = int(self.refresh_interval.value)
                if interval <= 0:
                    interval = 5  # 默认5秒
                    self.refresh_interval.value = "5"
            except ValueError:
                interval = 5
                self.refresh_interval.value = "5"
                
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
        
    def add_scan_result(self, ip, port):
        """Add a scan result to the table"""
        # Create a row with IP, port, and a select button
        select_button = ft.ElevatedButton("选择", on_click=lambda _: self.select_device(ip, port))
        
        self.scan_results.rows.append(
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text(ip)),
                    ft.DataCell(ft.Text(str(port))),
                    ft.DataCell(select_button)
                ]
            )
        )
        self.page.update()
        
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
            
            self.record_status_label.value = f"状态: 记录中 - {recording_name}"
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
                
                self.record_status_label.value = "状态: 未记录"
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
        
        # 启动扫描线程 - 优化参数：减少超时时间到0.5秒，增加并发线程数到100
        self.scanner_thread = ScannerThread(self.scanner, base_ip, port, timeout=0.5, ip_range=(1, 255), max_workers=100)
        self.scanner_thread.start()
        
        self.log_message(f"开始扫描设备 {base_ip_prefix}.*:{port} (超时: 0.5秒, 并发: 100线程)")
        
    def on_device_found(self, ip, port):
        """Callback when a device is found - 使用线程安全的方式更新UI"""
        # 检查是否已经添加过该设备
        device_key = f"{ip}:{port}"
        if device_key not in self.found_devices_set:
            self.found_devices_set.add(device_key)
            
            # 使用线程安全的方式更新UI
            def update_ui():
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
                
                self.scan_results_container.controls.append(device_card)
                self.page.update()
            
            # 在主线程中执行UI更新
            self.page.run_thread(update_ui)
        
    def on_scan_finished(self, devices):
        """Callback when scan is finished"""
        self.log_message(f"设备扫描完成，共发现 {len(devices)} 个设备")
        # 更新扫描状态图标为完成状态
        self.scan_status_icon.name = ft.Icons.CHECK_CIRCLE
        self.scan_status_icon.color = ft.Colors.GREEN
        self.page.update()
        
    def select_device(self, ip, port):
        """Select a device and populate the connection fields"""
        self.ip_input.value = ip
        self.port_input.value = str(port)
        self.log_message(f"已选择设备: {ip}:{port}")
        self.page.update()
        
    def log_message(self, message):
        """Add a message to the log"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        self.log_text.value = log_entry + self.log_text.value
        self.page.update()
        
    def clear_logs(self, e):
        """Clear log messages"""
        self.log_text.value = ""
        self.log_message("日志已清除")
        self.page.update()
