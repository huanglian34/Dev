import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pymodbus.client import ModbusTcpClient
import logging

# Configure logger for the scanner module
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Create console handler and set level to debug
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)

# Create formatter
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# Add formatter to ch
ch.setFormatter(formatter)

# Add ch to logger
logger.addHandler(ch)


class DeviceScanner:
    """设备扫描器类"""
    
    def __init__(self):
        self.is_scanning = False
        self.found_devices = []
        self.found_devices_set = set()  # 用于过滤重复设备
        self.callbacks = {
            'device_found': [],
            'scan_progress': [],
            'scan_finished': [],
            'scan_error': [],
            'log_message': []
        }
        
    def add_callback(self, event_type, callback):
        """添加回调函数"""
        if event_type in self.callbacks:
            self.callbacks[event_type].append(callback)
            
    def remove_callback(self, event_type, callback):
        """移除回调函数"""
        if event_type in self.callbacks and callback in self.callbacks[event_type]:
            self.callbacks[event_type].remove(callback)
            
    def _trigger_callback(self, event_type, *args):
        """触发回调函数"""
        if event_type in self.callbacks:
            for callback in self.callbacks[event_type]:
                callback(*args)
        
    def scan_network(self, base_ip, port=502, timeout=0.05, ip_range=(1, 100), max_workers=20):
        """
        扫描网络中的Modbus设备（使用多线程并发扫描）
        
        Args:
            base_ip (str): 基础IP地址 (如: 192.168.1.1)
            port (int): 端口号，默认502
            timeout (float): 连接超时时间，默认0.05秒（减少超时时间）
            ip_range (tuple): IP范围 (start, end)，默认(1, 100)（减少扫描范围）
            max_workers (int): 最大并发线程数，默认20（减少并发数）
        """
        if self.is_scanning:
            self._trigger_callback('log_message', "扫描已在进行中...")
            return
            
        self.is_scanning = True
        self.found_devices = []
        self.found_devices_set = set()  # 重置设备集合
        
        try:
            # 提取基础IP地址段
            ip_parts = base_ip.split('.')
            if len(ip_parts) != 4:
                self._trigger_callback('log_message', '无效的IP地址格式')
                self.is_scanning = False
                return
                
            base_ip_prefix = '.'.join(ip_parts[:3])
            
            start_ip, end_ip = ip_range
            total_ips = end_ip - start_ip + 1
            scanned_count = 0
            
            self._trigger_callback('log_message', f'开始扫描网络 {base_ip_prefix}.{start_ip}-{end_ip}:{port}，使用 {max_workers} 个并发线程')
            
            # 生成IP地址列表
            ip_list = [f"{base_ip_prefix}.{i}" for i in range(start_ip, end_ip + 1)]
            
            # 使用线程池并发扫描
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # 提交所有扫描任务
                future_to_ip = {executor.submit(self._scan_single_device, ip, port, timeout): ip for ip in ip_list}
                
                # 处理完成的任务
                for future in as_completed(future_to_ip):
                    if not self.is_scanning:  # 检查是否被中断
                        break
                        
                    ip = future_to_ip[future]
                    scanned_count += 1
                    
                    # 发出进度信号
                    self._trigger_callback('scan_progress', scanned_count, total_ips)
                    
                    try:
                        result = future.result()
                        if result:
                            device_key = f"{result[0]}:{result[1]}"
                            # 检查是否已经发现过该设备
                            if device_key not in self.found_devices_set:
                                self.found_devices_set.add(device_key)
                                device_info = result
                                self.found_devices.append(device_info)
                                self._trigger_callback('device_found', result[0], result[1])
                                self._trigger_callback('log_message', f'发现Modbus设备: {result[0]}:{result[1]}')
                    except Exception as e:
                        # 记录单个IP扫描的错误，但不再输出到日志以减少干扰
                        pass
            
            self.is_scanning = False
            self._trigger_callback('scan_finished', self.found_devices)
            self._trigger_callback('log_message', f'设备扫描完成，共发现 {len(self.found_devices)} 个设备')
            
        except Exception as e:
            self.is_scanning = False
            error_msg = f'设备扫描出错: {str(e)}'
            self._trigger_callback('log_message', error_msg)
            self._trigger_callback('scan_error', error_msg)
    
    def _scan_single_device(self, ip, port, timeout):
        """
        扫描单个设备
        
        Args:
            ip (str): IP地址
            port (int): 端口号
            timeout (float): 连接超时时间
            
        Returns:
            tuple or None: (ip, port) 如果是Modbus设备，否则None
        """
        try:
            # 记录开始扫描
            logger.debug(f"开始扫描设备 {ip}:{port}")
            
            # 尝试连接到设备
            client = ModbusTcpClient(host=ip, port=port, timeout=timeout)
            connection_result = client.connect()
            logger.debug(f"连接结果 {ip}:{port} - {connection_result}")
            
            if connection_result:
                # 记录连接成功
                logger.debug(f"连接成功 {ip}:{port}")
                
                # 尝试读取一些寄存器来验证是否为Modbus设备
                try:
                    rr = client.read_holding_registers(0x0000, count=1, device_id=1)
                    if not rr.isError():
                        client.close()
                        logger.info(f"发现Modbus设备 {ip}:{port}")
                        return (ip, port)
                    else:
                        logger.debug(f"设备 {ip}:{port} 不是有效的Modbus设备: {rr}")
                except Exception as e:
                    logger.debug(f"设备 {ip}:{port} 读取寄存器失败: {str(e)}")
                    client.close()
                    return None
                client.close()
            else:
                logger.debug(f"无法连接到设备 {ip}:{port}")
            return None
        except Exception as e:
            logger.debug(f"扫描设备 {ip}:{port} 时出错: {str(e)}")
            if 'client' in locals():
                client.close()
            return None
    
    def stop_scan(self):
        """停止扫描"""
        self.is_scanning = False
        self._trigger_callback('log_message', '扫描已停止')


class ScannerThread:
    """扫描线程类"""
    
    def __init__(self, scanner, base_ip, port=502, timeout=1.0, ip_range=(1, 255), max_workers=50):
        self.scanner = scanner
        self.base_ip = base_ip
        self.port = port
        self.timeout = timeout
        self.ip_range = ip_range
        self.max_workers = max_workers
        self.thread = None
        
    def run(self):
        self.scanner.scan_network(self.base_ip, self.port, self.timeout, self.ip_range, self.max_workers)
        
    def start(self):
        """启动扫描线程"""
        self.thread = threading.Thread(target=self.run)
        self.thread.daemon = True
        self.thread.start()
        
    def stop(self):
        """停止扫描"""
        self.scanner.stop_scan()
        
    def is_alive(self):
        """检查线程是否还在运行"""
        return self.thread and self.thread.is_alive()