<template>
  <div class="help-center-page">
    <!-- 顶部模块切换与全局搜索栏 -->
    <el-card
      shadow="never"
      class="help-topbar-card"
    >
      <div class="help-topbar">
        <div class="help-topbar-left">
          <div class="help-brand">
            <el-icon
              :size="20"
              class="help-brand-icon"
            >
              <Reading />
            </el-icon>
            <div class="help-brand-text">
              <span class="help-brand-title">制造管理系统操作帮助中心</span>
              <span class="help-brand-sub">面向一线操作员 · 按钮级图文步骤指引</span>
            </div>
          </div>

          <div class="help-module-tabs">
            <button
              v-for="mod in HELP_MODULES"
              :key="mod.id"
              type="button"
              class="module-tab-btn"
              :class="{ 'is-active': activeModuleId === mod.id, 'is-planned': !mod.ready }"
              @click="selectModule(mod.id)"
            >
              <el-icon :size="15">
                <component :is="mod.icon" />
              </el-icon>
              <span>{{ mod.shortName }}</span>
              <el-tag
                v-if="mod.ready"
                size="small"
                type="success"
                effect="light"
                round
              >
                {{ mod.chapters.length }} 章
              </el-tag>
              <el-tag
                v-else
                size="small"
                type="info"
                effect="plain"
                round
              >
                待补充
              </el-tag>
            </button>
          </div>
        </div>

        <div class="help-topbar-right">
          <el-button
            v-if="isMobile && activeModule.ready"
            type="primary"
            plain
            @click="mobileTocDrawer = true"
          >
            <el-icon><Menu /></el-icon>
            <span>章节目录</span>
          </el-button>

          <div
            ref="searchBoxRef"
            class="help-search-wrap"
          >
            <el-input
              v-model="searchQuery"
              placeholder="搜索操作步骤、按钮名、编码或错误码 (如 权限、审批、T26012、10049、20005)..."
              clearable
              prefix-icon="Search"
              @focus="searchPanelOpen = true"
              @input="searchPanelOpen = true"
              @clear="searchPanelOpen = false"
            />

            <!-- 实时全文检索结果浮层 -->
            <div
              v-if="searchPanelOpen && searchQuery.trim().length > 0"
              class="help-search-dropdown"
            >
              <div class="search-dropdown-header">
                <span>检索结果（共匹配 {{ searchHits.length }} 条）</span>
                <el-button
                  link
                  size="small"
                  @click="searchPanelOpen = false"
                >
                  关闭
                </el-button>
              </div>
              <div
                v-if="searchHits.length === 0"
                class="search-empty"
              >
                <div>
                  未找到包含「{{ searchQuery }}」的内容，请尝试更换关键词（如：重置密码、权限分配、审批工作台、非标作业号、SolidWorks、ECN）。
                </div>
                <div style="margin-top: 10px;">
                  <el-button
                    type="warning"
                    size="small"
                    plain
                    @click="openFeedbackWithQuery"
                  >
                    没找到答案？一键提报系统问题
                  </el-button>
                </div>
              </div>
              <div
                v-else
                class="search-hit-list"
              >
                <div
                  v-for="(hit, idx) in searchHits"
                  :key="`${hit.chapterId}-${hit.headingId}-${idx}`"
                  class="search-hit-item"
                  @click="openSearchHit(hit)"
                >
                  <div class="hit-title-row">
                    <el-tag
                      size="small"
                      :type="hit.moduleId === 'base' ? 'success' : 'primary'"
                      effect="light"
                    >
                      {{ hit.moduleName }}
                    </el-tag>
                    <el-tag
                      size="small"
                      type="primary"
                      effect="plain"
                    >
                      {{ hit.chapterTitle.split('：')[0] }}
                    </el-tag>
                    <span class="hit-heading">{{ hit.headingText }}</span>
                  </div>
                  <div
                    class="hit-snippet"
                    v-html="hit.snippetHtml"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 快捷热搜关键词 -->
      <div class="help-hot-row">
        <span class="hot-label">常见检索：</span>
        <el-tag
          v-for="kw in activeHotKeywords"
          :key="kw"
          size="small"
          effect="plain"
          class="hot-chip"
          @click="applyHotKeyword(kw)"
        >
          {{ kw }}
        </el-tag>
      </div>
    </el-card>

    <!-- 已就绪模块：三栏手册阅读布局 -->
    <div
      v-if="activeModule.ready && activeChapter"
      class="help-workspace"
    >
      <!-- 左栏：章节导航 -->
      <aside
        v-if="!isMobile"
        class="help-sidebar"
      >
        <el-card
          shadow="never"
          class="sidebar-card"
        >
          <template #header>
            <div class="sidebar-header">
              <span>{{ activeModule.name }}目录</span>
              <span class="chapter-count">{{ activeModule.chapters.length }} 章节</span>
            </div>
          </template>

          <div
            ref="chapterScrollRef"
            class="chapter-scroll-container"
          >
            <div class="chapter-list">
              <div
                v-for="chap in activeModule.chapters"
                :key="chap.id"
                class="chapter-item"
                :class="{ 'is-active': chap.id === activeChapter.id }"
                @click="selectChapter(chap.id)"
              >
                <div class="chapter-num">
                  {{ chap.order }}
                </div>
                <div class="chapter-meta">
                  <div class="chapter-short">
                    {{ chap.shortTitle }}
                  </div>
                  <div class="chapter-summary">
                    {{ chap.summary }}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="sidebar-footer">
            <div>手册版本：{{ activeModule.shortName }} V1.0</div>
            <div class="sync-tip">
              源文件位于 docs/help/
            </div>
          </div>
        </el-card>
      </aside>

      <!-- 中栏：文档阅读主区域 -->
      <main
        ref="articleContainerRef"
        class="help-main"
      >
        <el-card
          shadow="never"
          class="article-card"
        >
          <!-- 章节头部信息 -->
          <div class="article-header">
            <div class="article-header-top">
              <div class="article-breadcrumb">
                <span>帮助中心</span>
                <span>/</span>
                <span>{{ activeChapter.moduleName }}</span>
                <span>/</span>
                <span class="crumb-current">{{ activeChapter.shortTitle }}</span>
              </div>

              <div class="help-header-actions">
                <el-button
                  v-if="activeChapter.targetRoute"
                  type="primary"
                  plain
                  size="small"
                  @click="goToTargetRoute(activeChapter.targetRoute)"
                >
                  <el-icon><TopRight /></el-icon>
                  <span>{{ activeChapter.targetRouteLabel || '打开对应功能页' }}</span>
                </el-button>
                <el-button
                  size="small"
                  @click="handlePrintChapter"
                >
                  <el-icon><Printer /></el-icon>
                  <span>打印本页</span>
                </el-button>
                <el-button
                  type="warning"
                  plain
                  size="small"
                  @click="openFeedbackDialog"
                >
                  <el-icon><ChatDotSquare /></el-icon>
                  <span>反馈系统问题</span>
                </el-button>
              </div>
            </div>

            <div class="article-audience-row">
              <span class="audience-label">适用岗位：</span>
              <el-tag
                v-for="roleLabel in activeChapter.audience"
                :key="roleLabel"
                size="small"
                type="info"
                effect="plain"
              >
                {{ roleLabel }}
              </el-tag>
            </div>
          </div>

          <!-- Markdown 渲染正文 -->
          <div
            ref="markdownBodyRef"
            class="help-markdown-body"
            @click="handleMarkdownClick"
            v-html="rendered.html"
          />

          <!-- 底部上一章 / 下一章导航 -->
          <div class="help-pager">
            <div
              v-if="prevChapter"
              class="pager-btn is-prev"
              @click="selectChapter(prevChapter.id)"
            >
              <span class="pager-dir">← 上一章</span>
              <span class="pager-title">{{ prevChapter.title }}</span>
            </div>
            <div v-else />

            <div
              v-if="nextChapter"
              class="pager-btn is-next"
              @click="selectChapter(nextChapter.id)"
            >
              <span class="pager-dir">下一章 →</span>
              <span class="pager-title">{{ nextChapter.title }}</span>
            </div>
          </div>
        </el-card>
      </main>

      <!-- 右栏：本页标题大纲（大屏展示） -->
      <aside
        v-if="!isMobile && rendered.toc.length > 0"
        class="help-toc-aside"
      >
        <el-card
          shadow="never"
          class="toc-card"
        >
          <template #header>
            <div class="toc-header">
              本页目录
            </div>
          </template>
          <div class="toc-scroll-container">
            <div class="toc-list">
              <div
                v-for="item in rendered.toc"
                :key="item.id"
                class="toc-item"
                :class="{
                  'is-h3': item.level === 3,
                  'is-active': activeTocId === item.id
                }"
                @click="scrollToHeading(item.id)"
              >
                {{ item.text }}
              </div>
            </div>
          </div>
        </el-card>
      </aside>
    </div>

    <!-- 未上线模块占位引导视图 -->
    <el-card
      v-else
      shadow="never"
      class="planned-card"
    >
      <div class="planned-wrap">
        <div class="planned-badge">
          <el-icon :size="36">
            <component :is="activeModule.icon" />
          </el-icon>
        </div>
        <h2 class="planned-title">
          {{ activeModule.name }}操作手册正在筹备中
        </h2>
        <p class="planned-desc">
          {{ activeModule.description }}
        </p>
        <div class="planned-topics">
          <div class="topics-title">
            规划编写内容清单：
          </div>
          <ul>
            <li
              v-for="topic in activeModule.plannedTopics"
              :key="topic"
            >
              {{ topic }}
            </li>
          </ul>
        </div>
        <div class="planned-actions">
          <el-button
            v-for="readyMod in readyModules"
            :key="readyMod.id"
            :type="readyMod.id === 'base' ? 'primary' : 'default'"
            size="large"
            @click="selectModule(readyMod.id)"
          >
            阅读{{ readyMod.shortName }}手册（已完整上线）
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 移动端章节抽屉 -->
    <el-drawer
      v-model="mobileTocDrawer"
      :title="`${activeModule.shortName}帮助手册目录`"
      direction="ltr"
      size="82%"
    >
      <div
        v-if="activeModule.ready && activeChapter"
        class="chapter-list"
      >
        <div
          v-for="chap in activeModule.chapters"
          :key="`m-${chap.id}`"
          class="chapter-item"
          :class="{ 'is-active': chap.id === activeChapter.id }"
          @click="handleMobileSelectChapter(chap.id)"
        >
          <div class="chapter-num">
            {{ chap.order }}
          </div>
          <div class="chapter-meta">
            <div class="chapter-short">
              {{ chap.shortTitle }}
            </div>
            <div class="chapter-summary">
              {{ chap.summary }}
            </div>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useMobile } from '@/composables/useMobile'
