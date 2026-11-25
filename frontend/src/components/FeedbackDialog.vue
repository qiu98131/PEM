<template>
  <el-dialog
    :model-value="modelValue"
    title="系统使用问题反馈与建议"
    :width="isMobile ? '96%' : '680px'"
    top="5vh"
    :close-on-click-modal="false"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div
      class="fb-dialog-body"
      @paste="handlePaste"
    >
      <el-alert
        type="info"
        :closable="false"
        show-icon
        class="fb-top-tip"
      >
        <template #title>
          提报后将发布到「公开反馈池」供全员搜索与 +1，同时自动通过站内信与钉钉通知系统管理员（支持弹窗内直接 <b>Ctrl+V</b> 粘贴截图）。
        </template>
      </el-alert>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="88px"
        label-position="top"
      >
        <div class="fb-grid-3">
          <el-form-item
            label="所属模块"
            prop="module_code"
          >
            <el-select
              v-model="form.module_code"
              style="width: 100%"
            >
              <el-option
                v-for="m in FEEDBACK_MODULE_OPTIONS"
                :key="m.value"
                :label="m.label"
                :value="m.value"
              />
            </el-select>
          </el-form-item>

          <el-form-item
            label="问题分类"
            prop="category"
          >
            <el-select
              v-model="form.category"
              style="width: 100%"
            >
              <el-option
                v-for="c in FEEDBACK_CATEGORY_OPTIONS"
                :key="c.value"
                :label="c.label"
                :value="c.value"
              />
            </el-select>
          </el-form-item>

          <el-form-item
            label="严重程度"
            prop="severity"
          >
            <el-select
              v-model="form.severity"
              style="width: 100%"
            >
              <el-option
                v-for="s in FEEDBACK_SEVERITY_OPTIONS"
                :key="s.value"
                :label="s.label"
                :value="s.value"
              />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item
          label="问题/建议简述"
          prop="title"
        >
          <el-input
            v-model="form.title"
            maxlength="160"
            show-word-limit
            placeholder="一句话概括问题现象，例如：非标订单点确认下单后无响应"
          />
        </el-form-item>

        <!-- 相似问题防重提示 -->
        <div
          v-if="similarItems.length > 0"
          class="fb-similar-box"
        >
          <div class="similar-header">
            <span>发现同模块可能相似的待处理问题（点击 +1 可直接关注，无需重复提报）：</span>
          </div>
          <div
            v-for="item in similarItems"
            :key="item.id"
            class="similar-row"
          >
            <div class="similar-main">
              <el-tag
                size="small"
                effect="plain"
              >
                {{ item.feedback_no }}
              </el-tag>
              <span class="similar-title">{{ item.title }}</span>
            </div>
            <div class="similar-actions">
              <el-button
                size="small"
                :type="item.has_upvoted ? 'primary' : 'default'"
                plain
                @click="handleUpvoteSimilar(item)"
              >
                +1 我也遇到 ({{ item.upvote_count }})
              </el-button>
              <el-button
                size="small"
                link
                type="primary"
                @click="goToFeedbackBoard(item.id)"
              >
                查看详情
              </el-button>
            </div>
          </div>
        </div>

        <el-form-item
          label="详细现象 / 复现步骤 / 优化建议"
          prop="description"
        >
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            maxlength="5000"
            show-word-limit
            placeholder="请说明您点击了哪个按钮、输入了什么数据、期望结果是什么；如有弹窗报错可直接 Ctrl+V 粘贴截图"
          />
        </el-form-item>

        <!-- 截图上传与 Ctrl+V 粘贴区 -->
        <el-form-item :label="`问题截图 (${attachments.length}/${MAX_FEEDBACK_ATTACHMENTS} 张)`">
          <div class="fb-upload-area">
            <el-upload
              action="#"
              :show-file-list="false"
              :http-request="handleCustomUpload"
              :before-upload="handleBeforeUpload"
              accept="image/png,image/jpeg,image/webp,image/gif"
              multiple
            >
              <el-button
                size="small"
                type="primary"
                plain
                :loading="uploading"
                :disabled="attachments.length >= MAX_FEEDBACK_ATTACHMENTS"
              >
                <el-icon><Picture /></el-icon>
                <span>选择截图上传</span>
              </el-button>
            </el-upload>
            <span class="upload-hint">支持 PNG / JPG / WEBP / GIF（单张 ≤ 5MB），也可在窗口内直接 <b>Ctrl+V</b> 粘贴截图</span>
          </div>

          <div
            v-if="attachments.length > 0"
            class="fb-thumb-list"
          >
            <div
              v-for="(att, idx) in attachments"
              :key="att.filename"
              class="fb-thumb-card"
            >
              <el-image
                v-if="thumbUrls[att.url]"
                :src="thumbUrls[att.url]"
                :preview-src-list="previewUrlList"
                :initial-index="idx"
                fit="cover"
                preview-teleported
                class="fb-thumb-img"
              />
              <div
                v-else
                class="fb-thumb-loading"
              >
                加载中...
              </div>
              <el-button
                circle
                size="small"
                type="danger"
                class="fb-thumb-del"
                title="移除截图"
                @click="removeAttachment(idx)"
              >
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </div>
        </el-form-item>

        <!-- 自动采集现场上下文 -->
        <div class="fb-context-card">
          <div class="context-head">
            <el-checkbox v-model="includeContext">
              自动附带当前页面上下文（帮助快速定位问题）
            </el-checkbox>
            <el-checkbox
              v-if="recentErrors.length > 0"
              v-model="includeErrors"
            >
              附带最近 {{ recentErrors.length }} 条接口报错日志
            </el-checkbox>
          </div>
          <div
            v-if="includeContext"
            class="context-meta"
          >
            <span>提报人：{{ authStore.user?.name || '当前员工' }}（{{ currentUserDeptName }}）</span>
            <span>页面：{{ capturedPageTitle }} (<code>{{ capturedPagePath }}</code>)</span>
            <span>终端：{{ authStore.isDingTalk ? '钉钉客户端' : '浏览器' }} / {{ viewportText }}</span>
          </div>
          <div
            v-if="includeContext && includeErrors && recentErrors.length > 0"
            class="context-err-preview"
          >
            最近报错：[{{ recentErrors[0].method }} {{ recentErrors[0].url }}] {{ recentErrors[0].msg }}
          </div>
        </div>
      </el-form>
    </div>

    <template #footer>
      <div class="fb-dialog-footer">
        <el-button
          link
          type="primary"
          @click="goToFeedbackBoard()"
        >
          进入公开反馈池 →
        </el-button>
        <div class="footer-right">
          <el-button @click="emit('update:modelValue', false)">
            取消
          </el-button>
          <el-button
            type="primary"
            :loading="submitting"
            @click="handleSubmit"
          >
            提交并通知管理员
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules, type UploadRequestOptions } from 'element-plus'
import { Close, Picture } from '@element-plus/icons-vue'
import type { FeedbackAttachmentItem } from '@/api/openapi-client'
import { useAuthStore } from '@/stores/auth'
import { useMobile } from '@/composables/useMobile'
import { getRecentApiErrors, type RecentApiError } from '@/api/http'
import {
  extractClipboardImageFiles,
  FEEDBACK_CATEGORY_OPTIONS,
  FEEDBACK_MODULE_OPTIONS,
  FEEDBACK_SEVERITY_OPTIONS,
  feedbackApi,
  inferFeedbackModuleFromPath,
  loadFeedbackImageUrl,
  MAX_FEEDBACK_ATTACHMENTS,
  revokeFeedbackImageUrls,
  validateLocalImageFile,
  type FeedbackCategory,
  type FeedbackItem,
  type FeedbackModuleCode,
  type FeedbackSeverity,
} from '@/api/feedback'

