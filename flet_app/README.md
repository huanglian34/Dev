# Flet应用程序打包指南

## 运行方式

### 方法一：使用运行脚本（推荐）
双击 `run_app.bat` 文件，或在命令行中运行:
```bash
python run_app.py
```

该脚本会自动检查并安装缺失的依赖，然后运行应用程序。

### 方法二：手动安装依赖
1. 安装依赖:
   ```bash
   pip install -r requirements.txt
   ```

2. 运行应用程序:
   ```bash
   python main.py
   ```

## 打包工具选择

本项目提供了多种方式来将Flet应用程序打包为独立的可执行文件。

### PyInstaller (推荐)
- 成熟稳定，社区支持好
- 对Flet框架支持较好
- 打包速度较快
- 适合大多数应用场景

### Nuitka
- 编译为真正的机器码，性能更好
- 更好的代码保护
- 打包时间较长
- 适合对性能有较高要求的场景

## 使用方法

### 方法1: 使用图形界面脚本 (Windows)
双击运行 `build.bat`，按照提示选择打包方式。

### 方法2: 使用Python脚本
```bash
# 使用PyInstaller打包
python build_exe.py --tool pyinstaller [--onefile] [--noconsole]

# 使用Nuitka打包
python build_exe.py --tool nuitka [--onefile] [--standalone]
```

### 方法3: 直接使用打包工具
```bash
# PyInstaller
python -m PyInstaller flet_app.spec

# 或者
python -m PyInstaller --onefile --noconsole --name "津工电子上位机监控系统" main.py

# Nuitka
python build_nuitka.py
```

## 参数说明

### PyInstaller选项
- `--onefile`: 打包为单个可执行文件
- `--noconsole`: 隐藏控制台窗口(Windows)
- `--optimize 2`: 最高级别的优化

### Nuitka选项
- `--standalone`: 独立模式，包含所有依赖
- `--onefile`: 打包为单个可执行文件
- `--lto=yes`: 启用链接时优化

## 输出文件
打包完成后，可执行文件将位于 `dist` 目录中。

## 版本控制
项目包含 `.gitignore` 文件，用于排除不需要纳入版本控制的文件：
- 编译生成的文件（`__pycache__`, `*.pyc`等）
- 打包生成的目录（`build/`, `dist/`）
- 依赖锁文件和环境文件
- IDE特定文件
- 操作系统生成的文件

## 注意事项
1. 首次打包时会自动安装所需依赖
2. 打包过程可能需要几分钟时间
3. 生成的可执行文件可以直接在没有Python环境的机器上运行
4. 如果遇到问题，可以先运行 `build.bat` 选择选项5清理后再重新打包

## 常见问题

### ModuleNotFoundError: No module named 'inspect'
这是由于PyInstaller在打包时错误地排除了`inspect`模块。已通过更新配置文件修复此问题。

### ModuleNotFoundError: No module named 'urllib'
这是由于PyInstaller在打包时没有正确包含`urllib`模块及其子模块。已通过更新配置文件修复此问题。

### ModuleNotFoundError: No module named 'difflib'
这是由于PyInstaller在打包时错误地排除了`difflib`模块。已通过更新配置文件修复此问题。

### ModuleNotFoundError: No module named 'argparse'
这是由于PyInstaller在打包时错误地排除了`argparse`模块。已通过更新配置文件修复此问题。

### ModuleNotFoundError: No module named 'email'
这是由于PyInstaller在打包时错误地排除了`email`模块。已通过更新配置文件修复此问题。

### 打包后程序闪退
尝试使用`--debug=all`参数重新打包，查看详细错误信息。