import {
  ALL_HELP_CHAPTERS,
  HELP_MODULES,
  HOT_SEARCH_KEYWORDS,
  type HelpChapter
} from '@/content/help/registry'
import {
  renderHelpMarkdown,
  searchHelpChapters,
  type HelpSearchHit
} from '@/utils/helpMarkdown'

const route = useRoute()
const router = useRouter()
const { isMobile } = useMobile()

const defaultReadyModule = HELP_MODULES.find((m) => m.ready) || HELP_MODULES[0]
const activeModuleId = ref<string>(defaultReadyModule?.id || 'base')
const activeChapterId = ref<string>(
  defaultReadyModule?.chapters[0]?.id || ALL_HELP_CHAPTERS[0]?.id || 'base-overview'
)
const activeTocId = ref<string>('')
const searchQuery = ref<string>('')
const searchPanelOpen = ref<boolean>(false)
const mobileTocDrawer = ref<boolean>(false)

const searchBoxRef = ref<HTMLElement | null>(null)
const chapterScrollRef = ref<HTMLElement | null>(null)
const articleContainerRef = ref<HTMLElement | null>(null)
const markdownBodyRef = ref<HTMLElement | null>(null)

const activeModule = computed(() => {
  return HELP_MODULES.find((m) => m.id === activeModuleId.value) || HELP_MODULES[0]
})