const props = defineProps<{
  modelValue: boolean
  defaultTitle?: string
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', val: boolean): void
  (e: 'submitted', item: FeedbackItem): void
}>()

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const { isMobile } = useMobile()

const formRef = ref<FormInstance>()
const submitting = ref(false)
const uploading = ref(false)

const form = reactive<{
  module_code: FeedbackModuleCode
  category: FeedbackCategory
  severity: FeedbackSeverity
  title: string
  description: string
}>({
  module_code: 'BASE',
  category: 'BUG',
  severity: 'MAJOR',
  title: '',
  description: '',
})

const rules: FormRules = {
  module_code: [{ required: true, message: '请选择所属模块', trigger: 'change' }],
  category: [{ required: true, message: '请选择问题分类', trigger: 'change' }],
  severity: [{ required: true, message: '请选择严重程度', trigger: 'change' }],
  title: [
    { required: true, message: '请简要描述问题标题', trigger: 'blur' },
    { min: 2, max: 160, message: '标题需在 2 到 160 个字之间', trigger: 'blur' },
  ],
  description: [
    { required: true, message: '请填写问题现象或建议详情', trigger: 'blur' },
    { min: 2, max: 5000, message: '描述需在 2 到 5000 个字之间', trigger: 'blur' },
  ],
}

