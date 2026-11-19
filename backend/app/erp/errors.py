"""
ERP 业务模块错误码与异常定义
严格遵循 AGENTS.md 第 4.2 节与三期详细开发计划规范：
- 300xx: 通用与主数据
- 301xx: 销售订单与非标作业号
- 302xx: 主生产计划 MPS 与物料需求计划 MRP
- 303xx: 采购与供应商协同
- 304xx: 库存收发存与凭证
- 305xx: 制造成本核算与作业号损益
- 306xx: 车辆与派车管理
"""
from enum import IntEnum
from typing import Any, Optional

from app.core.exceptions import ERPException


class ERPErrorCode(IntEnum):
    # 300xx: 通用与主数据
    COMMON_ERROR = 30001                          # ERP 通用业务处理异常
    PLANNING_PARAMS_MISSING = 30002               # 物料计划参数缺失（提前期/损耗率/MOQ）
    PARTNER_NOT_FOUND = 30003                     # 业务伙伴（客户/供应商）未找到或已停用

    # 301xx: 订单与非标作业号
    JOB_NO_DUPLICATE = 30101                      # 作业号重复注册或绕过 confirm 唯一签发入口
    ORDER_BIND_INVALID_MBOM = 30102               # 订单行绑定了非有效或非当前版本的制造 BOM (MBOM)
    ORDER_STATUS_INVALID = 30103                  # 订单状态机非法跃迁或未处于可操作状态
    ORDER_PERMISSION_DENIED = 30104               # 订单金额/毛利字段敏感信息权限拒绝

    # 302xx: 计划 MPS / MRP
    MRP_BLOCKED_BY_MISSING_PARAMS = 30201         # MRP 运行包含阻断性缺参物料
    PLAN_VERSION_READONLY = 30202                 # 已发布计划版本为只读，禁止回改（须新版本重排）
    FIRM_SUGGESTION_CONFLICT = 30203              # 人工锁定建议在复算中产生排程冲突
    MPS_CALCULATE_ERROR = 30204                   # 主生产计划试算失败或来源需求断层

    # 303xx: 采购与协同
    OVER_RECEIPT_BLOCKED = 30301                  # 收货数量超过未收订单量且无超收审批（默认容差 0%）
    PRICE_OVER_LIMIT_NEEDS_APPROVAL = 30302       # 采购价格高于历史报价库基准 5% 以上，触发附加会签
    PURCHASE_ORDER_CLOSED = 30303                 # 采购订单已关闭或已作废
    SUBCONTRACT_ORDER_NOT_FOUND = 30304           # 外协订单未找到
    SUBCONTRACT_STATUS_INVALID = 30305            # 外协订单状态不允许当前操作
    SUBCONTRACT_ISSUE_EXCEEDED = 30306            # 委外发料超出定额
    SUBCONTRACT_INSPECT_EXCEEDED = 30307          # 外协回厂接收超额

    # 304xx: 库存与凭证
    DIRECT_STOCK_WRITE_FORBIDDEN = 30401          # 拦截直接更新库存数量，必须通过 stock_movement 凭证过账
    STOCKTAKE_DIFF_NOT_CLOSED = 30402             # 上期盘点差异未审批闭环即尝试发起新盘点
    INITIAL_STOCK_REPEAT_IMPORT = 30403           # 期初库存导入已执行，禁止重复建账
    SPECIAL_STOCK_DIVERSION_BLOCKED = 30404       # 专用库存跨 T 号挪用未走转移审批单

    # 305xx: 成本核算
    COST_BASE_BOM_OR_RATE_MISSING = 30501         # 成本归集缺少有效 MBOM 或工时费率方案
    STD_COST_VERSION_IMMUTABLE = 30502            # 已发布标准成本版本禁止回改
    MONTH_END_CHECK_FAILED = 30503                # 月结前置校验未通过（存在未入账领退料或未结算工单）
    JOB_CARD_NOT_FOUND = 30504                    # 成本卡片未找到
    JOB_CARD_ALREADY_CLOSED = 30505               # 成本卡片已月结冻结，禁止修改与归集
    JOB_CARD_ALREADY_EXISTS = 30506               # 该非标作业号已存在成本卡片

    # 306xx: 车辆与派车管理
    VEHICLE_NOT_FOUND = 30601                     # 车辆档案未找到或已停用
    VEHICLE_APPLY_NOT_FOUND = 30602               # 用车申请单未找到
    VEHICLE_NODE_INVALID = 30603                  # 当前审批节点状态不允许执行该操作
    VEHICLE_DISPATCH_CONFLICT = 30604             # 车辆或驾驶员在目标时段存在冲突
    VEHICLE_IMPORT_ERROR = 30605                  # 历史数据导入格式或内容解析失败