const readyModules = computed(() => {
  return HELP_MODULES.filter((m) => m.ready)
})

const activeHotKeywords = computed(() => {
  if (activeModule.value.hotKeywords && activeModule.value.hotKeywords.length > 0) {
    return activeModule.value.hotKeywords
  }
  return HOT_SEARCH_KEYWORDS
})

const activeChapter = computed<HelpChapter | undefined>(() => {
  const list = activeModule.value.chapters
  return list.find((c) => c.id === activeChapterId.value) || list[0]
})

const currentChapterIndex = computed(() => {
  if (!activeChapter.value) return -1
  return activeModule.value.chapters.findIndex((c) => c.id === activeChapter.value?.id)
})

const prevChapter = computed<HelpChapter | null>(() => {
  const idx = currentChapterIndex.value
  if (idx <= 0) return null
  return activeModule.value.chapters[idx - 1] || null
})

const nextChapter = computed<HelpChapter | null>(() => {
  const idx = currentChapterIndex.value
  if (idx < 0 || idx >= activeModule.value.chapters.length - 1) return null
  return activeModule.value.chapters[idx + 1] || null
})

const rendered = computed(() => {
  if (!activeChapter.value) {
    return { html: '', toc: [] }
  }
  return renderHelpMarkdown(activeChapter.value.markdown)
})

