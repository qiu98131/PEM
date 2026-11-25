import {
  addFeedbackCommentApiV1FeedbacksFeedbackIdCommentsPost,
  client,
  confirmFeedbackApiV1FeedbacksFeedbackIdConfirmPost,
  createFeedbackApiV1FeedbacksPost,
  deleteFeedbackApiV1FeedbacksFeedbackIdDelete,
  getFeedbackDepartmentStatsApiV1FeedbacksStatsDepartmentsGet,
  getFeedbackDetailApiV1FeedbacksFeedbackIdGet,
  getFeedbackSummaryApiV1FeedbacksSummaryGet,
  listFeedbackAssigneesApiV1FeedbacksAssigneesGet,
  listFeedbacksApiV1FeedbacksGet,
  manageFeedbackApiV1FeedbacksFeedbackIdManagePut,
  toggleFeedbackUpvoteApiV1FeedbacksFeedbackIdUpvotePost,
  uploadFeedbackImageApiV1FeedbacksUploadImagePost,
  type FeedbackAttachmentItem,
  type FeedbackCommentCreate,
  type FeedbackConfirmRequest,
  type FeedbackCreate,
  type FeedbackManageUpdate,
} from '@/api/openapi-client'
import { createOpenApiAxios } from './http'

export type FeedbackModuleCode = 'BASE' | 'PLM' | 'ERP' | 'MES' | 'ASM' | 'OTHER'
export type FeedbackCategory = 'BUG' | 'UX' | 'FEATURE' | 'PERMISSION' | 'DATA'
export type FeedbackSeverity = 'BLOCKER' | 'MAJOR' | 'MINOR' | 'SUGGESTION'
export type FeedbackStatus = 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED' | 'REJECTED'

export interface FeedbackCommentItem {
  id: number
  feedback_id: number
  author_id?: number | null
  author_name: string
  author_role: string
  comment_type: string
  content: string
  attachments: FeedbackAttachmentItem[]
  created_at: string
}

export interface FeedbackItem {
  id: number
  feedback_no: string
  title: string
  description: string
  category: FeedbackCategory
  module_code: FeedbackModuleCode
  severity: FeedbackSeverity
  status: FeedbackStatus
  is_pinned: boolean
  upvote_count: number
  comment_count: number
  reporter_id?: number | null
  reporter_name: string
  reporter_dept_id?: number | null
  reporter_dept?: string | null
  assignee_id?: number | null
  assignee_name?: string | null
  page_path?: string | null
  page_title?: string | null
  context_json?: Record<string, any> | null
  attachments: FeedbackAttachmentItem[]
  resolution_note?: string | null
  resolved_at?: string | null
  closed_at?: string | null
  created_at: string
  updated_at: string
  has_upvoted: boolean
  is_mine: boolean
}

export interface FeedbackDetail extends FeedbackItem {
  comments: FeedbackCommentItem[]
}

export interface FeedbackSummary {
  total: number
  open_count: number
  in_progress_count: number
  resolved_count: number
  closed_count: number
  blocker_open_count: number
  my_submitted_count: number
  pinned_count: number
  by_module: Record<string, number>
  can_view_dept_stats?: boolean
}

export interface FeedbackAssignee {
  id: number
  name: string
  username: string
  department: string
  role: string
}

export interface FeedbackDeptStatRow {
  rank: number
  dept_id?: number | null
  dept_name: string
  parent_dept_name?: string | null
  total_count: number
  valid_count: number
  bug_count: number
  blocker_count: number
  suggestion_count: number
  resolved_or_closed_count: number
  rejected_count: number
  total_upvotes: number
  active_reporters_count: number
  share_pct: number
  last_submitted_at?: string | null
}

export interface FeedbackDeptStatsResult {
  total_departments: number
  total_feedbacks: number
  valid_feedbacks: number
  active_reporters_total: number
  total_upvotes: number
  available_years: number[]
  items: FeedbackDeptStatRow[]
}

export interface FeedbackDeptStatsQuery {
  year?: number
  start_date?: string
  end_date?: string
  module_code?: string
}

export interface FeedbackListQuery {
  scope?: string
  keyword?: string
  module_code?: string
  category?: string
  severity?: string
  status?: string
  reporter_dept?: string
  sort_by?: string
  page?: number
  size?: number
}

export const FEEDBACK_MODULE_OPTIONS: { value: FeedbackModuleCode; label: string }[] = [
  { value: 'BASE', label: '基础平台' },
  { value: 'PLM', label: 'PLM 研发工程' },
  { value: 'ERP', label: 'ERP 计划与销售' },
  { value: 'MES', label: 'MES 车间与质检' },
  { value: 'ASM', label: '售后与远程运维' },
  { value: 'OTHER', label: '其他模块' },
]

