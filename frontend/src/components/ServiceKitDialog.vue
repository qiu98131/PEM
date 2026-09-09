<template>
  <el-dialog
    v-model="visible"
    title="📦 标准化维保服务配件包管理 (Service Kits Master)"
    width="920px"
    destroy-on-close
    :close-on-click-modal="false"
  >
    <div class="kits-container">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px;">
        <span style="font-size: 13px; color: #606266;">
          按标准工时周期预制保养服务配件套餐包（如300h密封小修包、800h中修包），一键组合核心易损耗材并统一定价。
        </span>
        <el-button
          type="primary"
          size="small"
          @click="openCreate"
        >
          + 新建维保套餐包
        </el-button>
      </div>

      <el-table
        v-loading="loading"
        :data="kits"
        border
        size="small"
        style="width: 100%;"
      >
        <el-table-column
          prop="kit_code"
          label="配件包编码"
          width="160"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <b>{{ row.kit_code }}</b>
          </template>
        </el-table-column>
        <el-table-column
          prop="kit_name"
          label="维保包名称"
          min-width="180"
          show-overflow-tooltip
        />
        <el-table-column
          prop="maintenance_level"
          label="维保级别"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="row.maintenance_level === 'MINOR' ? 'success' : (row.maintenance_level === 'MEDIUM' ? 'warning' : 'danger')"
              size="small"
            >
              {{ row.maintenance_level === 'MINOR' ? '一级小修' : (row.maintenance_level === 'MEDIUM' ? '二级中修' : '三级大修') }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="interval_hours"
          label="建议周期"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            {{ row.interval_hours }} 小时
          </template>
        </el-table-column>
        <el-table-column
          prop="suggested_price"
          label="官方售价"
          width="110"
          align="right"
        >
          <template #default="{ row }">
            ¥ {{ Number(row.suggested_price || 0).toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column
          label="包含零件数"
          width="95"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              type="info"
            >
              {{ row.items?.length || 0 }} 项
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="130"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="openEdit(row)"
            >
              编辑
            </el-button>
            <el-button
              link
              type="danger"
              size="small"
              @click="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 编辑 / 新建对话框 -->
      <el-dialog
        v-model="editVisible"
        :title="isEdit ? '编辑维保服务包' : '新建标准化维保配件包'"
        width="650px"
        append-to-body
        :close-on-click-modal="false"
      >
        <el-form
          :model="form"
          label-width="110px"
          size="small"
        >
          <el-form-item
            label="维保包编码"
            required
          >
            <el-input
              v-model="form.kit_code"
              :disabled="isEdit"
              placeholder="如：KIT-SEAL-300H"
            />
          </el-form-item>
          <el-form-item
            label="维保包名称"
            required
          >
            <el-input
              v-model="form.kit_name"
              placeholder="如：70MPa全套密封小修保养包"
            />
          </el-form-item>
          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="维保级别">
                <el-select
                  v-model="form.maintenance_level"
                  style="width: 100%;"
                >
                  <el-option
                    label="一级小修 (MINOR)"
                    value="MINOR"
                  />
                  <el-option
                    label="二级中修 (MEDIUM)"
                    value="MEDIUM"
                  />
                  <el-option
                    label="三级大修 (MAJOR)"
                    value="MAJOR"
                  />
                  <el-option
                    label="专项维修 (SPECIAL)"
                    value="SPECIAL"
                  />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="推荐周期(h)">
                <el-input-number
                  v-model="form.interval_hours"
                  :min="10"
                  :step="50"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="官方指导售价">
            <el-input-number
              v-model="form.suggested_price"
              :min="0"
              :precision="2"
              style="width: 100%;"
            />
          </el-form-item>
          <el-form-item label="套装说明">
            <el-input
              v-model="form.description"
              type="textarea"
              :rows="3"
              placeholder="套装包含内容与更换工况指引"
            />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="editVisible = false">
            取消
          </el-button>
          <el-button
            type="primary"
            :loading="saving"
            @click="handleSave"
          >
            保存
          </el-button>
        </template>
      </el-dialog>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const visible = ref(false)
const loading = ref(false)
const kits = ref<any[]>([])

const editVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const currentKitId = ref<number | null>(null)

const form = reactive({
  kit_code: '',
  kit_name: '',
  maintenance_level: 'MINOR',
  interval_hours: 300,
  suggested_price: 0,
  description: ''
})

const open = () => {
  visible.value = true
  loadKits()
}

const loadKits = async () => {
  loading.value = true
  try {
    const res = await api.get('/service-kits')
    kits.value = res || []
  } catch (err: any) {
    ElMessage.error(err.message || '加载维保包列表失败')
  } finally {
    loading.value = false
  }
}

const openCreate = () => {
  isEdit.value = false
  currentKitId.value = null
  form.kit_code = ''
  form.kit_name = ''
  form.maintenance_level = 'MINOR'
  form.interval_hours = 300
  form.suggested_price = 0
  form.description = ''
  editVisible.value = true
}

const openEdit = (row: any) => {
  isEdit.value = true
  currentKitId.value = row.id
  form.kit_code = row.kit_code
  form.kit_name = row.kit_name
  form.maintenance_level = row.maintenance_level || 'MINOR'
  form.interval_hours = row.interval_hours || 300
  form.suggested_price = row.suggested_price || 0
  form.description = row.description || ''
  editVisible.value = true
}

const handleSave = async () => {
  if (!form.kit_code.trim() || !form.kit_name.trim()) {
    ElMessage.warning('请输入编码与名称')
    return
  }
  saving.value = true
  try {
    if (isEdit.value && currentKitId.value) {
      await api.put(`/service-kits/${currentKitId.value}`, form)
      ElMessage.success('维保服务包已更新')
    } else {
      await api.post('/service-kits', form)
      ElMessage.success('维保服务包已创建')
    }
    editVisible.value = false
    loadKits()
  } catch (err: any) {
    ElMessage.error(err.message || '保存失败')
  } finally {
    saving.value = false
  }
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定删除维保服务包 [${row.kit_name}] 吗？`, '提示', { type: 'warning' })
    await api.delete(`/service-kits/${row.id}`)
    ElMessage.success('已删除')
    loadKits()
  } catch {}
}

defineExpose({ open })
</script>

<style scoped>
.kits-container {
  min-height: 420px;
}
</style>