const capturedPagePath = ref('/')
const capturedPageTitle = ref('工作台')
const viewportText = ref('')
const recentErrors = ref<RecentApiError[]>([])
const includeContext = ref(true)
const includeErrors = ref(true)

const attachments = ref<FeedbackAttachmentItem[]>([])
const thumbUrls = reactive<Record<string, string>>({})
const similarItems = ref<FeedbackItem[]>([])
let similarTimer: ReturnType<typeof setTimeout> | null = null

const previewUrlList = computed(() =>
  attachments.value.map((att) => thumbUrls[att.url]).filter((u): u is string => Boolean(u))
)

const currentUserDeptName = computed(() => {
  const orgName = (authStore.user?.organize_name || '').trim()
  if (orgName && orgName !== '-') return orgName
  const deptText = (authStore.user?.department || '').trim()
  if (deptText && deptText !== '-') return deptText
  return '未分配部门'
})

const initDialogContext = () => {
  capturedPagePath.value = route.fullPath || '/'
  capturedPageTitle.value = (route.meta?.title as string) || document.title || '制造管理系统'
  viewportText.value = `${window.innerWidth}×${window.innerHeight}`
  recentErrors.value = getRecentApiErrors()

  form.module_code = inferFeedbackModuleFromPath(route.path)
  form.category = 'BUG'
  form.severity = recentErrors.value.length > 0 ? 'MAJOR' : 'MINOR'
  form.title = props.defaultTitle || ''
  form.description = ''

  includeContext.value = true
  includeErrors.value = recentErrors.value.length > 0

  revokeFeedbackImageUrls(attachments.value.map((a) => a.url))
  attachments.value = []
  similarItems.value = []
  formRef.value?.clearValidate()

  if (form.title.trim().length >= 2) {
    scheduleSimilarLookup()
  }
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      initDialogContext()
    }
  }
)

const scheduleSimilarLookup = () => {
  if (similarTimer) clearTimeout(similarTimer)
  const kw = form.title.trim()
  if (kw.length < 2) {
    similarItems.value = []
    return
  }
  similarTimer = setTimeout(async () => {
    try {
      const res = await feedbackApi.list({
        scope: 'todo',
        module_code: form.module_code,
        keyword: kw,
        sort_by: 'hot',
        page: 1,
        size: 3,
      })
      similarItems.value = res?.items || []
    } catch {
      similarItems.value = []
    }
  }, 350)
}

watch([() => form.title, () => form.module_code], () => {
  if (props.modelValue) {
    scheduleSimilarLookup()
  }
})

const uploadSingleImage = async (file: File) => {
  if (attachments.value.length >= MAX_FEEDBACK_ATTACHMENTS) {
    ElMessage.warning(`最多只能上传 ${MAX_FEEDBACK_ATTACHMENTS} 张截图`)
    return
  }
  const invalidMsg = validateLocalImageFile(file)
  if (invalidMsg) {
    ElMessage.warning(invalidMsg)
    return
  }
  uploading.value = true
  try {
    const uploaded = await feedbackApi.uploadImage(file)
    attachments.value.push(uploaded)
    thumbUrls[uploaded.url] = await loadFeedbackImageUrl(uploaded.url)
    ElMessage.success('截图已附带')
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '截图上传失败')
  } finally {
    uploading.value = false
  }
}

const handleBeforeUpload = (rawFile: File) => {
  const invalidMsg = validateLocalImageFile(rawFile)
  if (invalidMsg) {
    ElMessage.warning(invalidMsg)
    return false
  }
  if (attachments.value.length >= MAX_FEEDBACK_ATTACHMENTS) {
    ElMessage.warning(`最多只能上传 ${MAX_FEEDBACK_ATTACHMENTS} 张截图`)
    return false
  }
  return true
}

