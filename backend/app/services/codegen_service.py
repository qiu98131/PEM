import io
import re
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.codegen import CodegenGenerateRequest, ColumnConfig, TableMetaOut

# 系统内置标准审计字段 (自动跳过普通表单编辑，由 BaseModel 统一管理)
STANDARD_BASE_COLUMNS = {"id", "created_at", "updated_at", "created_by", "updated_by", "is_deleted"}

# 模板目录定位
TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates" / "codegen"


class CodegenService:
    def __init__(self):
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True
        )

    @staticmethod
    def get_database_tables(db: Session, keyword: Optional[str] = None) -> List[Dict[str, Any]]:
        """从 PostgreSQL 物理元数据中获取所有表列表及表注释"""
        sql = """
            SELECT 
                c.relname AS table_name,
                COALESCE(obj_description(c.oid, 'pg_class'), '') AS table_comment,
                (SELECT count(*) FROM information_schema.columns WHERE table_schema = 'public' AND table_name = c.relname) AS column_count
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relkind = 'r'
              AND n.nspname = 'public'
              AND c.relname NOT IN ('alembic_version')
            ORDER BY c.relname ASC;
        """
        rows = db.execute(text(sql)).fetchall()
        result = []
        for r in rows:
            t_name, t_comment, col_cnt = r[0], r[1], r[2]
            if keyword:
                kw = keyword.strip().lower()
                if kw not in t_name.lower() and kw not in (t_comment or "").lower():
                    continue
            result.append({
                "table_name": t_name,
                "table_comment": t_comment or t_name,
                "column_count": col_cnt
            })
        return result

    @staticmethod
    def get_table_meta(db: Session, table_name: str) -> TableMetaOut:
        """读取指定表的完整字段元数据与智能配置推断"""
        # 1. 查询表注释
        t_comment_sql = """
            SELECT COALESCE(obj_description(c.oid, 'pg_class'), '')
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relkind = 'r' AND n.nspname = 'public' AND c.relname = :table_name;
        """
        t_comment = db.execute(text(t_comment_sql), {"table_name": table_name}).scalar() or ""

        # 2. 查询字段明细
        col_sql = """
            SELECT 
                cols.column_name,
                cols.data_type,
                cols.is_nullable,
                cols.column_default,
                COALESCE(pg_catalog.col_description(c.oid, cols.ordinal_position::int), '') AS column_comment
            FROM information_schema.columns cols
            JOIN pg_class c ON c.relname = cols.table_name
            JOIN pg_namespace n ON n.oid = c.relnamespace AND n.nspname = 'public'
            WHERE cols.table_schema = 'public' AND cols.table_name = :table_name
            ORDER BY cols.ordinal_position ASC;
        """
        col_rows = db.execute(text(col_sql), {"table_name": table_name}).fetchall()

        # 3. 智能解析子系统、模块名、类名
        # 如 mm_plm_material_category -> subsystem: plm, module: material_category, class: MaterialCategory
        subsystem = "plm"
        clean_name = table_name
        if table_name.startswith("mm_"):
            parts = table_name.split("_", 2)
            if len(parts) >= 3:
                subsystem = parts[1]
                clean_name = parts[2]
            elif len(parts) == 2:
                clean_name = parts[1]

        module_name = clean_name
        class_name = "".join(w.capitalize() for w in clean_name.split("_"))
        business_name = t_comment or class_name
        route_path = f"/{clean_name.replace('_', '-')}"
        permission_prefix = f"{subsystem}:{clean_name}"

        # 4. 解析字段配置
        columns: List[ColumnConfig] = []
        for r in col_rows:
            col_name, d_type, is_null_str, col_def, c_comment = r[0], r[1], r[2], r[3], r[4]
            is_primary = (col_name == "id")
            is_nullable = (is_null_str == "YES")
            is_custom = (col_name not in STANDARD_BASE_COLUMNS)

            # 映射 Python, Pydantic, SQLAlchemy, TypeScript 类型
            py_type = "str"
            py_annotation = "Optional[str]"
            sa_type = "String(100)"
            ts_type = "string"
            widget_type = "input"
            dict_code = None
            default_val_repr = "None"
            query_mode = "like"

            d_type_lower = d_type.lower()
            if "int" in d_type_lower:
                if "bigint" in d_type_lower or col_name.endswith("_id"):
                    py_type = "int"
                    sa_type = "BigInteger"
                    widget_type = "input_number"
                else:
                    py_type = "int"
                    sa_type = "Integer"
                    widget_type = "input_number"
                py_annotation = "Optional[int]"
                ts_type = "number"
                query_mode = "eq"
                default_val_repr = "0"
            elif "bool" in d_type_lower or col_name.startswith("is_"):
                py_type = "bool"
                py_annotation = "Optional[bool]"
                sa_type = "Boolean"
                ts_type = "boolean"
                widget_type = "switch"
                query_mode = "eq"
                default_val_repr = "True"
            elif "time" in d_type_lower or "date" in d_type_lower:
                py_type = "datetime"
                py_annotation = "Optional[datetime]"
                sa_type = "DateTime"
                ts_type = "string"
                widget_type = "date_picker"
                query_mode = "eq"
            elif "num" in d_type_lower or "float" in d_type_lower or "double" in d_type_lower or "decimal" in d_type_lower:
                py_type = "float"
                py_annotation = "Optional[float]"
                sa_type = "Numeric(12, 2)"
                ts_type = "number"
                widget_type = "input_number"
                query_mode = "eq"
                default_val_repr = "0.0"
            elif "text" in d_type_lower or col_name in ("notes", "description", "remark", "content"):
                py_type = "str"
                py_annotation = "Optional[str]"
                sa_type = "Text"
                ts_type = "string"
                widget_type = "textarea"
                query_mode = "like"
                default_val_repr = "''"
            else:
                # 字符串 varchar
                py_type = "str"
                py_annotation = "Optional[str]"
                sa_type = "String(100)"
                ts_type = "string"
                widget_type = "input"
                query_mode = "like"
                default_val_repr = "''"

            # 智能字典绑定匹配
            if "status" in col_name or "state" in col_name:
                widget_type = "select"
                query_mode = "eq"
            elif "gender" in col_name or "sex" in col_name:
                widget_type = "select"
                dict_code = "sys_gender"
                query_mode = "eq"
            elif "unit" in col_name:
                widget_type = "select"
                dict_code = "sys_unit"
                query_mode = "eq"
            elif "priority" in col_name:
                widget_type = "select"
                dict_code = "mes_order_priority"
                query_mode = "eq"
            elif "type" in col_name or "category" in col_name:
                widget_type = "select"
                query_mode = "eq"

            cfg = ColumnConfig(
                column_name=col_name,
                column_type=d_type,
                comment=c_comment or col_name,
                is_primary=is_primary,
                is_nullable=is_nullable,
                is_custom_column=is_custom,
                py_type=py_type,
                py_type_annotation=py_annotation,
                sa_type=sa_type,
                ts_type=ts_type,
                default_value_repr=default_val_repr,
                widget_type=widget_type,
                dict_code=dict_code,
                is_list_display=is_custom or is_primary,
                is_form_field=is_custom,
                is_form_required=not is_nullable and is_custom,
                is_query_field=(is_custom and widget_type in ("input", "select", "switch")),
                query_mode=query_mode,
                col_width=140
            )
            columns.append(cfg)

        return TableMetaOut(
            table_name=table_name,
            table_comment=t_comment or business_name,
            subsystem=subsystem,
            module_name=module_name,
            business_name=business_name,
            class_name=class_name,
            route_path=route_path,
            permission_prefix=permission_prefix,
            author="Antigravity",
            columns=columns
        )

    def render_codes(self, req: CodegenGenerateRequest) -> Dict[str, str]:
        """渲染生成全部前后端 6 个文件代码内容"""
        # 提取搜索文本字段集合
        search_text_columns = [
            c.column_name for c in req.columns
            if c.is_custom_column and c.widget_type in ("input", "textarea") and c.py_type == "str"
        ]

        context = {
            "table_name": req.table_name,
            "table_comment": req.business_name,
            "subsystem": req.subsystem,
            "module_name": req.module_name,
            "business_name": req.business_name,
            "class_name": req.class_name,
            "author": req.author,
            "route_path": req.route_path,
            "permission_prefix": req.permission_prefix,
            "columns": req.columns,
            "search_text_columns": search_text_columns
        }

        model_code = self.jinja_env.get_template("model.py.jinja2").render(context)
        schemas_code = self.jinja_env.get_template("schemas.py.jinja2").render(context)
        service_code = self.jinja_env.get_template("service.py.jinja2").render(context)
        router_code = self.jinja_env.get_template("router.py.jinja2").render(context)
        vue_code = self.jinja_env.get_template("index.vue.jinja2").render(context)
        api_code = self.jinja_env.get_template("api.ts.jinja2").render(context)

        return {
            f"backend/app/models/{req.module_name}.py": model_code,
            f"backend/app/schemas/{req.module_name}.py": schemas_code,
            f"backend/app/services/{req.module_name}_service.py": service_code,
            f"backend/app/api/v1/{req.module_name}s.py": router_code,
            f"frontend/src/views/{req.subsystem}/{req.class_name}View.vue": vue_code,
            f"frontend/src/api/{req.subsystem}/{req.module_name}.ts": api_code,
        }

    def generate_zip(self, req: CodegenGenerateRequest) -> io.BytesIO:
        """构建源码 ZIP 压缩包"""
        files = self.render_codes(req)
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for filepath, content in files.items():
                zf.writestr(filepath, content.strip() + "\n")
        zip_buffer.seek(0)
        return zip_buffer

    def apply_to_project(self, req: CodegenGenerateRequest, project_root: str) -> Dict[str, Any]:
        """将生成的代码直接写入本地项目源码目录 (带 CUSTOM 区域安全保护合并)"""
        files = self.render_codes(req)
        written_files = []

        for rel_path, new_content in files.items():
            full_path = Path(project_root) / rel_path
            full_path.parent.mkdir(parents=True, exist_ok=True)

            final_content = new_content
            if full_path.exists():
                old_content = full_path.read_text(encoding="utf-8")
                # 提取旧文件中的 CUSTOM-BEGIN ... CUSTOM-END 人工代码
                custom_match = re.search(
                    r'(# CUSTOM-BEGIN|<!-- CUSTOM-BEGIN -->)(.*?)(# CUSTOM-END|<!-- CUSTOM-END -->)',
                    old_content,
                    re.DOTALL
                )
                if custom_match:
                    custom_block = custom_match.group(2)
                    # 将旧的 CUSTOM 代码合并替换进新渲染的代码中
                    final_content = re.sub(
                        r'(# CUSTOM-BEGIN|<!-- CUSTOM-BEGIN -->)(.*?)(# CUSTOM-END|<!-- CUSTOM-END -->)',
                        rf'\1{custom_block}\3',
                        new_content,
                        flags=re.DOTALL
                    )

            full_path.write_text(final_content.strip() + "\n", encoding="utf-8")
            written_files.append(rel_path)

        return {
            "written_files": written_files,
            "msg": f"成功为 [{req.business_name}] 生成并应用了 {len(written_files)} 个前后端源码文件！"
        }


codegen_service = CodegenService()
