# SolidWorks CAD 集成与轻量化伴生检入操作指南

> 版本：V1.0 ｜ 适用系统：制造管理系统 (PLM+ERP+MES) ｜ 维护人：PLM 研发项目组

---

## 1. 业务背景与架构原理

在现代制造企业研发流程中，SolidWorks 设计的零件（`.sldprt`）与装配体（`.sldasm`）属于封闭的 B-Rep 实体内核。为解决生产车间装配指导、质量检验在线审图需求，并防止核心 CAD 源文件外泄，系统采用 **“CAD 端检入伴生轻量化 (Option 1)”** 架构：

```
+--------------------------------------------------------------------+
|                       SolidWorks 设计工作站                          |
|                                                                    |
|   1. 工程师绘制 3D 模型 (.sldprt / .sldasm)                          |
|   2. 一键点击 [PLM 检入] 按钮                                       |
|      -> 自动提取装配树与零件属性                                      |
|      -> 自动在本地导出同名轻量化 3D 文件 (.glb)                        |
|      -> 计算两文件 SHA256 哈希值                                    |
|      -> 调用 PLM RESTful API 提交双文件                             |
+---------------------------------+----------------------------------+
                                  |
                                  v
+--------------------------------------------------------------------+
|                         PLM 服务端与存储底座                         |
|                                                                    |
|   mm_plm_document_revision                                         |
|   - file_path:           原始图纸物理文件 (仅研发授权人员可检出/下载)    |
|   - companion_3d_url:    伴生 .glb 轻量化模型 (供全厂在线 3D 查看)     |
+---------------------------------+----------------------------------+
                                  |
                                  v
+--------------------------------------------------------------------+
|                   Web 浏览器端 (Three.js 3D 渲染引擎)               |
|                                                                    |
|   - 360° 空间轨道自由旋转/平移/缩放                                  |
|   - 零部件装配结构树展开与双向聚焦高亮                                 |
|   - 在线装配爆炸图动态滑动拆解                                        |
|   - X/Y/Z 三轴动态截面剖切透视                                       |
|   - 实体 / 线框 / 半透明 渲染模式切换                                 |
+--------------------------------------------------------------------+
```

---

## 2. SolidWorks 导出轻量化 GLB 的两种方式

### 方式 A：SolidWorks 原生 XR Exporter（推荐，2019 及以上版本）
1. SolidWorks 2019+ 原生内置了 **Extended Reality (XR) Exporter** 功能；
2. 打开需要检入的零件或装配体；
3. 点击菜单【文件】➔【另存为】，在保存类型下拉列表中选择 **“Extended Reality (*.glb)”**；
4. 导出的 `.glb` 文件将完整包含材质颜色、模型装配分层树与零部件名称。

### 方式 B：SolidWorks 自动化宏与 Python 脚本（一键自动化）
系统在 `backend/scripts/cad_addons/solidworks/` 目录下提供了现成的自动化脚本：
- `solidworks_checkin_companion.py`：可通过 Windows COM 自动化无感连接当前运行的 SolidWorks 实例，自动完成：
  1. 抓取当前活动窗口的装配体/零件；
  2. 自动调用导出 `.glb`；
  3. 提取装配子件层级树并匹配物料编码；
  4. 自动调用 PLM 检入接口：`POST /api/v1/documents/cad/check-in`。

---

## 3. PLM 接口契约说明

### 3.1 伴生检入接口
- **URL**：`POST /api/v1/documents/cad/check-in`
- **请求体 (JSON)**：
  ```json
  {
    "doc_code": "DOC-PUMP-70MPA",
    "file_name": "70MPa_UltraHigh_Pump.sldasm",
    "file_path": "/uploads/documents/20260904_70MPa_UltraHigh_Pump.sldasm",
    "companion_3d_url": "/uploads/documents/20260904_70MPa_UltraHigh_Pump.glb",
    "file_size": 18450200,
    "file_ext": ".sldasm",
    "cad_software": "SOLIDWORKS",
    "notes": "SolidWorks 2024 一键检入，伴生生成轻量化 GLB 模型"
  }
  ```

### 3.2 独立补传/更新伴生 3D 模型接口
- **URL**：`POST /api/v1/documents/{doc_id}/revisions/{rev_id}/companion-3d`
- **参数**：上传 `.glb` / `.gltf` 二进制文件。

---

## 4. 常见问题与注意事项

1. **图纸解密要求**：企业若安装有防泄密加密软件（如绿盾、IP-guard），本地导出的 `.glb` 或上传的原图需处于解密授权环境，以防数据流损坏。
2. **装配体缺失子件**：检入装配体（`.sldasm`）前，请确保所有子零件（`.sldprt`）在本地未发生路径丢失（在 SolidWorks 设计树中无黄色警告感叹号）。
