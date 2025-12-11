#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的应用程序启动脚本
直接运行main.py文件
"""

import sys
import os

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    # 导入并运行主应用程序
    from main import main as app_main
    import flet as ft
    
    if __name__ == "__main__":
        # 运行Flet应用程序
        ft.app(target=app_main)
        
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保已安装所有依赖包:")
    print("pip install -r requirements.txt")
    sys.exit(1)
except Exception as e:
    print(f"运行应用程序时出错: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)