export const FEEDBACK_CATEGORY_OPTIONS: { value: FeedbackCategory; label: string }[] = [
  { value: 'BUG', label: '系统报错 / Bug' },
  { value: 'UX', label: '操作体验不便' },
  { value: 'FEATURE', label: '新功能建议' },
  { value: 'PERMISSION', label: '权限 / 账号问题' },
  { value: 'DATA', label: '数据异常 / 核对' },
]

export const FEEDBACK_SEVERITY_OPTIONS: {
  value: FeedbackSeverity
  label: string
  tagType: 'danger' | 'warning' | 'info' | 'success'
}[] = [
  { value: 'BLOCKER', label: '阻断无法继续', tagType: 'danger' },
  { value: 'MAJOR', label: '主要功能异常', tagType: 'warning' },
  { value: 'MINOR', label: '一般体验瑕疵', tagType: 'info' },
  { value: 'SUGGESTION', label: '优化建议', tagType: 'success' },
]

export const FEEDBACK_STATUS_OPTIONS: {
  value: FeedbackStatus
  label: string
  tagType: 'danger' | 'warning' | 'success' | 'info' | 'primary'
}[] = [
  { value: 'OPEN', label: '待受理', tagType: 'warning' },
  { value: 'IN_PROGRESS', label: '处理中', tagType: 'primary' },
  { value: 'RESOLVED', label: '已修复待确认', tagType: 'success' },
  { value: 'CLOSED', label: '已关闭', tagType: 'info' },
  { value: 'REJECTED', label: '不采纳 / 重复', tagType: 'danger' },
]

export function getModuleLabel(code: string): string {
  return FEEDBACK_MODULE_OPTIONS.find((m) => m.value === code)?.label || code
}

export function getCategoryLabel(code: string): string {
  return FEEDBACK_CATEGORY_OPTIONS.find((c) => c.value === code)?.label || code
}

export function getSeverityMeta(code: string) {
  return (
    FEEDBACK_SEVERITY_OPTIONS.find((s) => s.value === code) || {
      value: code as FeedbackSeverity,
      label: code,
      tagType: 'info' as const,
    }
  )
}

export function getStatusMeta(code: string) {
  return (
    FEEDBACK_STATUS_OPTIONS.find((s) => s.value === code) || {
      value: code as FeedbackStatus,
      label: code,
      tagType: 'info' as const,
    }
  )
}

export function inferFeedbackModuleFromPath(path: string): FeedbackModuleCode {
  const p = (path || '').toLowerCase()
  if (p.startsWith('/asm')) return 'ASM'
  if (
    p.startsWith('/materials') ||
    p.startsWith('/documents') ||
    p.startsWith('/bom-designer') ||
    p.startsWith('/routings') ||
    p.startsWith('/ecn') ||
    p.startsWith('/equipments') ||
    p.startsWith('/plm')
  ) {
    return 'PLM'
  }
  if (p.startsWith('/erp') || p.startsWith('/projects') || p.startsWith('/partners')) {
    return 'ERP'
  }
  if (
    p.startsWith('/mes') ||
    p.startsWith('/work-orders') ||
    p.startsWith('/mobile-report') ||
    p.startsWith('/pressure-test')
  ) {
    return 'MES'
  }
  return 'BASE'
}

export const MAX_FEEDBACK_IMAGE_BYTES = 5 * 1024 * 1024
export const MAX_FEEDBACK_ATTACHMENTS = 6
const ALLOWED_IMAGE_EXT_RE = /\.(png|jpe?g|webp|gif)$/i

export function validateLocalImageFile(file: File): string | null {
  const validMime = file.type && file.type.startsWith('image/')
  const validExt = ALLOWED_IMAGE_EXT_RE.test(file.name || '')
  if (!validMime && !validExt) {
    return '仅支持 PNG / JPG / JPEG / WEBP / GIF 格式的截图图片'
  }
  if (file.size <= 0) {
    return '图片文件为空，请重新粘贴或选择'
  }
  if (file.size > MAX_FEEDBACK_IMAGE_BYTES) {
    return '单张截图大小不能超过 5MB'
  }
  return null
}

export function extractClipboardImageFiles(event: ClipboardEvent): File[] {
  const items = event.clipboardData?.items
  if (!items || items.length === 0) return []
  const files: File[] = []
  for (let i = 0; i < items.length; i += 1) {
    const item = items[i]
    if (item.kind === 'file' && item.type.startsWith('image/')) {
      const blob = item.getAsFile()
      if (blob) {
        const ext = blob.type.split('/')[1]?.replace('jpeg', 'jpg') || 'png'
        const namedFile =
          blob.name && ALLOWED_IMAGE_EXT_RE.test(blob.name)
            ? blob
            : new File([blob], `clipboard_${Date.now()}_${i}.${ext}`, { type: blob.type })
        files.push(namedFile)
      }
    }
  }
  return files
}

