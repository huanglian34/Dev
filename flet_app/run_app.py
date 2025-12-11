#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
运行Flet应用程序的脚本
自动检查和安装依赖，然后运行主程序
"""

import os
import sys
import subprocess
import importlib.util

def check_and_install_dependencies():
    """检查并安装必要的依赖"""
    print("检查依赖...")
    
    # 读取requirements.txt文件
    requirements_file = "requirements.txt"
    if not os.path.exists(requirements_file):
        print(f"警告: {requirements_file} 文件不存在")
        return False
    
    # 读取所需的包
    required_packages = []
    with open(requirements_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                required_packages.append(line)
    
    # 检查每个包是否已安装
    missing_packages = []
    for package in required_packages:
        # 处理带版本号的包名，只取包名部分
        package_name = package.split('==')[0].split('>=')[0].split('<=')[0].split('>')[0].split('<')[0]
        
        # 特殊处理flet包
        if package_name == "flet":
            package_name = "flet"
        elif package_name == "flet-core":
            package_name = "flet_core"
        
        if not is_package_installed(package_name):
            missing_packages.append(package)
            print(f"缺失依赖包: {package}")
    
    # 安装缺失的包
    if missing_packages:
        print(f"安装 {len(missing_packages)} 个缺失的依赖包...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install"] + missing_packages)
            print("依赖安装完成")
        except subprocess.CalledProcessError as e:
            print(f"依赖安装失败: {e}")
            return False
    else:
        print("所有依赖已安装")
    
    return True

def is_package_installed(package_name):
    """检查包是否已安装"""
    try:
        # 特殊处理一些包名
        if package_name == "flet_core":
            import flet.core
            return True
        elif package_name == "flet_web":
            import flet_web
            return True
        elif package_name == "pymodbus":
            import pymodbus
            return True
        elif package_name == "openpyxl":
            import openpyxl
            return True
        else:
            spec = importlib.util.find_spec(package_name)
            return spec is not None
    except ImportError:
        return False

def run_main_application():
    """运行主应用程序"""
    print("启动应用程序...")
    
    try:
        # 导入并运行main.py
        import main
        print("应用程序已启动")
        return True
    except Exception as e:
        print(f"运行应用程序时出错: {e}")
        return False

def main():
    """主函数"""
    print("Flet应用程序启动脚本")
    print("=" * 30)
    
    # 检查并安装依赖
    if not check_and_install_dependencies():
        print("依赖检查失败，无法启动应用程序")
        return False
    
    # 运行主应用程序
    if not run_main_application():
        print("应用程序启动失败")
        return False
    
    print("应用程序正常退出")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)