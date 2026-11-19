/**
 * 制造管理系统预置表单模板定义 (JNPF风格)
 */
export const PRESET_FORM_TEMPLATES = [
  {
    key: 'tpl_plm_rd_apply',
    form_code: 'FORM_PLM_RD_APPLY',
    form_name: 'PLM 压力检测设备非标研发申请单',
    category: 'PLM',
    form_type: 'SYSTEM',
    description: '用于非标特种打压机、气驱液压爆破台定制项目的立项设计申请与图号评审',
    icon: 'Document',
    version: 'V1.0',
    status: 'PUBLISHED',
    form_schema: {
      formConfig: {
        labelPosition: 'right',
        labelWidth: 130,
        size: 'default',
        gutter: 20
      },
      fields: [
        {
          id: 'f_divider_1',
          type: 'divider',
          label: '项目与研发基本信息',
          span: 24
        },
        {
          id: 'f_project_name',
          type: 'input',
          label: '项目名称',
          field: 'projectName',
          placeholder: '请输入非标定制项目名称，如：70MPa汽车制动软管爆破试验台',
          defaultValue: '70MPa 汽车高压制动软管爆破试验台定制研发',
          required: true,
          span: 12
        },
        {
          id: 'f_drawing_no',
          type: 'input',
          label: '总图号/设计号',
          field: 'drawingNo',
          placeholder: '请输入总图号，如：DWG-RD-2026-070',
          defaultValue: 'DWG-RD-2026-070',
          required: true,
          span: 12
        },
        {
          id: 'f_customer_name',
          type: 'input',
          label: '需求客户单位',
          field: 'customerName',
          placeholder: '请输入客户单位名称',
          defaultValue: '中国重汽特种流体管路事业部',
          required: false,
          span: 12
        },
        {
          id: 'f_designer_user',
          type: 'user_select',
          label: '主设研发工程师',
          field: 'leadEngineer',
          placeholder: '请选择主设工程师',
          defaultValue: '张工',
          required: true,
          span: 12
        },
        {
          id: 'f_dept',
          type: 'organize_select',
          label: '承接研发室',
          field: 'rdDepartment',
          placeholder: '请选择研发部门',
          defaultValue: '结构与高压水路设计室',
          required: true,
          span: 12
        },
        {
          id: 'f_target_date',
          type: 'date_picker',
          label: '要求交付期',
          field: 'targetDate',
          placeholder: '请选择交付目标日期',
          defaultValue: '2026-10-31',
          dateType: 'date',
          format: 'YYYY-MM-DD',
          required: true,
          span: 12
        },
        {
          id: 'f_divider_2',
          type: 'divider',
          label: '核心技术指标与高压规格',
          span: 24
        },
        {
          id: 'f_max_pressure',
          type: 'number',
          label: '最高试验压力(MPa)',
          field: 'maxPressure',
          min: 0,
          max: 300,
          step: 5,
          precision: 1,
          defaultValue: 70.0,
          required: true,
          span: 8
        },
        {
          id: 'f_test_medium',
          type: 'select',
          label: '试验介质',
          field: 'testMedium',
          placeholder: '请选择打压试验介质',
          options: [
            { label: '清洁纯水 / 乳化液', value: 'WATER' },
            { label: 'ISO 46# 液压油', value: 'HYDRAULIC_OIL' },
            { label: '高纯氮气 / 氦气 (气密)', value: 'GAS_N2' },
            { label: '刹车制动液 (DOT4)', value: 'BRAKE_FLUID' }
          ],
          defaultValue: 'WATER',
          required: true,
          span: 8
        },
        {
          id: 'f_control_mode',
          type: 'select',
          label: '电气控制模式',
          field: 'controlMode',
          placeholder: '请选择控制方式',
          options: [
            { label: '西门子 S7-1200 PLC + 工控机上位机', value: 'PLC_IPC' },
            { label: 'PLC 触摸屏一体机', value: 'PLC_HMI' },
            { label: '高精度手动比例调压', value: 'MANUAL' }
          ],
          defaultValue: 'PLC_IPC',
          required: true,
          span: 8
        },
        {
          id: 'f_pressure_holding',
          type: 'number',
          label: '保压时长(秒)',
          field: 'holdingTimeSec',
          min: 0,
          max: 86400,
          step: 30,
          defaultValue: 180,
          required: true,
          span: 8
        },
        {
          id: 'f_burst_detection',
          type: 'switch',
          label: '带自动爆破捕捉',
          field: 'autoBurstCapture',
          defaultValue: true,
          span: 8
        },
        {
          id: 'f_report_export',
          type: 'switch',
          label: '出厂证书自动生成',
          field: 'autoCertExport',
          defaultValue: true,
          span: 8
        },
        {
          id: 'f_tech_notes',
          type: 'textarea',
          label: '非标技术说明',
          field: 'techNotes',
          placeholder: '详细描述防爆防护箱、进气气源要求、升压速率曲线梯度等特殊要求...',
          rows: 3,
          defaultValue: '1. 试验箱体需配备 10mm 防弹有机玻璃视窗及安全门磁连锁保护；\n2. 升压速率梯度控制：0-35MPa 按 5MPa/s，35-70MPa 按 1.5MPa/s；\n3. 需支持实时压力曲线 100Hz 高频采样并在软件端导出 PDF 报告。',
          span: 24
        },
        {
          id: 'f_divider_3',
          type: 'divider',
          label: '主要高压部件初步选型清单 (明细子表)',
          span: 24
        },
        {
          id: 'f_parts_subtable',
          type: 'sub_table',
          label: '拟用高压核心零部件清单',
          field: 'partsList',
          span: 24,
          columns: [
            { field: 'partName', title: '部件/零件名称', type: 'input', required: true, width: '220px' },
            { field: 'materialCode', title: '规格/物料编码', type: 'input', required: true, width: '200px' },
            { field: 'pressureRating', title: '耐压等级(MPa)', type: 'number', required: true, width: '160px' },
            { field: 'qty', title: '需求数量', type: 'number', required: true, width: '120px' },
            { field: 'sourceType', title: '来源方式', type: 'select', options: [{ label: '五轴自制件', value: 'SELF' }, { label: '标准外购件', value: 'BUY' }], width: '150px' }
          ],
          defaultValue: [
            { partName: '高压不锈钢集成阀块体', materialCode: 'MFG-VB-001', pressureRating: 100, qty: 1, sourceType: 'SELF' },
            { partName: '气动超高压增压泵', materialCode: 'BUY-PUMP-MAXPRO', pressureRating: 140, qty: 1, sourceType: 'BUY' },
            { partName: '高频高精度压力变送器', materialCode: 'BUY-PT-01', pressureRating: 100, qty: 2, sourceType: 'BUY' }
          ]
        },
        {
          id: 'f_attachment',
          type: 'file_upload',
          label: '技术协议/初期图纸附件',
          field: 'techAttachments',
          accept: '.pdf,.dwg,.step,.zip,.png,.jpg',
          span: 24
        }
      ]
    }
  },
  {
    key: 'tpl_plm_ecn_notice',
    form_code: 'FORM_PLM_ECN_NOTICE',
    form_name: 'PLM 工程变更通知单 (ECN)',
    category: 'PLM',
    form_type: 'SYSTEM',
    description: 'PLM 研发工程变更与图纸图号版本升版评审、受影响物料及在制库存处置通知',
    icon: 'Share',
    version: 'V1.0',
    status: 'PUBLISHED',
    form_schema: {
      formConfig: {
        labelPosition: 'right',
        labelWidth: 130,
        size: 'default',
        gutter: 20
      },
      fields: [
        {
          id: 'f_ecn_no',
          type: 'input',
          label: 'ECN 单号',
          field: 'ecnNo',
          defaultValue: 'ECN-202608-001',
          required: true,
          span: 12
        },
        {
          id: 'f_ecn_title',
          type: 'input',
          label: '变更主题',
          field: 'ecnTitle',
          defaultValue: '高压阀块密封槽由 O 型圈改为梯形组合密封圈',
          required: true,
          span: 12
        },
        {
          id: 'f_change_level',
          type: 'select',
          label: '变更等级',
          field: 'changeLevel',
          options: [
            { label: 'A级: 涉及外形尺寸/安装接口/核心性能', value: 'LEVEL_A' },
            { label: 'B级: 涉及内部材质/加工工艺/不影响接口', value: 'LEVEL_B' },
            { label: 'C级: 图纸尺寸标注规范/错别字修正', value: 'LEVEL_C' }
          ],
          defaultValue: 'LEVEL_A',
          required: true,
          span: 12
        },
        {
          id: 'f_change_reason',
          type: 'select',
          label: '变更原因分类',
          field: 'changeReason',
          options: [
            { label: '打压质检渗漏质量改进', value: 'QUALITY' },
            { label: '客户现场非标需求变更', value: 'CUSTOMER' },
            { label: '五轴机加工艺降本优化', value: 'COST_REDUCTION' },
            { label: '关键元器件停产替代', value: 'REPLACEMENT' }
          ],
          defaultValue: 'QUALITY',
          required: true,
          span: 12
        },
        {
          id: 'f_applicant',
          type: 'user_select',
          label: '申请工程师',
          field: 'applicant',
          defaultValue: '王工',
          required: true,
          span: 12
        },
        {
          id: 'f_effective_date',
          type: 'date_picker',
          label: '生效实施日期',
          field: 'effectiveDate',
          defaultValue: '2026-09-01',
          required: true,
          span: 12
        },
        {
          id: 'f_subtable_materials',
          type: 'sub_table',
          label: '受影响物料及在制库存处置方案',
          field: 'affectedMaterials',
          span: 24,
          columns: [
            { field: 'materialCode', title: '物料编码', type: 'input', required: true, width: '180px' },
            { field: 'oldVersion', title: '原版本', type: 'input', required: true, width: '100px' },
            { field: 'newVersion', title: '新版本', type: 'input', required: true, width: '100px' },
            { field: 'stockQty', title: '当前库存', type: 'number', width: '110px' },
            { field: 'disposition', title: '在制/库存处置', type: 'select', options: [{ label: '自然消耗完毕后切换', value: 'USE_UP' }, { label: '立即报废处理', value: 'SCRAP' }, { label: '返工修整密封槽', value: 'REWORK' }], width: '180px' }
          ],
          defaultValue: [
            { materialCode: 'MFG-VB-001', oldVersion: 'V1.0', newVersion: 'V1.1', stockQty: 8, disposition: 'REWORK' }
          ]
        },
        {
          id: 'f_detail_desc',
          type: 'textarea',
          label: '变更详细说明及验证结果',
          field: 'detailDesc',
          rows: 3,
          defaultValue: '在 70MPa 打压保压 30 分钟连续测试中，原 O 型圈在第 18 分钟出现微渗漏（压降 0.4MPa）。变更为梯形四氟组合密封圈后，经 105MPa 超压 1.5 倍爆破验证，无任何渗漏，保压压降 < 0.05MPa。',
          span: 24
        }
      ]
    }
  },
  {
    key: 'tpl_mes_pressure_qc',
    form_code: 'FORM_MES_PRESSURE_QC',
    form_name: '70MPa 气驱智能液压爆破出厂质检单',
    category: 'MES',
    form_type: 'SYSTEM',
    description: 'MES 车间设备总装下线打压试验与出厂校验证书质检记录表',
    icon: 'Compass',
    version: 'V1.0',
    status: 'PUBLISHED',
    form_schema: {
      formConfig: {
        labelPosition: 'right',
        labelWidth: 130,
        size: 'default',
        gutter: 20
      },
      fields: [
        {
          id: 'f_qc_no',
          type: 'input',
          label: '检验单号',
          field: 'qcNo',
          defaultValue: 'QC-PTE-20260828-01',
          required: true,
          span: 12
        },
        {
          id: 'f_serial_no',
          type: 'input',
          label: '设备出厂铭牌号',
          field: 'serialNo',
          defaultValue: 'SN-2026-PTE-008',
          required: true,
          span: 12
        },
        {
          id: 'f_tester',
          type: 'user_select',
          label: '打压质检员',
          field: 'tester',
          defaultValue: '赵主管',
          required: true,
          span: 12
        },
        {
          id: 'f_qc_date',
          type: 'date_picker',
          label: '试验检验日期',
          field: 'qcDate',
          defaultValue: '2026-08-28',
          required: true,
          span: 12
        },
        {
          id: 'f_target_bar',
          type: 'number',
          label: '目标打压值(MPa)',
          field: 'targetPressure',
          defaultValue: 70.0,
          min: 0,
          max: 200,
          step: 5,
          precision: 1,
          required: true,
          span: 8
        },
        {
          id: 'f_actual_bar',
          type: 'number',
          label: '实测峰值(MPa)',
          field: 'actualPeakPressure',
          defaultValue: 70.8,
          min: 0,
          max: 200,
          step: 0.1,
          precision: 2,
          required: true,
          span: 8
        },
        {
          id: 'f_pressure_drop',
          type: 'number',
          label: '保压压降(MPa)',
          field: 'pressureDrop',
          defaultValue: 0.08,
          min: 0,
          max: 10,
          step: 0.01,
          precision: 2,
          required: true,
          span: 8
        },
        {
          id: 'f_qc_result',
          type: 'select',
          label: '打压质检总判定',
          field: 'qcResult',
          options: [
            { label: '合格 (PASS - 允许出厂交付)', value: 'PASS' },
            { label: '不合格 (FAIL - 需返工排查)', value: 'FAIL' },
            { label: '降级让步接收 (CONCESSION)', value: 'CONCESSION' }
          ],
          defaultValue: 'PASS',
          required: true,
          span: 12
        },
        {
          id: 'f_cert_no',
          type: 'input',
          label: '校验证书编号',
          field: 'certNo',
          defaultValue: 'CERT-2026-HQ-70MPA',
          span: 12
        },
        {
          id: 'f_qc_notes',
          type: 'textarea',
          label: '质检结论与观察记录',
          field: 'qcNotes',
          rows: 3,
          defaultValue: '各高压管路接头与阀块密封面无渗漏、无结构变形；保压 180 秒压降 0.08MPa（标准要求 <= 0.2MPa），判定出厂检验合格。',
          span: 24
        }
      ]
    }
  },
  {
    key: 'tpl_erp_vehicle_apply',
    form_code: 'FORM_ERP_VEHICLE_APPLY',
    form_name: 'ERP 公司车辆用车申请单 (对标钉钉氚云)',
    category: 'ERP',
    form_type: 'SYSTEM',
    description: '覆盖 3 辆货车（5吨/10吨/微货）与 3 辆小车（比亚迪-秦/理想-ONE/奥迪-A6L）的申请、主管审批、党政办核准、物保部派车与门卫核签全 27 字段模板',
    icon: 'Van',
    version: 'V1.0',
    status: 'PUBLISHED',
    form_schema: {
      formConfig: {
        labelPosition: 'right',
        labelWidth: 140,
        size: 'default',
        gutter: 20
      },
      fields: [
        { id: 'f_veh_div1', type: 'divider', label: '一、用车申请单', span: 24 },
        { id: 'f_veh_apply_no', type: 'input', label: '申请单号', field: 'apply_no', placeholder: '系统自动生成 (自 CG202611845 起步)', disabled: true, span: 12 },
        { id: 'f_veh_created_time', type: 'input', label: '申请时间', field: 'created_at', placeholder: '提交时自动记录', disabled: true, span: 12 },
        { id: 'f_veh_applicant', type: 'user_select', label: '用车人', field: 'applicant_name', required: true, span: 12 },
        { id: 'f_veh_dept', type: 'organize_select', label: '用车部门', field: 'department_name', required: true, span: 12 },
        {
          id: 'f_veh_passengers',
          type: 'select',
          label: '用车人数',
          field: 'passenger_count',
          options: [
            { label: '1人', value: '1人' },
            { label: '2人', value: '2人' },
            { label: '3人', value: '3人' },
            { label: '4人', value: '4人' },
            { label: '5人', value: '5人' },
            { label: '5人以上', value: '5人以上' },
            { label: '仅驾驶员', value: '仅驾驶员' }
          ],
          defaultValue: '1人',
          required: true,
          span: 12
        },
        { id: 'f_veh_companions', type: 'user_select', label: '随车人员', field: 'companions', placeholder: '若有随车同行人员，必填', span: 12 },
        {
          id: 'f_veh_reason',
          type: 'select',
          label: '用车事由',
          field: 'apply_reason',
          options: [
            { label: '行政公差', value: '行政公差' },
            { label: '采购外协', value: '采购外协' },
            { label: '会议学习', value: '会议学习' },
            { label: '人员接送', value: '人员接送' },
            { label: '维修调试', value: '维修调试' },
            { label: '产品配送', value: '产品配送' },
            { label: '其它', value: '其它' }
          ],
          defaultValue: '行政公差',
          required: true,
          span: 12
        },
        { id: 'f_veh_other_reason', type: 'textarea', label: '其它事由', field: 'other_reason', placeholder: '用车事由选择“其它”时填写', rows: 2, span: 12 },
        {
          id: 'f_veh_trip_type',
          type: 'radio',
          label: '行程类型',
          field: 'trip_type',
          options: [
            { label: '单程', value: '单程' },
            { label: '往返', value: '往返' }
          ],
          defaultValue: '往返',
          required: true,
          span: 12
        },
        {
          id: 'f_veh_req_type',
          type: 'radio',
          label: '拟申请车型',
          field: 'requested_car_type',
          options: [
            { label: '小车', value: '小车' },
            { label: '微货', value: '微货' },
            { label: '货车(5吨)', value: '货车(5吨)' },
            { label: '货车(10吨)', value: '货车(10吨)' }
          ],
          defaultValue: '小车',
          required: true,
          span: 12
        },
        { id: 'f_veh_start_time', type: 'date_picker', label: '计划用车时间', field: 'planned_start_time', dateType: 'datetime', format: 'YYYY-MM-DD HH:mm', required: true, span: 12 },
        { id: 'f_veh_return_time', type: 'date_picker', label: '计划返回时间', field: 'planned_return_time', dateType: 'datetime', format: 'YYYY-MM-DD HH:mm', span: 12 },
        { id: 'f_veh_dest', type: 'input', label: '目的地(省-市-县)', field: 'destination_region', placeholder: '如：四川省-成都市-龙泉驿区', required: true, span: 12 },
        { id: 'f_veh_addr', type: 'textarea', label: '详细地址', field: 'detailed_address', placeholder: '请填写具体地址，如：单位名称', rows: 2, required: true, span: 12 },
        { id: 'f_veh_div2', type: 'divider', label: '二、审批意见', span: 24 },
        { id: 'f_veh_dept_op', type: 'textarea', label: '用车部门意见', field: 'dept_opinion', rows: 2, span: 12 },
        {
          id: 'f_veh_urgency',
          type: 'select',
          label: '用车等级',
          field: 'urgency_level',
          options: [
            { label: '常规用车（预约固定，按时发车）', value: '常规用车（预约固定，按时发车）' },
            { label: '紧急用车（及时响应，优先安排）', value: '紧急用车（及时响应，优先安排）' },
            { label: '弹性用车（可拼可改，灵活调配）', value: '弹性用车（可拼可改，灵活调配）' }
          ],
          span: 12
        },
        { id: 'f_veh_party_op', type: 'textarea', label: '党政办意见', field: 'party_office_opinion', rows: 2, span: 12 },
        { id: 'f_veh_log_op', type: 'textarea', label: '物保部意见', field: 'logistics_opinion', rows: 2, span: 12 },
        { id: 'f_veh_div3', type: 'divider', label: '三、车辆分配', span: 24 },
        { id: 'f_veh_driver', type: 'user_select', label: '驾驶员', field: 'driver_name', span: 8 },
        {
          id: 'f_veh_car',
          type: 'select',
          label: '车辆',
          field: 'vehicle_name',
          options: [
            { label: '货车(5吨)', value: '货车(5吨)' },
            { label: '货车(10吨)', value: '货车(10吨)' },
            { label: '微货', value: '微货' },
            { label: '比亚迪-秦', value: '比亚迪-秦' },
            { label: '理想-ONE', value: '理想-ONE' },
            { label: '奥迪-A6L', value: '奥迪-A6L' }
          ],
          span: 8
        },
        {
          id: 'f_veh_dispatch',
          type: 'radio',
          label: '车辆调配',
          field: 'dispatch_mode',
          options: [
            { label: '单独用车', value: '单独用车' },
            { label: '合并用车', value: '合并用车' }
          ],
          span: 8
        },
        { id: 'f_veh_div4', type: 'divider', label: '四、门卫室核签', span: 24 },
        { id: 'f_veh_out_time', type: 'date_picker', label: '车辆外出时间', field: 'actual_out_time', dateType: 'datetime', format: 'YYYY-MM-DD HH:mm', span: 8 },
        { id: 'f_veh_no_out', type: 'radio', label: '无外出记录', field: 'no_out_record', options: [{ label: '当日未从公司出发', value: '当日未从公司出发' }], span: 8 },
        { id: 'f_veh_temp', type: 'radio', label: '临时情况', field: 'temp_situation', options: [{ label: '当日未按计划出行', value: '当日未按计划出行' }], span: 8 },
        { id: 'f_veh_ret_time', type: 'date_picker', label: '车辆返回时间', field: 'actual_return_time', dateType: 'datetime', format: 'YYYY-MM-DD HH:mm', span: 12 },
        { id: 'f_veh_no_ret', type: 'radio', label: '无返回记录', field: 'no_return_record', options: [{ label: '当日未返回公司', value: '当日未返回公司' }], span: 12 },
        { id: 'f_veh_special', type: 'textarea', label: '特殊情况说明（理想-ONE除外）', field: 'special_explanation', placeholder: '车辆无"外出"或"返回"记录时填写', rows: 2, span: 24 }
      ]
    }
  }
]