const searchHits = computed<HelpSearchHit[]>(() => {
  return searchHelpChapters(searchQuery.value, ALL_HELP_CHAPTERS)
})

const scrollToHeading = async (headingId?: string) => {
  await nextTick()
  if (!headingId) {
    const layoutMain = document.querySelector('.layout-main')
    if (layoutMain) layoutMain.scrollTo({ top: 0, behavior: 'smooth' })
    activeTocId.value = rendered.value.toc[0]?.id || ''
    return
  }
  const el = document.getElementById(headingId)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' })
    activeTocId.value = headingId
  }
}

const selectModule = (moduleId: string) => {
  activeModuleId.value = moduleId
  const mod = HELP_MODULES.find((m) => m.id === moduleId)
  if (mod && mod.ready && mod.chapters.length > 0) {
    const exists = mod.chapters.some((c) => c.id === activeChapterId.value)
    if (!exists) {
      activeChapterId.value = mod.chapters[0].id
    }
    router.replace({ query: { doc: activeChapterId.value } })
  }
}

const selectChapter = (chapterId: string, headingId?: string) => {
  const target = ALL_HELP_CHAPTERS.find((c) => c.id === chapterId)
  if (!target) return
  activeModuleId.value = target.moduleId
  activeChapterId.value = target.id
  if (route.query.doc !== target.id || headingId) {
    router.replace({
      query: headingId ? { doc: target.id, heading: headingId } : { doc: target.id }
    })
  }
  scrollToHeading(headingId)
}

const handleMobileSelectChapter = (chapterId: string) => {
  mobileTocDrawer.value = false
  selectChapter(chapterId)
}

const openSearchHit = (hit: HelpSearchHit) => {
  searchPanelOpen.value = false
  selectChapter(hit.chapterId, hit.headingId)
}

const applyHotKeyword = (kw: string) => {
  searchQuery.value = kw
  searchPanelOpen.value = true
}

const goToTargetRoute = (targetPath: string) => {
  router.push(targetPath)
}

const openFeedbackWithQuery = () => {
  searchPanelOpen.value = false
  window.dispatchEvent(
    new CustomEvent('open-feedback-dialog', {
      detail: { defaultTitle: searchQuery.value.trim() }
    })
  )
}

const openFeedbackDialog = () => {
  window.dispatchEvent(new CustomEvent('open-feedback-dialog'))
}

const handleMarkdownClick = (event: MouseEvent) => {
  const target = event.target as HTMLElement | null
  const link = target?.closest('a') as HTMLElement | null
  if (!link) return

  const docId = link.getAttribute('data-help-doc')
  if (docId) {
    event.preventDefault()
    selectChapter(docId)
    return
  }

  const routePath = link.getAttribute('data-help-route')
  if (routePath) {
    event.preventDefault()
    router.push(routePath)
    return
  }

  const anchor = link.getAttribute('data-help-anchor')
  if (anchor) {
    event.preventDefault()
    scrollToHeading(anchor)
  }
}

