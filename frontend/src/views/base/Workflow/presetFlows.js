/**
 * 制造管理系统（PLM+ERP+MES）3套高频标准预置流程定义模板 (JNPF 2D 拓扑图结构)
 * 包含节点坐标 (x, y)、连线 (lines)、锚点 (ports) 与 6 大属性配置
 */

export const PRESET_FLOW_TEMPLATES = [
  {
    process_code: 'FLOW_PLM_RD_APPLY',
    process_name: 'PLM 非标研发立项与试验审批流',
    category: 'PLM',
    form_code: 'FORM_PLM_RD_APPLY',
    form_name: 'PLM 非标研发设计与试验申请单',
    description: '适用于压力检测设备研发中心非标立项，根据试验压力大小自动路由总工审批或常规审批',
    version: 'V2.0',
    icon: 'Cpu',
    status: 'PUBLISHED',
    flow_schema: {
      type: 'GRAPH',
      nodes: [
        {
          id: 'node_start',
          name: '流程发起',
          type: 'START',
          x: 120,
          y: 260,
          properties: {
            initiatorType: 'ALL',
            fieldPermissions: {
              projectCode: 'EDIT',
              projectName: 'EDIT',
              deviceCategory: 'EDIT',
              trialPressure: 'EDIT',
              leadEngineer: 'EDIT',
              applyReason: 'EDIT'
            }
          }
        },
        {
          id: 'node_review_1',
          name: '结构设计室主任初审',
          type: 'APPROVER',
          x: 360,
          y: 260,
          properties: {
            approverType: 'ROLE',
            roleCode: 'ENGINEER',
            approvalMode: 'ANY',
            enableComment: true,
            commentRequired: true,
            enableSignature: true,
            fieldPermissions: {
              projectCode: 'READONLY',
              projectName: 'READONLY',
              trialPressure: 'READONLY',
              leadEngineer: 'READONLY',
              applyReason: 'READONLY'
            }
          }
        },
        {
          id: 'node_decision',
          name: '压力工况决策判定',
          type: 'DECISION',
          x: 640,
          y: 260,
          properties: {
            decisionType: 'FIELD_CONDITION'
          }
        },
        {
          id: 'node_chief_eng',
          name: '总工程师终审 (≥70MPa)',
          type: 'APPROVER',
          x: 880,
          y: 160,
          properties: {
            approverType: 'ROLE',
            roleCode: 'ADMIN',
            approvalMode: 'ALL',
            enableComment: true,
            enableSignature: true,
            fieldPermissions: {
              projectCode: 'READONLY',
              projectName: 'READONLY',
              trialPressure: 'READONLY'
            }
          }
        },
        {
          id: 'node_dept_mgr',
          name: '研发部长核准 (<70MPa)',
          type: 'APPROVER',
          x: 880,
          y: 360,
          properties: {
            approverType: 'ROLE',
            roleCode: 'ENGINEER',
            approvalMode: 'ANY',
            enableComment: true,
            enableSignature: false
          }
        },
        {
          id: 'node_cc_mfg',
          name: '抄送生产制造部',
          type: 'NOTIFIER',
          x: 1140,
          y: 260,
          properties: {
            approverType: 'ROLE',
            roleCode: 'OPERATOR'
          }
        },
        {
          id: 'node_end',
          name: '流程结束',
          type: 'END',
          x: 1360,
          y: 260,
          properties: {}
        }
      ],
      lines: [
        {
          id: 'line_1',
          from: 'node_start',
          fromPort: 'right',
          to: 'node_review_1',
          toPort: 'left',
          label: ''
        },
        {
          id: 'line_2',
          from: 'node_review_1',
          fromPort: 'right',
          to: 'node_decision',
          toPort: 'left',
          label: '初审通过'
        },
        {
          id: 'line_3',
          from: 'node_decision',
          fromPort: 'top',
          to: 'node_chief_eng',
          toPort: 'left',
          label: '试验压力 ≥ 70MPa',
          conditions: [{ field: 'trialPressure', operator: '>=', value: 70 }]
        },
        {
          id: 'line_4',
          from: 'node_decision',
          fromPort: 'bottom',
          to: 'node_dept_mgr',
          toPort: 'left',
          label: '常规工况 < 70MPa',
          isDefault: true,
          conditions: []
        },
        {
          id: 'line_5',
          from: 'node_chief_eng',
          fromPort: 'right',
          to: 'node_cc_mfg',
          toPort: 'left',
          label: '终审同意'
        },
        {
          id: 'line_6',
          from: 'node_dept_mgr',
          fromPort: 'right',
          to: 'node_cc_mfg',
          toPort: 'left',
          label: '核准同意'
        },
        {
          id: 'line_7',
          from: 'node_cc_mfg',
          fromPort: 'right',
          to: 'node_end',
          toPort: 'left',
          label: '归档办结'
        }
      ]
    }
  },
  {
    process_code: 'FLOW_PLM_ECN_NOTICE',
    process_name: 'PLM 工程变更通知 (ECN) 跨部门评审流',
    category: 'PLM',
    form_code: 'FORM_PLM_ECN_NOTICE',
    form_name: '工程变更通知单 (ECN)',
    description: '设计变更跨部门会签流，涵盖研发、工艺、质量及生产制造会签',
    version: 'V2.0',
    icon: 'Share',
    status: 'PUBLISHED',
    flow_schema: {
      type: 'GRAPH',
      nodes: [
        {
          id: 'node_start',
          name: '提交 ECN 变更',
          type: 'START',
          x: 140,
          y: 240,
          properties: { initiatorType: 'ALL' }
        },
        {
          id: 'node_eng_review',
          name: '研发责任工程师方案审核',
          type: 'APPROVER',
          x: 420,
          y: 240,
          properties: {
            approverType: 'ROLE',
            roleCode: 'ENGINEER',
            approvalMode: 'ANY',
            enableComment: true,
            commentRequired: true
          }
        },
        {
          id: 'node_joint_review',
          name: '生产与质检跨部门会签',
          type: 'APPROVER',
          x: 720,
          y: 240,
          properties: {
            approverType: 'ROLE',
            roleCode: 'QC',
            approvalMode: 'ALL',
            enableComment: true,
            enableSignature: true
          }
        },
        {
          id: 'node_chief_approve',
          name: '技术总监最终签发',
          type: 'APPROVER',
          x: 1020,
          y: 240,
          properties: {
            approverType: 'ROLE',
            roleCode: 'ADMIN',
            approvalMode: 'ANY',
            enableSignature: true
          }
        },
        {
          id: 'node_end',
          name: '变更生效归档',
          type: 'END',
          x: 1280,
          y: 240,
          properties: {}
        }
      ],
      lines: [
        { id: 'l1', from: 'node_start', fromPort: 'right', to: 'node_eng_review', toPort: 'left', label: '' },
        { id: 'l2', from: 'node_eng_review', fromPort: 'right', to: 'node_joint_review', toPort: 'left', label: '初审通过' },
        { id: 'l3', from: 'node_joint_review', fromPort: 'right', to: 'node_chief_approve', toPort: 'left', label: '会签一致' },
        { id: 'l4', from: 'node_chief_approve', fromPort: 'right', to: 'node_end', toPort: 'left', label: '签发归档' }
      ]
    }
  },
  {
    process_code: 'FLOW_MES_PRESSURE_ABNORMAL',
    process_name: 'MES 70MPa 气驱打压质检异常处置流',
    category: 'MES',
    form_code: 'FORM_MES_PRESSURE_QC',
    form_name: '超高压水压/气密封试验报告',
    description: '车间打压测试保压降压超标、泄漏或爆破异常时的应急处置审批与返修复验流',
    version: 'V2.0',
    icon: 'WarningFilled',
    status: 'PUBLISHED',
    flow_schema: {
      type: 'GRAPH',
      nodes: [
        {
          id: 'node_start',
          name: '质检员上报打压异常',
          type: 'START',
          x: 140,
          y: 240,
          properties: { initiatorType: 'ALL' }
        },
        {
          id: 'node_qc_mgr',
          name: '质量管理部部长确认',
          type: 'APPROVER',
          x: 420,
          y: 240,
          properties: {
            approverType: 'ROLE',
            roleCode: 'QC',
            approvalMode: 'ANY',
            enableComment: true
          }
        },
        {
          id: 'node_process_eng',
          name: '工艺工程师制定返修方案',
          type: 'APPROVER',
          x: 720,
          y: 240,
          properties: {
            approverType: 'ROLE',
            roleCode: 'ENGINEER',
            approvalMode: 'ANY',
            enableComment: true
          }
        },
        {
          id: 'node_workshop_lead',
          name: '车间主任返工执行签收',
          type: 'APPROVER',
          x: 1020,
          y: 240,
          properties: {
            approverType: 'ROLE',
            roleCode: 'OPERATOR',
            approvalMode: 'ANY'
          }
        },
        {
          id: 'node_end',
          name: '处置闭环归档',
          type: 'END',
          x: 1280,
          y: 240,
          properties: {}
        }
      ],
      lines: [
        { id: 'l1', from: 'node_start', fromPort: 'right', to: 'node_qc_mgr', toPort: 'left', label: '上报' },
        { id: 'l2', from: 'node_qc_mgr', fromPort: 'right', to: 'node_process_eng', toPort: 'left', label: '确认异常' },
        { id: 'l3', from: 'node_process_eng', fromPort: 'right', to: 'node_workshop_lead', toPort: 'left', label: '方案制定' },
        { id: 'l4', from: 'node_workshop_lead', fromPort: 'right', to: 'node_end', toPort: 'left', label: '执行完毕' }
      ]
    }
  },
  {
    process_code: 'FLOW_PLM_DOC_RELEASE',
    process_name: 'PLM 图文档会签与发布审批流',
    category: 'PLM',
    form_code: 'FORM_PLM_DOC_RELEASE',
    form_name: 'PLM 图文档发布审批单',
    description: '规范 SolidWorks 与 CAXA 图纸入库发行，经设计编制、工艺与标准化审查、技术部主管批准后自动解锁发布并物理归档',
    version: 'V1.0',
    icon: 'Files',
    status: 'PUBLISHED',
    flow_schema: {
      type: 'GRAPH',
      nodes: [
        {
          id: 'node_start',
          name: '设计员编制送审',
          type: 'START',
          x: 120,
          y: 240,
          properties: { initiatorType: 'ALL' }
        },
        {
          id: 'node_review_craft',
          name: '工艺与标准化审查',
          type: 'APPROVER',
          x: 420,
          y: 240,
          properties: {
            approverType: 'ROLE',
            roleCode: 'ENGINEER',
            approvalMode: 'ANY',
            enableComment: true,
            commentRequired: false
          }
        },
        {
          id: 'node_approve_lead',
          name: '技术部主管批准发布',
          type: 'APPROVER',
          x: 760,
          y: 240,
          properties: {
            approverType: 'ROLE',
            roleCode: 'ADMIN',
            approvalMode: 'ANY',
            enableComment: true,
            commentRequired: false
          }
        },
        {
          id: 'node_end',
          name: '发布归档生效',
          type: 'END',
          x: 1080,
          y: 240,
          properties: {}
        }
      ],
      lines: [
        { id: 'l_doc_1', from: 'node_start', fromPort: 'right', to: 'node_review_craft', toPort: 'left', label: '送审' },
        { id: 'l_doc_2', from: 'node_review_craft', fromPort: 'right', to: 'node_approve_lead', toPort: 'left', label: '会签合格' },
        { id: 'l_doc_3', from: 'node_approve_lead', fromPort: 'right', to: 'node_end', toPort: 'left', label: '准予发布' }
      ]
    }
  },
  {
    process_code: 'FLOW_ERP_VEHICLE_APPLY',
    process_name: 'ERP 公司车辆调配与门卫核签审批流',
    category: 'ERP',
    form_code: 'FORM_ERP_VEHICLE_APPLY',
    form_name: 'ERP 公司车辆用车申请单 (对标钉钉氚云)',
    description: '1:1 复刻钉钉氚云《用车申请》流程：部门主管审批 ➔ 小车经党政办(汪胜) / 货车直转物保部(唐波)派车并抄送副总与司机 ➔ 单独用车经门卫核签 ➔ 无外出/返回(除理想-ONE)转特殊情况闭环',
    version: 'V1.0',
    icon: 'Van',
    status: 'PUBLISHED',
    flow_schema: {
      type: 'GRAPH',
      nodes: [
        { id: 'node_start', name: '发起用车申请', type: 'START', x: 80, y: 260, properties: { initiatorType: 'ALL' } },
        {
          id: 'node_dept_mgr',
          name: '申请部门主管',
          type: 'APPROVER',
          x: 280,
          y: 260,
          properties: { approverType: 'LEADER', approvalMode: 'ALL', enableComment: true, commentRequired: true }
        },
        {
          id: 'node_dec_car',
          name: '车型分支判定',
          type: 'DECISION',
          x: 480,
          y: 260,
          properties: { decisionType: 'FIELD_CONDITION' }
        },
        {
          id: 'node_party_office',
          name: '党政办-小车 (汪胜)',
          type: 'APPROVER',
          x: 680,
          y: 160,
          properties: { approverType: 'ROLE', roleCode: 'ADMIN', approvalMode: 'ANY', enableComment: true, commentRequired: true }
        },
        {
          id: 'node_logistics',
          name: '物保部派车 (唐波)',
          type: 'APPROVER',
          x: 880,
          y: 260,
          properties: { approverType: 'ROLE', roleCode: 'ADMIN', approvalMode: 'ANY', enableComment: true, commentRequired: true }
        },
        {
          id: 'node_cc_dispatch',
          name: '抄送 驾驶员+谭洪明+缪铭',
          type: 'NOTIFIER',
          x: 1080,
          y: 150,
          properties: { approverType: 'ROLE', roleCode: 'SALES' }
        },
        {
          id: 'node_dec_dispatch',
          name: '调配方式分支',
          type: 'DECISION',
          x: 1080,
          y: 300,
          properties: { decisionType: 'FIELD_CONDITION' }
        },
        {
          id: 'node_guard_check',
          name: '门卫核签 (保卫人员)',
          type: 'APPROVER',
          x: 1280,
          y: 360,
          properties: { approverType: 'ROLE', roleCode: 'OPERATOR', approvalMode: 'ANY' }
        },
        {
          id: 'node_special_explain',
          name: '特殊情况说明 (唐波)',
          type: 'APPROVER',
          x: 1480,
          y: 440,
          properties: { approverType: 'ROLE', roleCode: 'ADMIN', approvalMode: 'ANY' }
        },
        { id: 'node_end', name: '流程结束 (已生效)', type: 'END', x: 1660, y: 260, properties: {} }
      ],
      lines: [
        { id: 'lv1', from: 'node_start', fromPort: 'right', to: 'node_dept_mgr', toPort: 'left', label: '提交' },
        { id: 'lv2', from: 'node_dept_mgr', fromPort: 'right', to: 'node_dec_car', toPort: 'left', label: '核准并定级' },
        {
          id: 'lv3',
          from: 'node_dec_car',
          fromPort: 'top',
          to: 'node_party_office',
          toPort: 'left',
          label: '拟申请车型 == 小车',
          conditions: [{ field: 'requested_car_type', operator: '==', value: '小车' }]
        },
        {
          id: 'lv4',
          from: 'node_dec_car',
          fromPort: 'bottom',
          to: 'node_logistics',
          toPort: 'left',
          label: '货车/微货直转',
          isDefault: true,
          conditions: []
        },
        { id: 'lv5', from: 'node_party_office', fromPort: 'right', to: 'node_logistics', toPort: 'left', label: '党政办同意' },
        { id: 'lv6', from: 'node_logistics', fromPort: 'top', to: 'node_cc_dispatch', toPort: 'left', label: '无条件抄送' },
        { id: 'lv7', from: 'node_logistics', fromPort: 'right', to: 'node_dec_dispatch', toPort: 'left', label: '已派车' },
        {
          id: 'lv8',
          from: 'node_dec_dispatch',
          fromPort: 'top',
          to: 'node_end',
          toPort: 'left',
          label: '合并用车 (免门卫核签)',
          conditions: [{ field: 'dispatch_mode', operator: '==', value: '合并用车' }]
        },
        {
          id: 'lv9',
          from: 'node_dec_dispatch',
          fromPort: 'bottom',
          to: 'node_guard_check',
          toPort: 'left',
          label: '单独用车',
          isDefault: true,
          conditions: []
        },
        {
          id: 'lv10',
          from: 'node_guard_check',
          fromPort: 'bottom',
          to: 'node_special_explain',
          toPort: 'left',
          label: '无外出/无返回(理想-ONE除外)',
          conditions: [{ field: 'no_return_record', operator: '==', value: '当日未返回公司' }]
        },
        {
          id: 'lv11',
          from: 'node_guard_check',
          fromPort: 'right',
          to: 'node_end',
          toPort: 'left',
          label: '正常返厂核签',
          isDefault: true,
          conditions: []
        },
        { id: 'lv12', from: 'node_special_explain', fromPort: 'right', to: 'node_end', toPort: 'left', label: '闭环归档' }
      ]
    }
  }
]
