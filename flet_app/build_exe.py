#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flet/PySide6 应用程序打包脚本
支持 PyInstaller 和 Nuitka 两种打包方式
"""

import os
import sys
import argparse
import subprocess
import shutil
from pathlib import Path

# 项目配置
PROJECT_NAME = "津工电子上位机监控系统"
MAIN_SCRIPT = "main.py"
OUTPUT_DIR = "dist"
BUILD_DIR = "build"

def check_dependencies():
    """检查必要的依赖"""
    print("检查依赖...")
    
    # 检查Python版本
    if sys.version_info < (3, 8):
        print("警告: 建议使用Python 3.8或更高版本")
    
    return True

def install_pyinstaller():
    """安装PyInstaller"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("PyInstaller安装成功")
        return True
    except subprocess.CalledProcessError:
        print("PyInstaller安装失败")
        return False

def install_nuitka():
    """安装Nuitka"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "nuitka"])
        print("Nuitka安装成功")
        return True
    except subprocess.CalledProcessError:
        print("Nuitka安装失败")
        return False

def build_with_pyinstaller(one_file=False, no_console=False, optimize=2):
    """使用PyInstaller打包"""
    print("使用PyInstaller打包...")
    
    # 检查PyInstaller是否已安装
    try:
        import PyInstaller
    except ImportError:
        print("PyInstaller未安装，正在安装...")
        if not install_pyinstaller():
            return False
    
    # 构建命令
    cmd = [sys.executable, "-m", "PyInstaller", MAIN_SCRIPT]
    
    # 添加选项
    cmd.extend(["--name", PROJECT_NAME])
    cmd.extend(["--distpath", OUTPUT_DIR])
    cmd.extend(["--workpath", BUILD_DIR])
    cmd.extend(["--specpath", BUILD_DIR])
    
    if one_file:
        cmd.append("--onefile")
    else:
        cmd.append("--onedir")
    
    if no_console:
        cmd.append("--noconsole")
    
    # 优化级别
    cmd.extend(["--optimize", str(optimize)])
    
    # 隐藏导入
    hidden_imports = [
        "flet",
        "sqlite3",
        "asyncio",
        "socket",
        "threading",
        "inspect",  # 修复ModuleNotFoundError错误
        "collections",
        "urllib",
        "urllib.parse",
        "urllib.request",
        "urllib.error",
        "urllib.response",
        "http",
        "email",
        "difflib",  # 修复ModuleNotFoundError错误
        "argparse",  # 修复ModuleNotFoundError错误
        "xml",
        "pydoc",
        "doctest",
        "tkinter",
        "unittest"
    ]
    
    for imp in hidden_imports:
        cmd.extend(["--hidden-import", imp])
    
    # 添加数据文件
    if os.path.exists("assets"):
        cmd.extend(["--add-data", "assets;assets"])
    
    if os.path.exists("utils"):
        cmd.extend(["--add-data", "utils;utils"])
    
    # 添加UI文件
    if os.path.exists("ui"):
        cmd.extend(["--add-data", "ui;ui"])
    
    print(f"执行命令: {' '.join(cmd)}")
    
    try:
        subprocess.check_call(cmd)
        print("PyInstaller打包完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"PyInstaller打包失败: {e}")
        return False

def build_with_nuitka(one_file=False, standalone=True, enable_plugins=None):
    """使用Nuitka打包"""
    print("使用Nuitka打包...")
    
    # 检查Nuitka是否已安装
    try:
        import nuitka
    except ImportError:
        print("Nuitka未安装，正在安装...")
        if not install_nuitka():
            return False
    
    # 构建命令
    cmd = [sys.executable, "-m", "nuitka", MAIN_SCRIPT]
    
    # 添加选项
    cmd.extend(["--output-dir", OUTPUT_DIR])
    
    if one_file:
        cmd.append("--onefile")
    
    if standalone:
        cmd.append("--standalone")
    
    # 启用插件
    if enable_plugins:
        for plugin in enable_plugins:
            cmd.extend(["--enable-plugin", plugin])
    
    # 优化选项
    cmd.append("--lto=yes")  # 链接时优化
    cmd.append("--remove-output")  # 构建后删除中间文件
    
    # 包含数据文件
    if os.path.exists("assets"):
        cmd.extend(["--include-data-dir=assets=assets"])
    
    if os.path.exists("utils"):
        cmd.extend(["--include-data-dir=utils=utils"])
    
    if os.path.exists("ui"):
        cmd.extend(["--include-data-dir=ui=ui"])
    
    print(f"执行命令: {' '.join(cmd)}")
    
    try:
        subprocess.check_call(cmd)
        print("Nuitka打包完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Nuitka打包失败: {e}")
        return False

def clean_build():
    """清理构建文件"""
    print("清理构建文件...")
    
    if os.path.exists(BUILD_DIR):
        shutil.rmtree(BUILD_DIR)
        print(f"已删除 {BUILD_DIR} 目录")
    
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
        print(f"已删除 {OUTPUT_DIR} 目录")

def main():
    parser = argparse.ArgumentParser(description="Flet/PySide6应用程序打包脚本")
    parser.add_argument("--tool", choices=["pyinstaller", "nuitka"], default="pyinstaller",
                        help="选择打包工具 (默认: pyinstaller)")
    parser.add_argument("--onefile", action="store_true",
                        help="打包为单个可执行文件")
    parser.add_argument("--noconsole", action="store_true",
                        help="隐藏控制台窗口 (仅Windows)")
    parser.add_argument("--optimize", type=int, choices=[0, 1, 2], default=2,
                        help="优化级别 0-2 (默认: 2)")
    parser.add_argument("--standalone", action="store_true",
                        help="Nuitka独立模式")
    parser.add_argument("--plugins", nargs="*", default=[],
                        help="启用的Nuitka插件")
    parser.add_argument("--clean", action="store_true",
                        help="清理之前的构建文件")
    
    args = parser.parse_args()
    
    # 检查依赖
    if not check_dependencies():
        return False
    
    # 清理
    if args.clean:
        clean_build()
    
    # 确保输出目录存在
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)
    
    # 执行打包
    if args.tool == "pyinstaller":
        success = build_with_pyinstaller(
            one_file=args.onefile,
            no_console=args.noconsole,
            optimize=args.optimize
        )
    else:  # nuitka
        success = build_with_nuitka(
            one_file=args.onefile,
            standalone=args.standalone,
            enable_plugins=args.plugins
        )
    
    if success:
        print(f"\n打包成功! 可执行文件位于: {os.path.abspath(OUTPUT_DIR)}")
        return True
    else:
        print("\n打包失败!")
        return False

if __name__ == "__main__":
    sys.exit(0 if main() else 1)