const cleanupPrintClass = () => {
  document.body.classList.remove('help-print-mode')
}

const handlePrintChapter = () => {
  document.body.classList.add('help-print-mode')
  window.print()
  setTimeout(cleanupPrintClass, 300)
}

const handleOutsideClick = (event: MouseEvent) => {
  const el = searchBoxRef.value
  if (el && !el.contains(event.target as Node)) {
    searchPanelOpen.value = false
  }
}

watch(
  () => [route.query.doc, route.query.heading],
  ([docParam, headingParam]) => {
    if (typeof docParam === 'string' && docParam.trim()) {
      const matched = ALL_HELP_CHAPTERS.find((c) => c.id === docParam.trim())
      if (matched) {
        activeModuleId.value = matched.moduleId
        activeChapterId.value = matched.id
      }
    }
    const targetHeading = typeof headingParam === 'string' ? headingParam.trim() : undefined
    scrollToHeading(targetHeading)
  },
  { immediate: true }
)

watch(
  () => activeChapterId.value,
  async () => {
    await nextTick()
    const activeEl = chapterScrollRef.value?.querySelector('.chapter-item.is-active') as HTMLElement | null
    if (activeEl) {
      activeEl.scrollIntoView({ block: 'nearest' })
    }
  },
  { immediate: true }
)

onMounted(() => {
  document.addEventListener('click', handleOutsideClick)
  window.addEventListener('afterprint', cleanupPrintClass)
})

onBeforeUnmount(() => {
  document.removeEventListener('click', handleOutsideClick)
  window.removeEventListener('afterprint', cleanupPrintClass)
  cleanupPrintClass()
})
</script>

<style scoped>
.help-center-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.help-topbar-card {
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.help-topbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}

.help-topbar-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 18px;
}

.help-brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.help-brand-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: #ecf5ff;
  color: #409eff;
  display: flex;
  align-items: center;
  justify-content: center;
}

.help-brand-text {
  display: flex;
  flex-direction: column;
}

.help-brand-title {
  font-size: 15px;
  font-weight: 700;
  color: #1e293b;
}

.help-brand-sub {
  font-size: 12px;
  color: #64748b;
}

.help-module-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.module-tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 6px;
  border: 1px solid #dcdfe6;
  background: #fff;
  color: #475569;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.module-tab-btn:hover {
  border-color: #409eff;
  color: #409eff;
}

.module-tab-btn.is-active {
  background: #ecf5ff;
  border-color: #409eff;
  color: #1d4ed8;
  font-weight: 600;
}

.module-tab-btn.is-planned {
  opacity: 0.85;
}

.help-topbar-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  justify-content: flex-end;
  min-width: 260px;
}

.help-search-wrap {
  position: relative;
  width: 100%;
  max-width: 420px;
}

.help-search-dropdown {
  position: absolute;
  top: calc(100% + 6px);
  right: 0;
  left: 0;
  background: #fff;
  border: 1px solid #dcdfe6;
  border-radius: 8px;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.14);
  z-index: 200;
  overflow: hidden;
}

.search-dropdown-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  background: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
  font-size: 12px;
  color: #64748b;
}

.search-empty {
  padding: 20px 14px;
  font-size: 13px;
  color: #64748b;
  text-align: center;
}

.search-hit-list {
  max-height: 360px;
  overflow-y: auto;
}

.search-hit-item {
  padding: 10px 14px;
  border-bottom: 1px solid #f1f5f9;
  cursor: pointer;
  transition: background 0.15s;
}

.search-hit-item:hover {
  background: #f0f9ff;
}

.hit-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.hit-heading {
  font-size: 13px;
  font-weight: 600;
  color: #1e293b;
}

.hit-snippet {
  font-size: 12px;
  color: #475569;
  line-height: 1.5;
}