class ERPBusinessError(ERPException):
    """带规范错误码的 ERP 业务异常"""
    def __init__(
        self,
        code: ERPErrorCode = ERPErrorCode.COMMON_ERROR,
        msg: Optional[str] = None,
        data: Any = None,
        message: Optional[str] = None
    ):
        err_code = code.value if isinstance(code, ERPErrorCode) else code
        default_messages = {
            ERPErrorCode.COMMON_ERROR: "ERP 业务处理异常",
            ERPErrorCode.PLANNING_PARAMS_MISSING: "物料计划参数缺失（提前期/损耗率/MOQ）",
            ERPErrorCode.PARTNER_NOT_FOUND: "业务伙伴未找到或已停用",
            ERPErrorCode.JOB_NO_DUPLICATE: "作业号重复注册或绕过签发入口",
            ERPErrorCode.ORDER_BIND_INVALID_MBOM: "订单行必须绑定当前生效版本的制造 BOM (MBOM)",
            ERPErrorCode.ORDER_STATUS_INVALID: "订单状态非法跃迁",
            ERPErrorCode.ORDER_PERMISSION_DENIED: "订单金额敏感信息权限不足",
            ERPErrorCode.MRP_BLOCKED_BY_MISSING_PARAMS: "MRP 运行包含阻断性缺参物料，请先补齐参数",
            ERPErrorCode.PLAN_VERSION_READONLY: "已发布的计划版本已冻结，禁止修改",
            ERPErrorCode.FIRM_SUGGESTION_CONFLICT: "人工锁定建议存在排程冲突",
            ERPErrorCode.MPS_CALCULATE_ERROR: "主生产计划试算失败",
            ERPErrorCode.OVER_RECEIPT_BLOCKED: "收货超订单未收量且无超收审批",
            ERPErrorCode.PRICE_OVER_LIMIT_NEEDS_APPROVAL: "采购价格超过历史基准，需附加会签审批",
            ERPErrorCode.PURCHASE_ORDER_CLOSED: "采购订单已关闭",
            ERPErrorCode.SUBCONTRACT_ORDER_NOT_FOUND: "外协订单未找到或已删除",
            ERPErrorCode.SUBCONTRACT_STATUS_INVALID: "外协订单状态不允许当前操作",
            ERPErrorCode.SUBCONTRACT_ISSUE_EXCEEDED: "委外发料数量超出定额未发数量",
            ERPErrorCode.SUBCONTRACT_INSPECT_EXCEEDED: "外协回厂质检数量超出计划未收数量",
            ERPErrorCode.DIRECT_STOCK_WRITE_FORBIDDEN: "禁止直接写库存可用量，所有变动必须经由库存凭证",
            ERPErrorCode.STOCKTAKE_DIFF_NOT_CLOSED: "上期盘点差异未处理完毕",
            ERPErrorCode.INITIAL_STOCK_REPEAT_IMPORT: "期初库存已经导入建账，禁止重复执行",
            ERPErrorCode.SPECIAL_STOCK_DIVERSION_BLOCKED: "作业号专用库存跨项目挪用必须走转移审批",
            ERPErrorCode.COST_BASE_BOM_OR_RATE_MISSING: "成本归集基准 MBOM 或工时费率缺失",
            ERPErrorCode.STD_COST_VERSION_IMMUTABLE: "已发布的标准成本版本不可追溯修改",
            ERPErrorCode.MONTH_END_CHECK_FAILED: "月结前置校验未通过",
            ERPErrorCode.VEHICLE_NOT_FOUND: "车辆档案未找到或已停用",
            ERPErrorCode.VEHICLE_APPLY_NOT_FOUND: "用车申请单不存在",
            ERPErrorCode.VEHICLE_NODE_INVALID: "当前审批节点状态不允许执行此操作",
            ERPErrorCode.VEHICLE_DISPATCH_CONFLICT: "目标车辆或驾驶员在该时间段已存在派车任务",
            ERPErrorCode.VEHICLE_IMPORT_ERROR: "氚云历史数据导入解析异常",
        }
        final_msg = message or msg or default_messages.get(code, "ERP 业务处理异常")
        super().__init__(code=err_code, msg=final_msg, data=data)
