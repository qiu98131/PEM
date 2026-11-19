#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SolidWorks PLM 伴生轻量化 (STL/GLB) 一键自动检入工具
功能：
1. 自动连接本地正在运行的 SolidWorks 实例，提取活动模型及图号；
2. 自动调用 SolidWorks 导出同名二进制 STL 伴生模型；
3. 登录 PLM 系统并上传 CAD 实体源文件与 STL 伴生预览文件；
4. 自动识别图纸是否已入库：
   - 若已入库：执行 cad/check-in 解除锁定并更新伴生模型与版本信息；
   - 若为新图：自动调用 POST /documents 创建图纸主档并完成 Rev A 首发入库；
5. 检入成功后弹出 Windows 提示气泡与消息框。
"""

import argparse
import configparser
import ctypes
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Dict, Optional


def show_message(title: str, text: str, is_error: bool = False):
    """弹出 Windows 原生消息弹窗 (支持静默模式)"""
    print(f"\n========================================\n[{title}]\n{text}\n========================================\n")
    if os.environ.get("PLM_SILENT") == "1":
        return
    try:
        icon = 0x10 if is_error else 0x40  # 0x10: MB_ICONERROR, 0x40: MB_ICONINFORMATION
        ctypes.windll.user32.MessageBoxW(0, text, title, icon)
    except Exception:
        pass


def calculate_sha256(filepath: str) -> str:
    """计算文件 SHA-256 哈希值"""
    if not os.path.exists(filepath):
        return ""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


class SolidWorksConnector:
    """SolidWorks COM 自动化连接器"""

    def __init__(self):
        self.sw_app = None
        self.is_connected = False
        try:
            import win32com.client
            self.sw_app = win32com.client.Dispatch("SldWorks.Application")
            self.is_connected = True
            print(">>> [SolidWorks] 成功连接至当前运行的 SolidWorks 实例。")
        except Exception as e:
            print(f">>> [SolidWorks] 未能通过 COM 连接 SolidWorks ({e})。")

    def get_active_model_info(self) -> Optional[Dict[str, Any]]:
        """获取当前活动文档信息"""
        if not self.is_connected or not self.sw_app:
            return None

        try:
            model = self.sw_app.IActiveDoc2
            if not model:
                print(">>> [SolidWorks] 当前无打开的活动文档！")
                return None

            path_name = model.GetPathName
            title = model.GetTitle
            doc_type = model.GetType  # 1: Part, 2: Assembly, 3: Drawing

            type_str = "PART" if doc_type == 1 else ("ASSEMBLY" if doc_type == 2 else "DRAWING")
            return {
                "title": title,
                "path": path_name,
                "type": type_str,
                "doc_type_code": doc_type
            }
        except Exception as e:
            print(f">>> [SolidWorks] 读取活动文档异常: {e}")
            return None

    def export_companion_stl(self, output_path: str) -> bool:
        """导出当前活动模型为二进制 STL 轻量化模型"""
        if not self.is_connected or not self.sw_app:
            return False

        try:
            model = self.sw_app.IActiveDoc2
            if not model:
                return False

            # 设置输出为二进制 STL 格式 (swSTLBinaryFormat = 10)
            try:
                self.sw_app.SetUserPreferenceToggle(10, True)
            except Exception:
                pass

            res = model.Extension.SaveAs(output_path, 0, 0, None, 0, 0)
            print(f">>> [SolidWorks] 伴生 STL 模型导出完成: {output_path}")
            return bool(res)
        except Exception as e:
            print(f">>> [SolidWorks] 导出 STL 异常: {e}")
            return False


class PLMClient:
    """PLM 检入客户端"""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip("/")
        self.token = None

    def login(self, username: str = "admin", password: str = "admin123") -> bool:
        """通过账号密码登录获取 JWT Token"""
        url = f"{self.base_url}/api/v1/auth/login"
        payload = json.dumps({"username": username, "password": password}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")

        try:
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.token = data.get("access_token")
                print(f">>> [PLM Auth] 登录成功，已取得访问凭证 (用户: {username})")
                return True
        except Exception as e:
            print(f">>> [PLM Auth Error] 登录失败: {e}")
            return False

    def upload_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """上传物理文件到 PLM 系统"""
        if not os.path.exists(file_path):
            print(f">>> [PLM Upload] 文件不存在: {file_path}")
            return None

        boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
        filename = os.path.basename(file_path)
        with open(file_path, "rb") as f:
            file_bytes = f.read()

        headers = {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": "SolidWorks-PLM-Checkin-Addon/1.0"
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n"
        ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

        req = urllib.request.Request(
            f"{self.base_url}/api/v1/documents/upload",
            data=body,
            headers=headers,
            method="POST"
        )
        try:
            with urllib.request.urlopen(req) as resp:
                res_data = json.loads(resp.read().decode("utf-8"))
                if res_data.get("code") in (0, 200):
                    return res_data.get("data")
                print(f">>> [PLM Upload Fail] {res_data.get('msg')}")
                return None
        except Exception as e:
            print(f">>> [PLM Upload Error] {e}")
            return None

    def find_document(self, doc_code: str) -> Optional[Dict[str, Any]]:
        """检查指定图档是否已在系统存在"""
        url = f"{self.base_url}/api/v1/documents?keyword={urllib.parse.quote(doc_code)}&size=5"
        headers = {"User-Agent": "SolidWorks-PLM-Checkin-Addon/1.0"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                items = data.get("data", {}).get("items", [])
                for item in items:
                    if item.get("doc_code", "").upper() == doc_code.upper():
                        return item
                return None
        except Exception:
            return None

    def create_document(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """创建全新图纸主档"""
        url = f"{self.base_url}/api/v1/documents"
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "SolidWorks-PLM-Checkin-Addon/1.0"
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return {"code": e.code, "msg": e.read().decode("utf-8")}
        except Exception as e:
            return {"code": -1, "msg": str(e)}

    def check_in(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """对已入库图纸执行检入"""
        url = f"{self.base_url}/api/v1/documents/cad/check-in"
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "SolidWorks-PLM-Checkin-Addon/1.0"
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return {"code": e.code, "msg": e.read().decode("utf-8")}
        except Exception as e:
            return {"code": -1, "msg": str(e)}


def load_config() -> configparser.ConfigParser:
    """读取配置文件"""
    cfg = configparser.ConfigParser()
    cfg_file = os.path.join(os.path.dirname(__file__), "config.ini")
    if os.path.exists(cfg_file):
        cfg.read(cfg_file, encoding="utf-8-sig")
    else:
        cfg["PLM"] = {
            "server_url": "http://localhost:8000",
            "username": "admin",
            "password": "admin123"
        }
        with open(cfg_file, "w", encoding="utf-8") as f:
            cfg.write(f)
    return cfg


def main():
    parser = argparse.ArgumentParser(description="SolidWorks PLM Auto Check-in Tool")
    parser.add_argument("--file", default=None, help="目标 CAD 图纸物理路径")
    parser.add_argument("--host", default=None, help="PLM 服务器地址")
    args = parser.parse_args()

    cfg = load_config()
    server_url = args.host or cfg.get("PLM", "server_url", fallback="http://localhost:8000")
    username = cfg.get("PLM", "username", fallback="admin")
    password = cfg.get("PLM", "password", fallback="admin123")

    cad_file_path = args.file
    sw_connector = None

    # 1. 如果未传文件参数，尝试从运行中的 SolidWorks 实例获取
    if not cad_file_path or not os.path.exists(cad_file_path):
        sw_connector = SolidWorksConnector()
        info = sw_connector.get_active_model_info()
        if not info or not info.get("path"):
            msg = "未检测到当前打开的 SolidWorks 图纸！请先在 SolidWorks 中打开零件或装配体。"
            print(f">>> {msg}")
            show_message("PLM 检入失败", msg, is_error=True)
            sys.exit(1)
        cad_file_path = info["path"]

    raw_dir = os.path.dirname(cad_file_path)
    base_name, raw_ext = os.path.splitext(os.path.basename(cad_file_path))
    doc_code = base_name.upper().strip()
    companion_stl_path = os.path.join(raw_dir, f"{base_name}.stl")

    print("==================================================")
    print("      PLM 制造管理系统 - SolidWorks 自动检入")
    print("==================================================")
    print(f">>> CAD 目标图纸: {cad_file_path}")
    print(f">>> 推导图样编码: {doc_code}")

    # 2. 检查或自动导出 STL 伴生模型
    if not os.path.exists(companion_stl_path):
        print(">>> 未检测到本地 STL 伴生模型，调用 SolidWorks API 自动导出...")
        if not sw_connector:
            sw_connector = SolidWorksConnector()
        if sw_connector.is_connected:
            sw_connector.export_companion_stl(companion_stl_path)

    has_stl = os.path.exists(companion_stl_path)
    if has_stl:
        print(f">>> 伴生 3D 模型准备就绪: {companion_stl_path}")
    else:
        print(">>> [警告] 未能生成伴生 STL 模型，将仅检入原始 CAD 文件。")

    # 3. 连接 PLM 服务器并登录
    client = PLMClient(base_url=server_url)
    if not client.login(username=username, password=password):
        msg = f"无法登录 PLM 服务器 ({server_url})！请检查网络连接或 config.ini 中的账号密码。"
        print(f">>> {msg}")
        show_message("PLM 登录失败", msg, is_error=True)
        sys.exit(1)

    # 4. 上传原始 CAD 文件
    print(f">>> 正在上传 CAD 实体源文件: {os.path.basename(cad_file_path)}...")
    cad_up_res = client.upload_file(cad_file_path)
    if not cad_up_res:
        msg = "CAD 原图文件上传失败，请检查图纸规范或服务器日志。"
        show_message("PLM 检入失败", msg, is_error=True)
        sys.exit(1)

    # 5. 上传伴生 STL 模型
    companion_url = None
    if has_stl:
        print(f">>> 正在上传轻量化 3D 伴生模型: {os.path.basename(companion_stl_path)}...")
        stl_up_res = client.upload_file(companion_stl_path)
        if stl_up_res:
            companion_url = stl_up_res.get("preview_url") or stl_up_res.get("file_path")
            print(">>> 伴生 3D 模型上传成功！")

    # 6. 查询图纸是否在 PLM 存在
    print(f">>> 检索图文档库: [{doc_code}]...")
    exist_doc = client.find_document(doc_code)

    if exist_doc:
        # 存在：执行改版/检入
        print(f">>> 找到已有图样档案 (Rev {exist_doc.get('revision', 'A')})，执行检入更新...")
        checkin_payload = {
            "doc_code": doc_code,
            "file_name": os.path.basename(cad_file_path),
            "file_path": cad_up_res["file_path"],
            "companion_3d_url": companion_url,
            "file_size": cad_up_res["file_size"],
            "file_ext": cad_up_res["file_ext"],
            "file_hash": cad_up_res["file_hash"],
            "cad_software": "SOLIDWORKS",
            "notes": "由 SolidWorks 客户端宏一键检入"
        }
        res = client.check_in(checkin_payload)
        if res.get("code") in (0, 200):
            succ_msg = f"【检入成功】\n图纸编码: {doc_code}\n图样名称: {exist_doc.get('doc_name')}\n当前版次: Rev {exist_doc.get('revision', 'A')}\n伴生模型: {'已关联 3D STL' if companion_url else '无'}"
            print(f">>> {succ_msg}")
            show_message("PLM 检入成功", succ_msg)
        else:
            err_msg = f"检入失败: {res.get('msg')}"
            print(f">>> {err_msg}")
            show_message("PLM 检入提示", err_msg, is_error=True)
    else:
        # 不存在：自动创建并入库首发版本 Rev A
        print(">>> 该图纸为首发图样，正在自动创建图文档主档...")
        doc_type = "3D_MODEL" if raw_ext.lower() in [".sldprt", ".sldasm", ".step", ".stp", ".stl"] else "2D_CAD"
        create_payload = {
            "doc_code": doc_code,
            "doc_name": base_name,
            "doc_type": doc_type,
            "drawing_stage": "STANDARD",
            "security_level": "INTERNAL",
            "cad_software": "SOLIDWORKS",
            "cad_drawing_type": "ASSEMBLY_DRAWING" if raw_ext.lower() == ".sldasm" else "PART_DRAWING",
            "file_name": os.path.basename(cad_file_path),
            "file_path": cad_up_res["file_path"],
            "companion_3d_url": companion_url,
            "file_size": cad_up_res["file_size"],
            "file_ext": cad_up_res["file_ext"],
            "file_hash": cad_up_res["file_hash"],
            "notes": "由 SolidWorks 客户端一键自动建档检入"
        }
        res = client.create_document(create_payload)
        if res.get("code") in (0, 200):
            succ_msg = f"【首发入库检入成功】\n图纸编码: {doc_code}\n文档名称: {base_name}\n初始版次: Rev A\n伴生模型: {'已关联 3D STL' if companion_url else '无'}"
            print(f">>> {succ_msg}")
            show_message("PLM 检入成功", succ_msg)
        else:
            err_msg = f"建档失败: {res.get('msg')}"
            print(f">>> {err_msg}")
            show_message("PLM 检入提示", err_msg, is_error=True)


if __name__ == "__main__":
    main()