.hit-snippet :deep(.help-search-mark) {
  background: #fef08a;
  color: #854d0e;
  padding: 0 2px;
  border-radius: 2px;
  font-weight: 600;
}

.help-hot-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed #e2e8f0;
}

.hot-label {
  font-size: 12px;
  color: #64748b;
}

.hot-chip {
  cursor: pointer;
  transition: all 0.15s;
}

.hot-chip:hover {
  color: #409eff;
  border-color: #409eff;
}

.help-workspace {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}

.help-sidebar {
  width: 268px;
  flex-shrink: 0;
  position: sticky;
  top: 0;
}

.sidebar-card {
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 14px;
  font-weight: 600;
  color: #1e293b;
}

.chapter-count {
  font-size: 12px;
  font-weight: 400;
  color: #64748b;
}

.chapter-scroll-container {
  max-height: calc(100vh - 340px);
  min-height: 240px;
  overflow-y: auto;
  padding-right: 6px;
  scrollbar-gutter: stable;
  scrollbar-width: thin;
  scrollbar-color: #cbd5e1 transparent;
}

.chapter-scroll-container::-webkit-scrollbar,
.toc-scroll-container::-webkit-scrollbar {
  width: 6px;
}

.chapter-scroll-container::-webkit-scrollbar-track,
.toc-scroll-container::-webkit-scrollbar-track {
  background: transparent;
}

.chapter-scroll-container::-webkit-scrollbar-thumb,
.toc-scroll-container::-webkit-scrollbar-thumb {
  background-color: #cbd5e1;
  border-radius: 999px;
}

.chapter-scroll-container::-webkit-scrollbar-thumb:hover,
.toc-scroll-container::-webkit-scrollbar-thumb:hover {
  background-color: #94a3b8;
}

.chapter-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.chapter-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 9px 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s;
  border: 1px solid transparent;
}

.chapter-item:hover {
  background: #f8fafc;
}

.chapter-item.is-active {
  background: #ecf5ff;
  border-color: #bfdbfe;
}

.chapter-num {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #e2e8f0;
  color: #334155;
  font-size: 12px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2px;
}

.chapter-item.is-active .chapter-num {
  background: #2563eb;
  color: #fff;
}

.chapter-meta {
  min-width: 0;
  flex: 1;
}

.chapter-short {
  font-size: 13px;
  font-weight: 600;
  color: #1e293b;
  line-height: 1.35;
}

.chapter-item.is-active .chapter-short {
  color: #1d4ed8;
}

