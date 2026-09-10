# SolidWorks PLM 一键自动检入宏与工具配置指南

> **版本**：V1.0  
> **适用系统**：制造管理系统 (PLM+ERP+MES)  
> **归属模块**：二期 PLM 研发管理 / CAD 客户端集成  
> **存放目录**：ackend/scripts/cad_addons/solidworks/

---

## 1. 套件概览与目录结构

本套件专为 SolidWorks 2019~2023+ 设计工程师打造，实现**在 SolidWorks 绘图界面内一键点击按钮，后台自动保存、自动导出轻量化 3D 伴生模型（STL）、自动登录 PLM 系统并完成云端图文档入库或版本改版检入**。

`
backend/scripts/cad_addons/solidworks/
├── Checkin.md                         # 本说明文档
├── config.ini                         # PLM 服务器网络地址与登录凭证配置
├── checkin.bat                        # Windows 批处理调用入口
├── PLM_Checkin_Macro.vba              # SolidWorks 原生 VBA 宏源码
└── solidworks_checkin_companion.py    # 后台自动化核心程序 (COM 交互 / 导出 / 上传 / 检入)
`

---

## 2. 配置文件说明 (config.ini)

文件路径：ackend/scripts/cad_addons/solidworks/config.ini

`ini
[PLM]
# PLM 后端服务地址：
# 1. 本机开发环境：http://localhost:8000
# 2. 局域网跨电脑使用：填 PLM 主机实际 IP (如 http://100.92.77.109:8000)
server_url = http://localhost:8000

# 检入操作员账号与密码 (需具备 plm:doc:create 或 plm:doc:edit 权限)
username = admin
password = admin123
`

> 💡 **提示**：若在车间或设计部其它电脑上使用，只需将 server_url 改为部署了 PLM 后端的主机 IP 即可。

---

## 3. 核心批处理 (checkin.bat)

文件路径：ackend/scripts/cad_addons/solidworks/checkin.bat

`at
@echo off
setlocal
chcp 65001 >nul
title PLM SolidWorks 一键检入工具

echo ========================================================
echo       PLM 制造管理系统 - SolidWorks 自动检入启动中...
echo ========================================================

set SCRIPT_DIR=%~dp0
set TARGET_FILE=%~1

:: 优先检测系统内置 Python 虚拟环境
if exist "%SCRIPT_DIR%..\..\..\venv\Scripts\python.exe" (
    set PYTHON_EXE=%SCRIPT_DIR%..\..\..\venv\Scripts\python.exe
) else (
    set PYTHON_EXE=python
)

if "%TARGET_FILE%"=="" (
    echo [提示] 未指定图纸路径，正在连接 SolidWorks 当前活动图纸...
    "%PYTHON_EXE%" "%SCRIPT_DIR%solidworks_checkin_companion.py"
) else (
    echo [提示] 正在处理指定图纸: %TARGET_FILE%
    "%PYTHON_EXE%" "%SCRIPT_DIR%solidworks_checkin_companion.py" --file "%TARGET_FILE%"
)

if errorlevel 1 (
    echo.
    echo ========================================================
    echo [错误] 检入过程出现异常，请检查上方日志。
    echo ========================================================
    pause
) else (
    echo.
    echo [成功] 检入操作已执行完成。
)
`

---

## 4. SolidWorks VBA 宏源代码 (PLM_Checkin.swp)

`ba
' =========================================================================================
' 模块名称: PLM_Checkin.swp (SolidWorks PLM 一键自动检入宏)
' 功能说明: 
'   1. 自动抓取当前活动的 SolidWorks 零件 (.sldprt) 或装配体 (.sldasm)
'   2. 自动保存当前图纸
'   3. 自动以二进制格式导出同名轻量化 3D 伴生模型 (.stl)
'   4. 自动调用后台 checkin.bat 完成 PLM 云端图文档自动建档、上传与检入
' =========================================================================================

Dim swApp As Object
Dim swModel As Object
Dim docPath As String
Dim stlPath As String
Dim extPos As Long
Dim shellObj As Object
Dim batPath As String
Dim errors As Long
Dim warnings As Long

Sub main()
    Set swApp = Application.SldWorks
    Set swModel = swApp.ActiveDoc
    
    ' 1. 检查是否有打开的模型
    If swModel Is Nothing Then
        MsgBox "当前没有打开任何 SolidWorks 模型，请先打开零件或装配体！", vbExclamation, "PLM 检入提示"
        Exit Sub
    End If
    
    ' 2. 检查当前模型是否已保存到本地磁盘
    docPath = swModel.GetPathName
    If docPath = "" Then
        MsgBox "当前模型尚未保存在本地磁盘，请先保存图纸后再执行检入！", vbExclamation, "PLM 检入提示"
        Exit Sub
    End If
    
    ' 3. 自动保存当前最新修改
    swModel.Save3 1, errors, warnings
    
    ' 4. 计算同名伴生 STL 路径 (与主文件同目录、同名称)
    extPos = InStrRev(docPath, ".")
    If extPos > 0 Then
        stlPath = Left(docPath, extPos - 1) & ".stl"
    Else
        stlPath = docPath & ".stl"
    End If
    
    ' 5. 设置导出选项为二进制 STL (swSTLBinaryFormat = 10) 并导出
    swApp.SetUserPreferenceToggle 10, True
    swModel.Extension.SaveAs stlPath, 0, 0, Nothing, errors, warnings
    
    ' 6. 调用本地 checkin.bat 自动检入入库
    ' 提示：请核对 checkin.bat 所在绝对路径
    batPath = "C:\Users\Bincoo\Desktop\PLM\backend\scripts\cad_addons\solidworks\checkin.bat"
    
    If Dir(batPath) = "" Then
        MsgBox "未能找到检入脚本文件：" & vbCrLf & batPath & vbCrLf & vbCrLf & "请确认路径是否存在！", vbCritical, "PLM 检入错误"
        Exit Sub
    End If
    
    ' 启动批处理脚本进行自动上传
    Set shellObj = CreateObject("WScript.Shell")
    shellObj.Run Chr(34) & batPath & Chr(34) & " " & Chr(34) & docPath & Chr(34), 1, False
    Set shellObj = Nothing

End Sub
`

