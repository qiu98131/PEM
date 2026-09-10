' =========================================================================================
' 模块名称: PLM_Checkin_Macro.swp (SolidWorks PLM 一键自动检入宏)
' 适用系统: 制造管理系统 (PLM+ERP+MES)
' 功能说明: 
'   1. 自动抓取当前活动的 SolidWorks 零件 (.sldprt) 或装配体 (.sldasm)
'   2. 自动保存当前图纸
'   3. 自动以二进制格式导出同名轻量化 3D 伴生模型 (.stl)
'   4. 自动调用后台 checkin.bat 完成 PLM 云端图文档创建、上传与检入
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
        MsgBox "当前模型为未命名文档，请先保存到本地磁盘后再执行检入！", vbExclamation, "PLM 检入提示"
        Exit Sub
    End If
    
    ' 3. 自动保存当前最新修改
    swModel.Save3 1, errors, warnings
    
    ' 4. 计算同名伴生 STL 路径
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
    ' 默认脚本路径 (如果调整了 PLM 仓库位置，请修改下方路径)
    batPath = "C:\Users\Bincoo\Desktop\PLM\backend\scripts\cad_addons\solidworks\checkin.bat"
    
    If Dir(batPath) = "" Then
        MsgBox "未能找到检入脚本文件：" & vbCrLf & batPath & vbCrLf & vbCrLf & "请确认路径是否存在！", vbCritical, "PLM 检入错误"
        Exit Sub
    End If
    
    ' 启动批处理脚本进行静默上传
    Set shellObj = CreateObject("WScript.Shell")
    shellObj.Run Chr(34) & batPath & Chr(34) & " " & Chr(34) & docPath & Chr(34), 1, False
    Set shellObj = Nothing

End Sub