.chapter-summary {
  font-size: 11px;
  color: #64748b;
  line-height: 1.4;
  margin-top: 2px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.sidebar-footer {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid #f1f5f9;
  font-size: 11px;
  color: #64748b;
  line-height: 1.5;
}

.sync-tip {
  color: #94a3b8;
}

.help-main {
  flex: 1;
  min-width: 0;
}

.article-card {
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.article-header {
  padding-bottom: 14px;
  margin-bottom: 18px;
  border-bottom: 1px solid #e2e8f0;
}

.article-header-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}

.article-breadcrumb {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #64748b;
}

.crumb-current {
  color: #1e293b;
  font-weight: 600;
}

.help-header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.article-audience-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.audience-label {
  font-size: 12px;
  color: #64748b;
}

/* Markdown 正文排版样式 */
.help-markdown-body {
  color: #1e293b;
  font-size: 14px;
  line-height: 1.78;
  word-break: break-word;
}

.help-markdown-body :deep(.help-h1) {
  font-size: 22px;
  font-weight: 700;
  color: #0f172a;
  margin: 4px 0 14px;
  line-height: 1.35;
}

.help-markdown-body :deep(.help-h2) {
  font-size: 17px;
  font-weight: 700;
  color: #0f172a;
  margin: 26px 0 12px;
  padding-bottom: 6px;
  border-bottom: 2px solid #e2e8f0;
  scroll-margin-top: 16px;
}

.help-markdown-body :deep(.help-h3) {
  font-size: 15px;
  font-weight: 600;
  color: #1e40af;
  margin: 18px 0 8px;
  scroll-margin-top: 16px;
}

.help-markdown-body :deep(.help-h4) {
  font-size: 14px;
  font-weight: 600;
  color: #334155;
  margin: 14px 0 6px;
}

.help-markdown-body :deep(.help-p) {
  margin: 8px 0;
}

.help-markdown-body :deep(.help-divider) {
  border: none;
  border-top: 1px solid #e2e8f0;
  margin: 20px 0;
}

.help-markdown-body :deep(.help-inline-code) {
  background: #f1f5f9;
  color: #0f172a;
  border: 1px solid #e2e8f0;
  border-radius: 4px;
  padding: 1px 5px;
  font-family: Consolas, Monaco, 'Courier New', monospace;
  font-size: 12.5px;
}

.help-markdown-body :deep(.help-link) {
  color: #2563eb;
  text-decoration: none;
  font-weight: 500;
  border-bottom: 1px dashed rgba(37, 99, 235, 0.45);
}

.help-markdown-body :deep(.help-link:hover) {
  color: #1d4ed8;
  border-bottom-style: solid;
}

.help-markdown-body :deep(.help-link.is-route::after) {
  content: ' ↗';
  font-size: 11px;
}

.help-markdown-body :deep(.help-ul),
.help-markdown-body :deep(.help-ol) {
  padding-left: 22px;
  margin: 8px 0 12px;
}

.help-markdown-body :deep(li) {
  margin: 5px 0;
}

.help-markdown-body :deep(.help-task-item) {
  list-style: none;
  margin-left: -18px;
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.help-markdown-body :deep(.help-checkbox) {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  margin-top: 4px;
  border: 1px solid #94a3b8;
  border-radius: 3px;
  background: #fff;
  font-size: 11px;
  color: #16a34a;
  flex-shrink: 0;
}

.help-markdown-body :deep(.help-callout) {
  margin: 12px 0;
  padding: 12px 14px;
  border-radius: 6px;
  border-left: 4px solid #64748b;
  background: #f8fafc;
  color: #334155;
}

.help-markdown-body :deep(.help-callout p) {
  margin: 4px 0;
}

.help-markdown-body :deep(.help-callout-li) {
  margin: 3px 0;
  padding-left: 6px;
}

.help-markdown-body :deep(.help-callout.is-tip) {
  border-left-color: #0284c7;
  background: #f0f9ff;
  color: #0c4a6e;
}

.help-markdown-body :deep(.help-callout.is-warn) {
  border-left-color: #d97706;
  background: #fffbeb;
  color: #78350f;
}

.help-markdown-body :deep(.help-callout.is-danger) {
  border-left-color: #dc2626;
  background: #fef2f2;
  color: #7f1d1d;
}

.help-markdown-body :deep(.help-callout.is-success) {
  border-left-color: #16a34a;
  background: #f0fdf4;
  color: #14532d;
}

.help-markdown-body :deep(.help-code-block) {
  margin: 12px 0;
  border-radius: 6px;
  overflow: hidden;
  border: 1px solid #1e293b;
  background: #0f172a;
}

.help-markdown-body :deep(.help-code-lang) {
  padding: 4px 12px;
  font-size: 11px;
  color: #94a3b8;
  background: #1e293b;
  font-family: monospace;
  text-transform: uppercase;
}

.help-markdown-body :deep(.help-code-block pre) {
  margin: 0;
  padding: 12px 14px;
  overflow-x: auto;
  color: #e2e8f0;
  font-family: Consolas, Monaco, 'Courier New', monospace;
  font-size: 12.5px;
  line-height: 1.55;
}

.help-markdown-body :deep(.help-table-wrap) {
  margin: 12px 0;
  overflow-x: auto;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
}

.help-markdown-body :deep(.help-table) {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.help-markdown-body :deep(.help-table th) {
  background: #f1f5f9;
  color: #0f172a;
  font-weight: 600;
  padding: 9px 12px;
  border-bottom: 1px solid #cbd5e1;
  border-right: 1px solid #e2e8f0;
  white-space: nowrap;
}

.help-markdown-body :deep(.help-table td) {
  padding: 8px 12px;
  border-bottom: 1px solid #e2e8f0;
  border-right: 1px solid #e2e8f0;
  vertical-align: top;
}

.help-markdown-body :deep(.help-table tr:nth-child(even) td) {
  background: #fafbfc;
}

.help-markdown-body :deep(.help-table th:last-child),
.help-markdown-body :deep(.help-table td:last-child) {
  border-right: none;
}

.help-pager {
  margin-top: 28px;
  padding-top: 16px;
  border-top: 1px solid #e2e8f0;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.pager-btn {
  padding: 12px 14px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 4px;
  transition: all 0.15s;
}

.pager-btn:hover {
  border-color: #409eff;
  background: #f0f9ff;
}

.pager-btn.is-next {
  text-align: right;
}

.pager-dir {
  font-size: 12px;
  color: #64748b;
}

.pager-title {
  font-size: 13px;
  font-weight: 600;
  color: #1d4ed8;
}

/* 右栏目录 */
.help-toc-aside {
  width: 220px;
  flex-shrink: 0;
  position: sticky;
  top: 0;
}

.toc-card {
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.toc-header {
  font-size: 13px;
  font-weight: 600;
  color: #1e293b;
}

.toc-scroll-container {
  max-height: calc(100vh - 280px);
  overflow-y: auto;
  padding-right: 4px;
  scrollbar-gutter: stable;
  scrollbar-width: thin;
  scrollbar-color: #cbd5e1 transparent;
}

.toc-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.toc-item {
  font-size: 12px;
  color: #475569;
  padding: 4px 8px;
  border-left: 2px solid transparent;
  cursor: pointer;
  line-height: 1.45;
  transition: all 0.15s;
}

.toc-item:hover {
  color: #2563eb;
}

.toc-item.is-h3 {
  padding-left: 18px;
  color: #64748b;
}

.toc-item.is-active {
  color: #1d4ed8;
  font-weight: 600;
  border-left-color: #2563eb;
  background: #f0f9ff;
}

/* 未上线模块占位视图 */
.planned-card {
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.planned-wrap {
  max-width: 560px;
  margin: 36px auto;
  text-align: center;
}

.planned-badge {
  width: 72px;
  height: 72px;
  margin: 0 auto 14px;
  border-radius: 16px;
  background: #f1f5f9;
  color: #475569;
  display: flex;
  align-items: center;
  justify-content: center;
}

.planned-title {
  margin: 0 0 8px;
  font-size: 20px;
  color: #1e293b;
}

.planned-desc {
  margin: 0 0 20px;
  font-size: 14px;
  color: #64748b;
  line-height: 1.6;
}

.planned-topics {
  text-align: left;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 14px 18px;
  margin-bottom: 22px;
}

.topics-title {
  font-size: 13px;
  font-weight: 600;
  color: #334155;
  margin-bottom: 8px;
}

.planned-topics ul {
  margin: 0;
  padding-left: 20px;
  font-size: 13px;
  color: #475569;
  line-height: 1.8;
}

.planned-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
}

@media (max-width: 1279px) {
  .help-toc-aside {
    display: none;
  }
}

@media (max-width: 767px) {
  .help-pager {
    grid-template-columns: 1fr;
  }

  .pager-btn.is-next {
    text-align: left;
  }
}
</style>

<style>
@media print {
  body.help-print-mode .layout-aside,
  body.help-print-mode .layout-header,
  body.help-print-mode .tags-view-container,
  body.help-print-mode .mobile-tabbar,
  body.help-print-mode .help-topbar-card,
  body.help-print-mode .help-sidebar,
  body.help-print-mode .help-toc-aside,
  body.help-print-mode .help-pager,
  body.help-print-mode .help-header-actions {
    display: none !important;
  }

  body.help-print-mode .jnpf-layout,
  body.help-print-mode .layout-container,
  body.help-print-mode .main-container,
  body.help-print-mode .layout-main {
    height: auto !important;
    overflow: visible !important;
    padding: 0 !important;
    background: #fff !important;
  }

  body.help-print-mode .article-card {
    border: none !important;
    box-shadow: none !important;
  }
}
</style>