---

## 5. 快速部署操作步骤（仅需 1 分钟）

### 5.1 步骤 1：新建宏文件
1. 打开 SolidWorks 2023 主界面；
2. 点击顶部菜单栏：**【工具】 (Tools) ➔ 【宏】 (Macro) ➔ 【新建...】 (New...)**；
3. 将宏文件命名保存为 **PLM_Checkin.swp**（建议保存在易于管理的目录，如 ackend/scripts/cad_addons/solidworks/PLM_Checkin.swp 或 D:\PLM_Tools\）；
4. 保存后 SolidWorks 会自动弹出 VBA 代码编辑视窗。

### 5.2 步骤 2：贴入代码并保存
1. 将编辑器窗口内默认生成的几行代码**全选清空**；
2. 将上方 **第 4 节中的完整 VBA 代码** 复制并粘贴进去；
3. 核对代码第 48 行中的 atPath 路径，确保其指向本地实际的 checkin.bat 路径；
4. 按下 **Ctrl + S** 保存宏，然后点击右上角【X】关闭 VBA 编辑器。

### 5.3 步骤 3：在 SolidWorks 工具栏添加常驻【一键检入 PLM】按钮
1. 在 SolidWorks 顶部任意工具栏的空白处**点击鼠标右键**，选择 **【自定义】 (Customize)**；
2. 在弹出窗口中，切换到 **【命令】 (Commands)** 选项卡；
3. 在左侧类别列表中点击选中 **【宏】 (Macro)**；
4. 在右侧按钮列表中，找到 **“新建宏按钮”**（黄色齿轮小图标），**按住鼠标左键不放，把它拖拽到 SolidWorks 顶部工具栏（或命令管理器）** 上松开；
5. 此时会立即弹出“自定义宏按钮”设置窗口：
   - **宏 (Macro)**：点击右侧【...】浏览并选中刚才保存的 PLM_Checkin.swp；
   - **方法 (Method)**：保持默认的 main；
   - **工具提示文本 (Tooltip)**：输入 **一键检入 PLM**；
   - **外观图标**：可选择内置图标或直接默认；
6. 点击【确定】保存。此时 SolidWorks 顶部工具栏就会常驻一个专属的 **[一键检入 PLM]** 按钮！

---

## 6. 使用流程与效果体验

1. **日常绘图**：工程师在 SolidWorks 中完成零件（.sldprt）或装配体（.sldasm）设计并保存；
2. **一键检入**：直接点击顶部工具栏的 **【一键检入 PLM】** 按钮；
3. **后台全自动运行**：
   - SolidWorks 自动保存最新修改；
   - 自动在本地同目录静默导出同名二进制 .stl 伴生模型；
   - 后台自动登录 PLM 系统并成对上传 CAD 实体源文件与 STL 伴生模型；
   - 智能识别图纸状态：
     - 若为系统未登记的新图纸：自动创建图纸主档并首发入库（Rev A）；
     - 若为已有图纸：自动执行检入改版并解除独占锁定；
4. **弹窗确认**：屏幕会弹出 Windows 原生确认窗口：
   > **【首发入库检入成功】**  
   > 图纸编码：JT75.1-1  
   > 初始版次：Rev A  
   > 伴生模型：已关联 3D STL
5. **在线查图**：浏览器打开 PLM 系统 **【图文档管理】**，该图纸已就绪，点击绿色 **【3D 视界】** 按钮即可免 CAD 实时在线 360° 旋转、等轴测切转与动态剖切查图！

---

## 7. 常见问题排查

1. **点击按钮提示“未能找到检入脚本文件”**：
   - 原因：宏代码中 atPath 路径不正确。
   - 解决：打开 SolidWorks 菜单【工具】➔【宏】➔【编辑】，打开 PLM_Checkin.swp，核对第 48 行 atPath 是否与 checkin.bat 的真实绝对路径一致。
2. **提示“无法登录 PLM 服务器”**：
   - 原因：PLM 后端服务未启动，或 config.ini 中的地址/账号不正确。
   - 解决：确认 PLM 后端服务（8000 端口）已启动，检查 config.ini 中的 server_url 与账号密码。
3. **未生成伴生 STL 模型**：
   - 原因：图样中未包含实体几何（如纯空白图档）。
   - 解决：确认图样在 SolidWorks 中能够正常三维造型。