const handleCustomUpload = async (options: UploadRequestOptions) => {
  await uploadSingleImage(options.file)
}

const handlePaste = async (event: ClipboardEvent) => {
  const files = extractClipboardImageFiles(event)
  if (files.length === 0) return
  event.preventDefault()
  for (const file of files) {
    await uploadSingleImage(file)
  }
}

const removeAttachment = (idx: number) => {
  const [removed] = attachments.value.splice(idx, 1)
  if (removed?.url) {
    revokeFeedbackImageUrls([removed.url])
    delete thumbUrls[removed.url]
  }
}

const handleUpvoteSimilar = async (item: FeedbackItem) => {
  try {
    const res = await feedbackApi.upvote(item.id)
    item.upvote_count = res.upvote_count
    item.has_upvoted = res.has_upvoted
    ElMessage.success(res.has_upvoted ? '已+1关注该问题，可直接等待管理员修复通知' : '已取消+1')
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '点赞操作失败')
  }
}

const goToFeedbackBoard = (feedbackId?: number) => {
  emit('update:modelValue', false)
  router.push(feedbackId ? { path: '/feedbacks', query: { id: String(feedbackId) } } : '/feedbacks')
}

const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    const contextPayload = includeContext.value
      ? {
          client_mode: authStore.isDingTalk ? 'DingTalk' : 'Browser',
          is_mobile: isMobile.value,
          viewport: viewportText.value,
          user_role: authStore.user?.role || '',
          user_agent: navigator.userAgent,
          recent_errors: includeErrors.value ? recentErrors.value : [],
        }
      : undefined

    const created = await feedbackApi.create({
      title: form.title.trim(),
      description: form.description.trim(),
      category: form.category,
      module_code: form.module_code,
      severity: form.severity,
      page_path: includeContext.value ? capturedPagePath.value : undefined,
      page_title: includeContext.value ? capturedPageTitle.value : undefined,
      context_json: contextPayload,
      attachments: attachments.value,
    })
    ElMessage.success(`反馈 ${created.feedback_no} 已提交并通知管理员`)
    emit('submitted', created)
    emit('update:modelValue', false)
    window.dispatchEvent(new CustomEvent('feedback-submitted', { detail: created }))
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '反馈提交失败')
  } finally {
    submitting.value = false
  }
}

onBeforeUnmount(() => {
  if (similarTimer) clearTimeout(similarTimer)
  revokeFeedbackImageUrls(attachments.value.map((a) => a.url))
})
</script>

<style scoped>
.fb-top-tip {
  margin-bottom: 14px;
}

.fb-grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

@media (max-width: 640px) {
  .fb-grid-3 {
    grid-template-columns: 1fr;
    gap: 0;
  }
}

.fb-similar-box {
  margin: -4px 0 14px;
  padding: 10px 12px;
  border: 1px solid #f3d19e;
  background: #fdf6ec;
  border-radius: 6px;
}

.similar-header {
  font-size: 12px;
  font-weight: 600;
  color: #b88230;
  margin-bottom: 8px;
}

.similar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 0;
  border-top: 1px dashed #faecd8;
}

.similar-main {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.similar-title {
  font-size: 13px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.similar-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.fb-upload-area {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.upload-hint {
  font-size: 12px;
  color: #909399;
}

.fb-thumb-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 10px;
}

.fb-thumb-card {
  position: relative;
  width: 84px;
  height: 84px;
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  overflow: hidden;
  background: #f5f7fa;
}

.fb-thumb-img {
  width: 100%;
  height: 100%;
  display: block;
}

.fb-thumb-loading {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  color: #909399;
}

.fb-thumb-del {
  position: absolute;
  top: 2px;
  right: 2px;
  transform: scale(0.8);
}

.fb-context-card {
  margin-top: 4px;
  padding: 10px 12px;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  background: #f8fafc;
}

.context-head {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}

.context-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  margin-top: 6px;
  font-size: 12px;
  color: #606266;
}

.context-err-preview {
  margin-top: 6px;
  padding: 4px 8px;
  background: #fef0f0;
  color: #f56c6c;
  border-radius: 4px;
  font-size: 12px;
  word-break: break-all;
}

.fb-dialog-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.footer-right {
  display: flex;
  gap: 8px;
}
</style>
