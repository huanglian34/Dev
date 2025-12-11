#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用Nuitka打包Flet应用程序
"""

import os
import sys
import subprocess
import argparse

def build_with_nuitka():
    """使用Nuitka打包Flet应用"""
    print("使用Nuitka打包Flet应用程序...")
    
    # 检查Nuitka是否已安装
    try:
        import nuitka
    except ImportError:
        print("正在安装Nuitka...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "nuitka"])
    
    # 构建命令
    cmd = [
        sys.executable, "-m", "nuitka",
        "--standalone",  # 独立模式
        "--onefile",     # 单文件
        "--enable-plugin=tk-inter",  # 启用tk-inter插件
        "--windows-console-mode=disable",  # Windows下禁用控制台
        "--output-dir=dist",
        "--include-data-dir=ui=ui",
        "--include-data-dir=utils=utils",

        "--include-package=sqlite3",
        "--include-package=asyncio",
        "--include-package=socket",
        "--include-package=threading",
        "--include-package=webbrowser",
        "--include-package=argparse",
        "--include-package=subprocess",
        "--include-package=logging",
        "--include-package=inspect",  # 修复ModuleNotFoundError错误
        "--include-package=collections",
        "--include-package=urllib",
        "--include-package=urllib.parse",
        "--include-package=urllib.request",
        "--include-package=urllib.error",
        "--include-package=urllib.response",
        "--include-package=http",
        "--include-package=email",
        "--include-package=difflib",  # 修复ModuleNotFoundError错误
        "--include-package=xml",
        "--include-package=pydoc",
        "--include-package=doctest",
        "--include-package=tkinter",
        "--include-package=unittest",
        "--lto=yes",  # 链接时优化
        "--remove-output",  # 构建后删除中间文件
        "main.py"
    ]
    
    # 如果图标文件存在，则添加图标参数
    icon_path = "assets/app_icon.ico"
    if os.path.exists(icon_path):
        cmd.insert(6, f"--windows-icon-from-ico={icon_path}")
    
    print("执行Nuitka打包命令:")
    print(" ".join(cmd))
    
    try:
        subprocess.check_call(cmd)
        print("\nNuitka打包完成!")
        print("可执行文件位于: dist/main.exe")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\nNuitka打包失败: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="使用Nuitka打包Flet应用程序")
    parser.add_argument("--install-deps", action="store_true",
                        help="安装Nuitka依赖")
    
    args = parser.parse_args()
    
    if args.install_deps:
        print("安装Nuitka...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "nuitka"])
    
    return build_with_nuitka()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)