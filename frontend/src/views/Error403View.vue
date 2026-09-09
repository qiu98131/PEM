<template>
  <div class="forbidden-container">
    <el-result
      icon="warning"
      title="403 - 访问受限"
      sub-title="抱歉，您当前登录的账号暂未获得访问此模块或功能的权限。"
    >
      <template #extra>
        <div class="action-buttons">
          <el-button
            type="primary"
            @click="goHome"
          >
            返回生产工作台
          </el-button>
          <el-button
            v-if="canGoBack"
            @click="goBack"
          >
            返回上一页
          </el-button>
        </div>
      </template>
    </el-result>

    <div
      v-if="targetPath"
      class="denied-path-hint"
    >
      尝试访问的目标路径: <code>{{ targetPath }}</code>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()

const targetPath = computed(() => (route.query.from as string) || '')
const canGoBack = computed(() => window.history.length > 1)

const goHome = () => {
  router.push('/')
}

const goBack = () => {
  router.back()
}
</script>

<style scoped>
.forbidden-container {
  min-height: 70vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background-color: #fff;
  border-radius: 8px;
  padding: 40px 20px;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.06);
}

.action-buttons {
  display: flex;
  gap: 16px;
  justify-content: center;
  margin-top: 10px;
}

.denied-path-hint {
  margin-top: 24px;
  font-size: 13px;
  color: #909399;
}

.denied-path-hint code {
  background-color: #f4f4f5;
  padding: 2px 6px;
  border-radius: 4px;
  color: #f56c6c;
}
</style>
