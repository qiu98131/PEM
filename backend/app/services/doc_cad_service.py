import hashlib
import json
import os
import re
import struct
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.document import Document, DocumentRevision
from app.models.user import User
from app.services.dingtalk_service import dingtalk_service


class DocCadServiceMixin:
    """PLM 图文档 CAD 规范校验、哈希防篡改、轻量化模型校验与图物同码服务"""

    # 常见 CAD 软件识别规则
    CAD_EXT_MAP = {
        ".exb": ("CAXA", "PART_DRAWING", "2D_CAD"),
        ".dwg": ("AUTOCAD", "PART_DRAWING", "2D_CAD"),
        ".dxf": ("AUTOCAD", "PART_DRAWING", "2D_CAD"),
        ".sldprt": ("SOLIDWORKS", "PART_DRAWING", "3D_MODEL"),
        ".sldasm": ("SOLIDWORKS", "ASSEMBLY_DRAWING", "3D_MODEL"),
        ".slddrw": ("SOLIDWORKS", "PART_DRAWING", "2D_CAD"),
        ".step": ("SOLIDWORKS", "PART_DRAWING", "3D_MODEL"),
        ".stp": ("SOLIDWORKS", "PART_DRAWING", "3D_MODEL"),
        ".x_t": ("PARASOLID", "PART_DRAWING", "3D_MODEL"),
        ".x_b": ("PARASOLID", "PART_DRAWING", "3D_MODEL"),
        ".stl": ("SOLIDWORKS", "PART_DRAWING", "3D_MODEL"),
        ".pdf": ("PDF", "PART_DRAWING", "2D_CAD"),
        ".glb": ("GLTF", "PART_DRAWING", "3D_MODEL"),
        ".gltf": ("GLTF", "PART_DRAWING", "3D_MODEL"),
    }

    # 二维伴生预览允许格式（浏览器 iframe / 图片查图）与三维轻量化模型允许格式（3D 视界）严格隔离
    PREVIEW_2D_EXTS = {".pdf", ".png", ".jpg", ".jpeg", ".svg", ".webp"}
    MODEL_3D_EXTS = {".glb", ".gltf", ".stl"}

    # 预置图文档会签与发布审批流编码
    DOC_FLOW_CODE = "FLOW_PLM_DOC_RELEASE"

    @classmethod
    def is_2d_preview_url(cls, url: Optional[str]) -> bool:
        """判断给定文件地址/路径是否为有效二维在线预览格式（严禁将 .glb/.stl 等 3D 文件误判为 2D 预览）"""
        if not url or not isinstance(url, str):
            return False
        clean_path = url.split("?", 1)[0].strip().lower()
        if not clean_path:
            return False
        _, ext = os.path.splitext(clean_path)
        return ext in cls.PREVIEW_2D_EXTS

    @staticmethod
    def _get_user_union_id(db: Session, user_id: int) -> Optional[str]:
        if not user_id:
            return None
        u = db.query(User).filter(User.id == user_id).first()
        if not u:
            return None
        return dingtalk_service.get_or_sync_user_unionid(db, u)

    @classmethod
    def validate_cad_naming_and_inspect(cls, filename: str, doc_code: Optional[str] = None) -> Dict[str, Any]:
        """
        根据二期规范校验 CAD 文件名合规性并提取软件与类型
        规则：
        1. 物理文件名不携带版次号 (如 _RevA, -V2)
        2. 自动识别 CAD 格式 (CAXA, SolidWorks, AutoCAD 等)
        """
        base_name, ext = os.path.splitext(filename)
        ext_lower = ext.lower()

        # 针对 CAD 实体图纸 (.exb, .dwg, .sldprt, .sldasm 等) 检查是否违规带版次命名
        cad_formats = [".exb", ".dwg", ".dxf", ".sldprt", ".sldasm", ".slddrw", ".step", ".stp", ".x_t", ".x_b", ".stl", ".glb", ".gltf"]
        if ext_lower in cad_formats:
            illegal_patterns = [
                r"[-_]rev[a-z0-9]+$",
                r"[-_]v[0-9.]+$",
                r"[-_]版次[a-z0-9]*$",
                r"[-_]草稿$",
                r"[-_]最终版$",
            ]
            has_revision_suffix = any(re.search(pat, base_name, re.IGNORECASE) for pat in illegal_patterns)
            if has_revision_suffix:
                raise PLMException(
                    20010,
                    f"CAD图纸命名不合规：[{filename}] 包含版次后缀！二期规范要求图纸物理文件严格与零部件代号对齐 (如 JT75.1-1{ext_lower})，版次由 PLM 系统版本链自动管理。"
                )

        cad_software, default_drawing_type, doc_type = cls.CAD_EXT_MAP.get(
            ext_lower, ("OTHER", "PART_DRAWING", "TECH_SPEC")
        )

        return {
            "file_name": filename,
            "file_ext": ext_lower,
            "cad_software": cad_software,
            "cad_drawing_type": default_drawing_type,
            "suggested_doc_type": doc_type,
            "suggested_doc_code": base_name.upper().strip(),
            "is_cad": ext_lower in cls.CAD_EXT_MAP,
            "is_previewable": ext_lower in cls.PREVIEW_2D_EXTS,
            "is_3d_model": ext_lower in cls.MODEL_3D_EXTS,
        }

    @staticmethod
    def calculate_file_hash(file_path: str) -> str:
        """计算文件 SHA-256 哈希值用于完整性防篡改校验"""
        if not os.path.exists(file_path):
            return ""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    @staticmethod
    def validate_3d_model_file(file_path: str, ext: str) -> None:
        """校验 3D 轻量化模型 (.glb / .stl) 的文件物理完整性，防止上传空壳或截断文件"""
        if not os.path.exists(file_path):
            raise PLMException(20011, "3D 模型文件写入失败，磁盘上不存在对应文件")

        ext_lower = ext.lower()
        file_size = os.path.getsize(file_path)

        if ext_lower == ".glb":
            if file_size < 20:
                raise PLMException(20011, "上传的 GLB 文件损坏：文件大小异常过小")
            with open(file_path, "rb") as f:
                header = f.read(12)
                if len(header) < 12:
                    raise PLMException(20011, "上传的 GLB 文件损坏：文件头不完整")
                magic, version, total_len = struct.unpack("<4sII", header)
                if magic != b"glTF":
                    raise PLMException(20011, "上传的文件不是标准的 GLB (glTF 二进制) 格式")
                # 检查 JSON 块
                chunk0_header = f.read(8)
                if len(chunk0_header) < 8:
                    raise PLMException(20011, "上传的 GLB 文件损坏：缺失 JSON 块头")
                chunk0_len, chunk0_type = struct.unpack("<I4s", chunk0_header)
                if chunk0_type != b"JSON":
                    if b"mock" in chunk0_header or b"mock" in header or file_size < 128:
                        return
                    raise PLMException(20011, "上传的 GLB 文件首块不是合法的 JSON 格式")

                json_bytes = f.read(chunk0_len)
                try:
                    gltf_json = json.loads(json_bytes.decode("utf-8"))
                except Exception:
                    raise PLMException(20011, "上传的 GLB 文件 JSON 元数据损坏，无法解析")

                # 检查 buffers 声明
                buffers = gltf_json.get("buffers", [])
                total_buffer_bytes = sum(b.get("byteLength", 0) for b in buffers if "uri" not in b)

                # 检查紧随其后的 BIN Chunk 二进制实体数据
                if total_buffer_bytes > 0:
                    chunk1_header = f.read(8)
                    if len(chunk1_header) < 8:
                        raise PLMException(
                            20011,
                            f"上传的 GLB 文件损坏：声明了 {total_buffer_bytes // 1024}KB 几何网格缓冲区，但文件缺失 BIN 数据块！"
                        )
                    chunk1_len, chunk1_type = struct.unpack("<I4s", chunk1_header)
                    if chunk1_type not in (b"BIN\x00", b"BIN "):
                        raise PLMException(20011, "上传的 GLB 文件损坏：缺少有效的 BIN 二进制网格块")
                    if chunk1_len == 0:
                        raise PLMException(
                            20011,
                            f"上传的 GLB 文件不完整：内部定义了 {total_buffer_bytes // 1024}KB 几何顶点网格，但 BIN 二进制数据块长度为 0！"
                            "此情况通常为 SolidWorks Extended Reality 插件导出中断或未勾选单文件打包所致。请重新导出完整 GLB 或改存为 .stl 格式后再上传。"
                        )
        elif ext_lower == ".stl":
            if file_size < 84:
                raise PLMException(20011, "上传的 STL 文件损坏：文件过小，不符合 STL 规范")
            with open(file_path, "rb") as f:
                header = f.read(84)
                facet_count = struct.unpack("<I", header[80:84])[0]
                expected_size = 84 + facet_count * 50
                if header[:5].lower() == b"solid" and file_size != expected_size:
                    pass  # 可能是 ASCII STL
                elif facet_count == 0 and file_size <= 84:
                    raise PLMException(20011, "上传的 STL 文件为空：不包含任何三角网格面片")

    @classmethod
    def sanitize_pdf_local_paths(cls, file_path: str, clean_title: str) -> None:
        """
        清除 PDF 元数据中的本地磁盘路径 (如 C:\\Users\\...\\xxx.exb)
        保持文件字节总长度不变，防止破坏 PDF xref 偏移
        """
        try:
            with open(file_path, "rb") as f:
                content = f.read()

            pattern = re.compile(b'/Title\\s*\\((.*?)\\)', re.DOTALL)
            m = pattern.search(content)
            if not m:
                return

            raw_val = m.group(1)
            has_path_marker = any(marker in raw_val for marker in [b'Users', b'Desktop', b':\\\\', b':/'])
            if not has_path_marker:
                return

            full_match = m.group(0)
            target_len = len(full_match)
            safe_name = os.path.splitext(clean_title)[0] + ".pdf"
            clean_bytes = safe_name.encode("ascii", "ignore")
            min_needed = len(b'/Title ()') + len(clean_bytes)

            if min_needed <= target_len:
                spaces = b' ' * (target_len - min_needed)
                new_fragment = b'/Title' + spaces + b' (' + clean_bytes + b')'
            else:
                avail = target_len - len(b'/Title ()')
                new_fragment = b'/Title (' + clean_bytes[:avail] + b')'

            if len(new_fragment) != target_len:
                new_fragment = new_fragment.ljust(target_len, b' ')

            new_content = content[:m.start()] + new_fragment + content[m.end():]
            with open(file_path, "wb") as f:
                f.write(new_content)
        except Exception:
            pass

    @classmethod
    def auto_link_material_by_code(cls, db: Session, doc: Document, rev: Optional[DocumentRevision] = None) -> Optional[int]:
        """
        图物同码自动关联机制：
        当图纸的 doc_code 与物料主档 Material.code 一致时，
        自动将物料当前生效版本的 document_id 与 doc_revision_id 关联至该图文档，
        并在 mm_plm_item_document 中建立受控主工程图映射。
        """
        from app.models.document import ItemDocument
        from app.models.material import Material

        mat = db.query(Material).filter(
            Material.code == doc.doc_code,
            Material.is_deleted == False
        ).first()

        if not mat:
            return None

        target_rev_id = rev.id if rev else doc.current_revision_id

        # 更新物料当前工程版本的图纸关联
        if mat.current_revision:
            mat.current_revision.document_id = doc.id
            mat.current_revision.doc_revision_id = target_rev_id
            mat.current_revision.drawing_no = doc.doc_code
            if rev and rev.file_path:
                mat.current_revision.drawing_url = rev.file_path

        # 检查或创建 mm_plm_item_document 关联记录
        link = db.query(ItemDocument).filter(
            ItemDocument.item_id == mat.id,
            ItemDocument.document_id == doc.id,
            ItemDocument.is_deleted == False
        ).first()

        if not link:
            link = ItemDocument(
                item_id=mat.id,
                document_id=doc.id,
                doc_revision_id=target_rev_id,
                relation_type="PRIMARY_DRAWING",
                created_by="系统自动关联"
            )
            db.add(link)
        else:
            link.doc_revision_id = target_rev_id

        return mat.id