async function unwrap<T = any>(promise: Promise<any>): Promise<T> {
  const res = await promise
  if (res && res.error) {
    throw res.error
  }
  const payload = res?.data
  if (payload && typeof payload === 'object' && 'data' in payload) {
    return payload.data as T
  }
  return payload as T
}

const blobCache = new Map<string, string>()
const pendingBlobMap = new Map<string, Promise<string>>()
const authBlobAxios = createOpenApiAxios()

export async function loadFeedbackImageUrl(url: string): Promise<string> {
  if (!url) return ''
  const cached = blobCache.get(url)
  if (cached) return cached
  const inflight = pendingBlobMap.get(url)
  if (inflight) return inflight

  const req = authBlobAxios
    .get(url, { responseType: 'blob' })
    .then((res) => {
      const objectUrl = URL.createObjectURL(res.data as Blob)
      blobCache.set(url, objectUrl)
      return objectUrl
    })
    .finally(() => {
      pendingBlobMap.delete(url)
    })

  pendingBlobMap.set(url, req)
  return req
}

export function revokeFeedbackImageUrls(urls?: string[]): void {
  const targets = urls || Array.from(blobCache.keys())
  for (const key of targets) {
    const objectUrl = blobCache.get(key)
    if (objectUrl) {
      URL.revokeObjectURL(objectUrl)
      blobCache.delete(key)
    }
  }
}

export const feedbackApi = {
  getSummary: () =>
    unwrap<FeedbackSummary>(getFeedbackSummaryApiV1FeedbacksSummaryGet({ client, throwOnError: true })),

  list: (query: FeedbackListQuery) =>
    unwrap<{ items: FeedbackItem[]; total: number; page: number; size: number }>(
      listFeedbacksApiV1FeedbacksGet({
        client,
        query: query as any,
        throwOnError: true,
      })
    ),

  create: (body: FeedbackCreate) =>
    unwrap<FeedbackItem>(
      createFeedbackApiV1FeedbacksPost({
        client,
        body,
        throwOnError: true,
      })
    ),

  getDetail: (feedbackId: number) =>
    unwrap<FeedbackDetail>(
      getFeedbackDetailApiV1FeedbacksFeedbackIdGet({
        client,
        path: { feedback_id: feedbackId },
        throwOnError: true,
      })
    ),

  upvote: (feedbackId: number) =>
    unwrap<{ id: number; upvote_count: number; has_upvoted: boolean }>(
      toggleFeedbackUpvoteApiV1FeedbacksFeedbackIdUpvotePost({
        client,
        path: { feedback_id: feedbackId },
        throwOnError: true,
      })
    ),

  addComment: (feedbackId: number, body: FeedbackCommentCreate) =>
    unwrap<FeedbackCommentItem>(
      addFeedbackCommentApiV1FeedbacksFeedbackIdCommentsPost({
        client,
        path: { feedback_id: feedbackId },
        body,
        throwOnError: true,
      })
    ),

  confirm: (feedbackId: number, body: FeedbackConfirmRequest) =>
    unwrap<FeedbackDetail>(
      confirmFeedbackApiV1FeedbacksFeedbackIdConfirmPost({
        client,
        path: { feedback_id: feedbackId },
        body,
        throwOnError: true,
      })
    ),

  manage: (feedbackId: number, body: FeedbackManageUpdate) =>
    unwrap<FeedbackDetail>(
      manageFeedbackApiV1FeedbacksFeedbackIdManagePut({
        client,
        path: { feedback_id: feedbackId },
        body,
        throwOnError: true,
      })
    ),

  remove: (feedbackId: number) =>
    unwrap<null>(
      deleteFeedbackApiV1FeedbacksFeedbackIdDelete({
        client,
        path: { feedback_id: feedbackId },
        throwOnError: true,
      })
    ),

  listAssignees: () =>
    unwrap<FeedbackAssignee[]>(listFeedbackAssigneesApiV1FeedbacksAssigneesGet({ client, throwOnError: true })),

  uploadImage: (file: File) =>
    unwrap<FeedbackAttachmentItem>(
      uploadFeedbackImageApiV1FeedbacksUploadImagePost({
        client,
        body: { file },
        throwOnError: true,
      })
    ),

  getDeptStats: (query: FeedbackDeptStatsQuery = {}) =>
    unwrap<FeedbackDeptStatsResult>(
      getFeedbackDepartmentStatsApiV1FeedbacksStatsDepartmentsGet({
        client,
        query: query as any,
        throwOnError: true,
      })
    ),

  exportDeptStatsCsv: async (query: FeedbackDeptStatsQuery = {}, filename = '分部门问题反馈统计.csv') => {
    const res = await authBlobAxios.get('/api/v1/feedbacks/stats/departments/export/csv', {
      params: query,
      responseType: 'blob',
    })
    const blob = new Blob([res.data as Blob], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    link.click()
    URL.revokeObjectURL(url)
  },
}
