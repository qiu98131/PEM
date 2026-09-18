<template>
  <div class="work-center-container">
    <el-card
      shadow="never"
      class="main-card"
    >
      <div class="action-bar">
        <div class="left-actions">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索工作中心编码 / 名称..."
            prefix-icon="Search"
            clearable
            style="width: 260px;"
            @keyup.enter="fetchWorkCenters"
            @clear="fetchWorkCenters"
          />
          <el-select
            v-model="filterWorkshop"
            placeholder="所属车间"
            clearable
            style="width: 140px;"
            @change="fetchWorkCenters"
          >
            <el-option
              label="机加一车间"
              value="机加一车间"
            />
            <el-option
              label="机加二车间"
              value="机加二车间"
            />
            <el-option
              label="总装集成车间"
              value="总装集成车间"
            />
            <el-option
              label="高压试验中心"
              value="高压试验中心"
            />
          </el-select>
          <el-select
            v-model="filterType"
            placeholder="工位类型"
            clearable
            style="width: 150px;"
            @change="fetchWorkCenters"
          >
            <el-option
              label="数控机加 (MACHINING)"
              value="MACHINING"
            />
            <el-option
              label="总装部装 (ASSEMBLY)"
              value="ASSEMBLY"
            />
            <el-option
              label="电气控制 (ELECTRICAL)"
              value="ELECTRICAL"
            />
            <el-option
              label="高压测试 (TESTING)"
              value="TESTING"
            />
            <el-option
              label="组焊焊接 (WELDING)"
              value="WELDING"
            />
          </el-select>
          <el-button
            type="primary"
            plain
            @click="fetchWorkCenters"
          >
            <el-icon><Refresh /></el-icon> 查询
          </el-button>
        </div>
        <div class="right-actions">
          <el-button
            type="primary"
            @click="openCreateDialog"
          >
            <el-icon><Plus /></el-icon> 新增工作中心 (工位)
          </el-button>
        </div>
      </div>

      <el-table
        v-loading="loading"
        :data="workCenterList"
        border
        stripe
        style="width: 100%; margin-top: 14px;"
      >
        <el-table-column
          prop="center_code"
          label="工位/工作中心编码"
          width="180"
          fixed="left"
        >
          <template #default="{ row }">
            <span style="font-weight: bold; font-family: monospace;">{{ row.center_code }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="center_name"
          label="工作中心名称"
          min-width="180"
        />
        <el-table-column
          prop="workshop"
          label="所属车间"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              type="info"
              size="small"
            >
              {{ row.workshop }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="work_center_type"
          label="工位类别"
          width="140"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getTypeTag(row.work_center_type)"
              size="small"
            >
              {{ formatType(row.work_center_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="capacity_hours_per_day"
          label="单日额定产能"
          width="130"
          align="right"
        >
          <template #default="{ row }">
            <span>{{ row.capacity_hours_per_day }} 小时/天</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="default_operator_name"
          label="责任工位长"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            {{ row.default_operator_name || '孙班长' }}
          </template>
        </el-table-column>
        <el-table-column
          prop="location_desc"
          label="厂区物理位置"
          min-width="160"
        >
          <template #default="{ row }">
            {{ row.location_desc || '-' }}
          </template>
        </el-table-column>
        <el-table-column
          prop="status"
          label="运行状态"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="row.status === 1 ? 'success' : 'danger'"
              size="small"
            >
              {{ row.status === 1 ? '在用有效' : '停机维护' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="160"
          fixed="right"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              size="small"
              type="primary"
              link
              @click="openEditDialog(row)"
            >
              编辑
            </el-button>
            <el-button
              size="small"
              type="danger"
              link
              @click="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增/编辑 Dialog -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑工作中心 (工位)' : '新增工作中心 (ISA-95 Work Center)'"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="formRules"
        label-width="130px"
      >
        <el-form-item
          label="工作中心编码"
          prop="center_code"
        >
          <el-input
            v-model="form.center_code"
            :disabled="isEdit"
            placeholder="如 WC-MACH-01, WC-ASSY-01"
          />
        </el-form-item>
        <el-form-item
          label="工作中心名称"
          prop="center_name"
        >
          <el-input
            v-model="form.center_name"
            placeholder="如 数控卧加切削单元-01"
          />
        </el-form-item>
        <el-form-item
          label="所属车间"
          prop="workshop"
        >
          <el-select
            v-model="form.workshop"
            style="width: 100%;"
          >
            <el-option
              label="机加一车间"
              value="机加一车间"
            />
            <el-option
              label="机加二车间"
              value="机加二车间"
            />
            <el-option
              label="总装集成车间"
              value="总装集成车间"
            />
            <el-option
              label="高压试验中心"
              value="高压试验中心"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          label="工位类别"
          prop="work_center_type"
        >
          <el-select
            v-model="form.work_center_type"
            style="width: 100%;"
          >
            <el-option
              label="数控机加 (MACHINING)"
              value="MACHINING"
            />
            <el-option
              label="总装部装 (ASSEMBLY)"
              value="ASSEMBLY"
            />
            <el-option
              label="电气控制 (ELECTRICAL)"
              value="ELECTRICAL"
            />
            <el-option
              label="高压测试 (TESTING)"
              value="TESTING"
            />
            <el-option
              label="组焊焊接 (WELDING)"
              value="WELDING"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="单日额定工时(h)">
          <el-input-number
            v-model="form.capacity_hours_per_day"
            :min="1"
            :max="24"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="责任工位长">
          <el-input
            v-model="form.default_operator_name"
            placeholder="如 陈班长"
          />
        </el-form-item>
        <el-form-item label="车间物理位置">
          <el-input
            v-model="form.location_desc"
            placeholder="如 1号厂房A区3号位"
          />
        </el-form-item>
        <el-form-item label="工位运行状态">
          <el-radio-group v-model="form.status">
            <el-radio :label="1">
              有效在用
            </el-radio>
            <el-radio :label="0">
              停用维护
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="资质与技能要求">
          <el-input
            v-model="form.notes"
            type="textarea"
            :rows="2"
            placeholder="如 需持有高压特种作业操作证..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="saving"
          @click="submitForm"
        >
          确定保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import api from '@/api'

const loading = ref(false)
const workCenterList = ref<any[]>([])
const searchKeyword = ref('')
const filterWorkshop = ref('')
const filterType = ref('')

const fetchWorkCenters = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/mes/work-centers', {
      params: {
        keyword: searchKeyword.value || undefined,
        workshop: filterWorkshop.value || undefined,
        center_type: filterType.value || undefined,
      },
    })
    const data = Array.isArray(res) ? res : (res?.data || [])
    workCenterList.value = data
  } catch (e) {
    ElMessage.error('加载工作中心列表失败')
  } finally {
    loading.value = false
  }
}

// 新增/编辑
const dialogVisible = ref(false)
const isEdit = ref(false)
const currentId = ref<number | null>(null)
const saving = ref(false)
const formRef = ref<FormInstance>()
const form = reactive({
  center_code: '',
  center_name: '',
  workshop: '机加车间',
  work_center_type: 'MACHINING',
  capacity_hours_per_day: 16.0,
  default_operator_name: '',
  location_desc: '',
  status: 1,
  notes: '',
})

const formRules: FormRules = {
  center_code: [{ required: true, message: '请输入工作中心编码', trigger: 'blur' }],
  center_name: [{ required: true, message: '请输入工作中心名称', trigger: 'blur' }],
  workshop: [{ required: true, message: '请选择所属车间', trigger: 'change' }],
  work_center_type: [{ required: true, message: '请选择工位类别', trigger: 'change' }],
}

const openCreateDialog = () => {
  isEdit.value = false
  currentId.value = null
  form.center_code = `WC-MACH-${Math.floor(Math.random() * 90 + 10)}`
  form.center_name = ''
  form.workshop = '机加一车间'
  form.work_center_type = 'MACHINING'
  form.capacity_hours_per_day = 16.0
  form.default_operator_name = ''
  form.location_desc = ''
  form.status = 1
  form.notes = ''
  dialogVisible.value = true
}

const openEditDialog = (row: any) => {
  isEdit.value = true
  currentId.value = row.id
  Object.assign(form, row)
  dialogVisible.value = true
}

const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      if (isEdit.value && currentId.value) {
        await api.put(`/mes/work-centers/${currentId.value}`, form)
        ElMessage.success('工作中心更新成功')
      } else {
        await api.post('/mes/work-centers', form)
        ElMessage.success('工作中心创建成功')
      }
      dialogVisible.value = false
      fetchWorkCenters()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '保存失败')
    } finally {
      saving.value = false
    }
  })
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定删除工作中心 [${row.center_code} ${row.center_name}] 吗？`, '删除确认', {
    type: 'warning',
  }).then(async () => {
    try {
      await api.delete(`/mes/work-centers/${row.id}`)
      ElMessage.success('删除成功')
      fetchWorkCenters()
    } catch (e) {
      ElMessage.error('删除失败')
    }
  })
}

const formatType = (type: string) => {
  const map: Record<string, string> = {
    MACHINING: '数控机加',
    ASSEMBLY: '总装部装',
    ELECTRICAL: '电气控制',
    TESTING: '高压测试',
    WELDING: '组焊焊接',
  }
  return map[type] || type
}

const getTypeTag = (type: string) => {
  const map: Record<string, any> = {
    MACHINING: 'primary',
    ASSEMBLY: 'success',
    ELECTRICAL: 'warning',
    TESTING: 'danger',
    WELDING: 'info',
  }
  return map[type] || ''
}

onMounted(() => {
  fetchWorkCenters()
})
</script>

<style scoped>
.work-center-container {
  padding: 16px;
  background-color: #f5f7fa;
  min-height: calc(100vh - 100px);
}
.main-card {
  border-radius: 8px;
}
.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}
.left-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
</style>
