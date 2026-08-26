<template>
  <el-dialog
    v-model="visible"
    title="选择企业员工"
    width="860px"
    top="6vh"
    destroy-on-close
    append-to-body
    class="user-select-dialog"
  >
    <div class="user-select-container">
      <!-- 左侧组织架构树 -->
      <div class="select-org-aside">
        <div class="aside-title">
          <el-icon><OfficeBuilding /></el-icon>
          <span>组织架构</span>
        </div>
        <div class="aside-search">
          <el-input
            v-model="orgSearchText"
            placeholder="搜索部门"
            prefix-icon="Search"
            size="small"
            clearable
          />
        </div>
        <div class="aside-tree">
          <el-scrollbar>
            <el-tree
              ref="orgTreeRef"
              :data="orgTreeData"
              :props="{ label: 'name', children: 'children' }"
              node-key="id"
              default-expand-all
              highlight-current
              :filter-node-method="filterOrgNode"
              @node-click="handleOrgNodeClick"
            >
              <template #default="{ data }">
                <span class="custom-org-node">
                  <el-icon v-if="data.category === 'COMPANY'"><OfficeBuilding /></el-icon>
                  <el-icon v-else-if="data.category === 'WORKSHOP'"><Box /></el-icon>
                  <el-icon v-else><Folder /></el-icon>
                  <span class="node-name">{{ data.name }}</span>
                </span>
              </template>
            </el-tree>
          </el-scrollbar>
        </div>
      </div>

      <!-- 右侧员工筛选与表格 -->
      <div class="select-user-main">
        <div class="filter-header">
          <el-input
            v-model="keyword"
            placeholder="搜索姓名 / 工号 / 手机"
            prefix-icon="Search"
            clearable
            style="width: 240px;"
            @keyup.enter="fetchUsers"
            @clear="fetchUsers"
          />
          <el-button type="primary" size="small" @click="fetchUsers">
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <span v-if="selectedOrg" class="current-dept-tip">
            部门: <b>{{ selectedOrg.name }}</b>
            <el-link type="primary" :underline="false" style="margin-left: 6px;" @click="clearDeptFilter">查看全部</el-link>
          </span>
        </div>

        <el-table
          ref="userTableRef"
          :data="userList"
          v-loading="loading"
          border
          stripe
          height="320"
          row-key="id"
          @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="45" align="center" />
          <el-table-column prop="name" label="姓名" width="120">
            <template #default="{ row }">
              <span style="font-weight: 600;">{{ row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="username" label="工号" width="130" />
          <el-table-column prop="organize_name" label="所属部门" min-width="140" />
          <el-table-column prop="position_name" label="岗位" width="120" />
          <el-table-column prop="mobile" label="手机号" width="120" />
        </el-table>

        <div class="pagination-box">
          <el-pagination
            v-model:current-page="page"
            v-model:page-size="size"
            :page-sizes="[10, 20, 50]"
            layout="total, prev, pager, next"
            :total="total"
            small
            @size-change="fetchUsers"
            @current-change="fetchUsers"
          />
        </div>

        <!-- 底部已选人员预览 -->
        <div class="selected-preview-bar">
          <div class="preview-label">已选择 ({{ selectedUsers.length }} 人):</div>
          <div class="preview-tags">
            <el-tag
              v-for="u in selectedUsers"
              :key="u.id"
              closable
              size="small"
              type="primary"
              style="margin: 2px 4px;"
              @close="removeSelectedUser(u.id)"
            >
              {{ u.name }}
            </el-tag>
            <span v-if="selectedUsers.length === 0" style="color: #909399; font-size: 12px;">暂未选择人员</span>
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" :disabled="selectedUsers.length === 0" @click="handleConfirm">
          确定选择 ({{ selectedUsers.length }})
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import api from '@/api'

const props = defineProps<{
  multiple?: boolean
}>()

const emit = defineEmits<{
  (e: 'confirm', users: any[]): void
}>()

const visible = ref(false)
const loading = ref(false)
const orgSearchText = ref('')
const keyword = ref('')
const page = ref(1)
const size = ref(10)
const total = ref(0)

const orgTreeData = ref<any[]>([])
const selectedOrg = ref<any>(null)
const userList = ref<any[]>([])
const selectedUsers = ref<any[]>([])
const orgTreeRef = ref()
const userTableRef = ref()

const open = (initialSelectedIds: number[] = []) => {
  visible.value = true
  keyword.value = ''
  selectedOrg.value = null
  page.value = 1
  selectedUsers.value = []
  fetchOrgTree()
  fetchUsers()
}

const fetchOrgTree = async () => {
  try {
    const res = await api.get('/organizes/tree')
    orgTreeData.value = res || []
  } catch (e) {
    console.error(e)
  }
}

const fetchUsers = async () => {
  loading.value = true
  try {
    const params: any = {
      page: page.value,
      size: size.value
    }
    if (selectedOrg.value) params.organize_id = selectedOrg.value.id
    if (keyword.value.trim()) params.keyword = keyword.value.trim()

    const res = await api.get('/users', { params })
    if (res) {
      userList.value = res.items || []
      total.value = res.total || 0
    }
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

watch(orgSearchText, (val) => {
  orgTreeRef.value?.filter(val)
})

const filterOrgNode = (value: string, data: any) => {
  if (!value) return true
  return data.name.includes(value)
}

const handleOrgNodeClick = (data: any) => {
  selectedOrg.value = data
  page.value = 1
  fetchUsers()
}

const clearDeptFilter = () => {
  selectedOrg.value = null
  page.value = 1
  fetchUsers()
}

const handleSelectionChange = (rows: any[]) => {
  // 合并已选人员去重
  const map = new Map()
  selectedUsers.value.forEach(u => map.set(u.id, u))
  rows.forEach(u => map.set(u.id, u))
  selectedUsers.value = Array.from(map.values())
}

const removeSelectedUser = (uid: number) => {
  selectedUsers.value = selectedUsers.value.filter(u => u.id !== uid)
}

const handleConfirm = () => {
  emit('confirm', selectedUsers.value)
  visible.value = false
}

defineExpose({
  open
})
</script>

<style scoped>
.user-select-container {
  display: flex;
  height: 460px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  overflow: hidden;
}

.select-org-aside {
  width: 240px;
  border-right: 1px solid #ebeef5;
  background: #fafafa;
  display: flex;
  flex-direction: column;
}

.aside-title {
  height: 38px;
  padding: 0 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  font-size: 13px;
  border-bottom: 1px solid #ebeef5;
  background: #f5f7fa;
}

.aside-search {
  padding: 8px;
  border-bottom: 1px solid #ebeef5;
}

.aside-tree {
  flex: 1;
  padding: 6px 4px;
  overflow: hidden;
}

.custom-org-node {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}

.select-user-main {
  flex: 1;
  padding: 12px;
  display: flex;
  flex-direction: column;
  background: #fff;
}

.filter-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.current-dept-tip {
  margin-left: auto;
  font-size: 12px;
  color: #606266;
}

.pagination-box {
  display: flex;
  justify-content: flex-end;
  margin-top: 8px;
}

.selected-preview-bar {
  margin-top: 10px;
  background: #f8f9fa;
  border: 1px dashed #dcdfe6;
  border-radius: 6px;
  padding: 6px 10px;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  min-height: 48px;
}

.preview-label {
  font-size: 12px;
  font-weight: 600;
  color: #606266;
  white-space: nowrap;
  margin-top: 2px;
}

.preview-tags {
  flex: 1;
  display: flex;
  flex-wrap: wrap;
  max-height: 52px;
  overflow-y: auto;
}
</style>
