export interface HelpTocItem {
  id: string
  level: 2 | 3
  text: string
}

export interface RenderedMarkdown {
  html: string
  toc: HelpTocItem[]
}

export interface SearchableChapter {
  id: string
  title: string
  shortTitle: string
  moduleId: string
  moduleName: string
  markdown: string
}

export interface HelpSearchHit {
  chapterId: string
  chapterTitle: string
  moduleId: string
  moduleName: string
  headingId: string
  headingText: string
  snippetHtml: string
  score: number
}

function escapeHtml(raw: string): string {
  return raw
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function unescapePipe(cell: string): string {
  return cell.replace(/\\\|/g, '|')
}

function stripInlineMarkdown(text: string): string {
  return text
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/__([^_]+)__/g, '$1')
    .replace(/\*([^*]+)\*/g, '$1')
    .replace(/~~([^~]+)~~/g, '$1')
    .replace(/\\\|/g, '|')
    .replace(/<br\s*\/?>/gi, ' ')
    .trim()
}

function formatInline(raw: string, allowBr = false): string {
  const codeTokens: string[] = []
  const linkTokens: string[] = []

  // 先转义 HTML 字符，保证内容 XSS 安全
  let s = escapeHtml(raw)

  // 仅在显式允许（如表格单元格）时保留 <br> 换行
  const brMarker = '\uE000BR_TOKEN\uE000'
  if (allowBr) {
    s = s.replace(/&lt;br\s*\/?&gt;/gi, brMarker)
  }

  // 保护行内代码片段，避免内部星号或链接语法被二次解析
  s = s.replace(/`([^`]+)`/g, (_, codeBody: string) => {
    const idx = codeTokens.length
    codeTokens.push(`<code class="help-inline-code">${codeBody}</code>`)
    return `\uE000CODE_${idx}\uE000`
  })

  // 解析 Markdown 链接，区分站内帮助章节 (#doc:)、站内路由 (/xxx)、锚点 (#xxx) 与外链
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, labelText: string, rawHref: string) => {
    const idx = linkTokens.length
    const cleanHref = rawHref.replace(/&amp;/g, '&').trim()
    let htmlLink = labelText

    if (cleanHref.startsWith('#doc:')) {
      const docId = escapeHtml(cleanHref.slice(5))
      htmlLink = `<a href="javascript:void(0)" class="help-link is-doc" data-help-doc="${docId}">${labelText}</a>`
    } else if (cleanHref.startsWith('#')) {
      const anchor = escapeHtml(cleanHref.slice(1))
      htmlLink = `<a href="javascript:void(0)" class="help-link is-anchor" data-help-anchor="${anchor}">${labelText}</a>`
    } else if (cleanHref.startsWith('/') && !cleanHref.startsWith('//')) {
      const routePath = escapeHtml(cleanHref)
      htmlLink = `<a href="javascript:void(0)" class="help-link is-route" data-help-route="${routePath}">${labelText}</a>`
    } else if (/^https?:\/\//i.test(cleanHref)) {
      const extUrl = escapeHtml(cleanHref)
      htmlLink = `<a href="${extUrl}" class="help-link is-ext" target="_blank" rel="noopener noreferrer">${labelText}</a>`
    }

    linkTokens.push(htmlLink)
    return `\uE000LINK_${idx}\uE000`
  })

  // 行内强调与删除线
  s = s
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/__([^_]+)__/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>')
    .replace(/~~([^~]+)~~/g, '<del>$1</del>')

  // 还原链接、行内代码和换行
  s = s.replace(/\uE000LINK_(\d+)\uE000/g, (_, i: string) => linkTokens[Number(i)] ?? '')
  s = s.replace(/\uE000CODE_(\d+)\uE000/g, (_, i: string) => codeTokens[Number(i)] ?? '')
  if (allowBr) {
    s = s.split(brMarker).join('<br />')
  }

  return s
}

function splitTableRow(line: string): string[] {
  let trimmed = line.trim()
  if (trimmed.startsWith('|')) trimmed = trimmed.slice(1)
  if (trimmed.endsWith('|') && !trimmed.endsWith('\\|')) trimmed = trimmed.slice(0, -1)

  const cells: string[] = []
  let current = ''
  for (let i = 0; i < trimmed.length; i += 1) {
    const ch = trimmed[i]
    if (ch === '\\' && trimmed[i + 1] === '|') {
      current += '\\|'
      i += 1
    } else if (ch === '|') {
      cells.push(unescapePipe(current.trim()))
      current = ''
    } else {
      current += ch
    }
  }
  cells.push(unescapePipe(current.trim()))
  return cells
}

function isTableDelimiterLine(line: string): boolean {
  const trimmed = line.trim()
  if (!trimmed.includes('|') || !trimmed.includes('-')) return false
  return /^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(trimmed)
}

function parseTableAlignments(delimiterLine: string): Array<'left' | 'center' | 'right'> {
  return splitTableRow(delimiterLine).map((cell) => {
    const c = cell.trim()
    if (c.startsWith(':') && c.endsWith(':')) return 'center'
    if (c.endsWith(':')) return 'right'
    return 'left'
  })
}

function detectCalloutType(firstLine: string): 'tip' | 'warn' | 'danger' | 'success' | 'note' {
  const plain = stripInlineMarkdown(firstLine)
  if (plain.startsWith('💡') || plain.startsWith('提示') || plain.startsWith('小技巧')) return 'tip'
  if (plain.startsWith('⚠️') || plain.startsWith('⚠') || plain.startsWith('注意') || plain.startsWith('避坑')) return 'warn'
  if (plain.startsWith('🚫') || plain.startsWith('❌') || plain.startsWith('严禁') || plain.startsWith('红线')) return 'danger'
  if (plain.startsWith('✅') || plain.startsWith('✔') || plain.startsWith('要点') || plain.startsWith('成功')) return 'success'
  return 'note'
}

interface ListItemNode {
  indent: number
  ordered: boolean
  text: string
  checked: boolean | null
}

function matchListLine(line: string): ListItemNode | null {
  const unordered = line.match(/^(\s*)([-*+])\s+(.*)$/)
  if (unordered) {
    const indent = unordered[1].replace(/\t/g, '  ').length
    const body = unordered[3]
    const taskMatch = body.match(/^\[( |x|X)\]\s+(.*)$/)
    if (taskMatch) {
      return {
        indent,
        ordered: false,
        text: taskMatch[2],
        checked: taskMatch[1].toLowerCase() === 'x'
      }
    }
    return { indent, ordered: false, text: body, checked: null }
  }
  const ordered = line.match(/^(\s*)(\d+)\.\s+(.*)$/)
  if (ordered) {
    return {
      indent: ordered[1].replace(/\t/g, '  ').length,
      ordered: true,
      text: ordered[3],
      checked: null
    }
  }
  return null
}

function renderListBlock(lines: string[]): string {
  const stack: Array<{ tag: 'ul' | 'ol'; indent: number; liOpen: boolean }> = []
  const out: string[] = []

  const closeTopLi = () => {
    const top = stack[stack.length - 1]
    if (top && top.liOpen) {
      out.push('</li>')
      top.liOpen = false
    }
  }

  const closeAllUntil = (targetIndent: number, targetTag?: 'ul' | 'ol') => {
    while (stack.length > 0) {
      const top = stack[stack.length - 1]
      if (top.indent > targetIndent || (targetTag && top.indent === targetIndent && top.tag !== targetTag)) {
        closeTopLi()
        out.push(`</${top.tag}>`)
        stack.pop()
      } else {
        break
      }
    }
  }

  for (const rawLine of lines) {
    const item = matchListLine(rawLine)
    if (!item) {
      // 非列表缩进续行，追加到当前列表项末尾
      const trimmed = rawLine.trim()
      if (trimmed) {
        out.push(`<div class="help-list-cont">${formatInline(trimmed)}</div>`)
      }
      continue
    }

    const tag: 'ul' | 'ol' = item.ordered ? 'ol' : 'ul'
    closeAllUntil(item.indent, tag)

    if (stack.length === 0 || stack[stack.length - 1].indent < item.indent) {
      const cls = tag === 'ul' ? 'help-ul' : 'help-ol'
      out.push(`<${tag} class="${cls}">`)
      stack.push({ tag, indent: item.indent, liOpen: false })
    }

    closeTopLi()
    const top = stack[stack.length - 1]
    top.liOpen = true

    if (item.checked !== null) {
      const checkedAttr = item.checked ? 'checked' : ''
      const doneClass = item.checked ? ' is-checked' : ''
      out.push(
        `<li class="help-task-item${doneClass}"><span class="help-checkbox ${checkedAttr}">${item.checked ? '✓' : ''}</span><span class="help-task-text">${formatInline(item.text)}</span>`
      )
    } else {
      out.push(`<li>${formatInline(item.text)}`)
    }
  }

  closeAllUntil(-1)
  return out.join('')
}

function isBlockStart(lines: string[], idx: number): boolean {
  const line = lines[idx]
  const trimmed = line.trim()
  if (!trimmed) return true
  if (/^```/.test(trimmed)) return true
  if (/^(#{1,4})\s+/.test(trimmed)) return true
  if (/^(-{3,}|\*{3,})$/.test(trimmed)) return true
  if (/^>\s?/.test(trimmed)) return true
  if (matchListLine(line) !== null) return true
  if (trimmed.includes('|') && idx + 1 < lines.length && isTableDelimiterLine(lines[idx + 1])) return true
  return false
}

export function renderHelpMarkdown(markdown: string): RenderedMarkdown {
  const lines = markdown.replace(/\r\n/g, '\n').split('\n')
  const htmlParts: string[] = []
  const toc: HelpTocItem[] = []
  let secCounter = 0
  let i = 0

  while (i < lines.length) {
    const line = lines[i]
    const trimmed = line.trim()

    if (!trimmed) {
      i += 1
      continue
    }

    // 1. 围栏代码块
    const fenceMatch = trimmed.match(/^```([\w-]*)\s*$/)
    if (fenceMatch) {
      const lang = fenceMatch[1]
      const codeLines: string[] = []
      i += 1
      while (i < lines.length && !/^```\s*$/.test(lines[i].trim())) {
        codeLines.push(lines[i])
        i += 1
      }
      if (i < lines.length) i += 1
      const langBadge = lang ? `<div class="help-code-lang">${escapeHtml(lang)}</div>` : ''
      htmlParts.push(
        `<div class="help-code-block">${langBadge}<pre><code>${escapeHtml(codeLines.join('\n'))}</code></pre></div>`
      )
      continue
    }

    // 2. 分割线
    if (/^(-{3,}|\*{3,})$/.test(trimmed)) {
      htmlParts.push('<hr class="help-divider" />')
      i += 1
      continue
    }

    // 3. 标题 H1 ~ H4
    const headingMatch = trimmed.match(/^(#{1,4})\s+(.+)$/)
    if (headingMatch) {
      const level = headingMatch[1].length as 1 | 2 | 3 | 4
      const rawHeading = headingMatch[2].trim()
      secCounter += 1
      const id = `sec-${secCounter}`
      if (level === 2 || level === 3) {
        toc.push({
          id,
          level,
          text: stripInlineMarkdown(rawHeading)
        })
      }
      htmlParts.push(`<h${level} id="${id}" class="help-h${level}">${formatInline(rawHeading)}</h${level}>`)
      i += 1
      continue
    }

    // 4. 提示框 / 引用块
    if (/^>\s?/.test(trimmed)) {
      const quoteLines: string[] = []
      while (i < lines.length && /^>\s?/.test(lines[i].trim())) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ''))
        i += 1
      }
      const firstNonEmpty = quoteLines.find((l) => l.trim().length > 0) || ''
      const calloutType = detectCalloutType(firstNonEmpty)
      const bodyHtml = quoteLines
        .map((ql) => {
          const qt = ql.trim()
          if (!qt) return ''
          if (/^[-*+]\s+/.test(qt)) {
            return `<div class="help-callout-li">• ${formatInline(qt.replace(/^[-*+]\s+/, ''))}</div>`
          }
          if (/^\d+\.\s+/.test(qt)) {
            return `<div class="help-callout-li">${formatInline(qt)}</div>`
          }
          return `<p>${formatInline(qt)}</p>`
        })
        .join('')
      htmlParts.push(`<blockquote class="help-callout is-${calloutType}">${bodyHtml}</blockquote>`)
      continue
    }

    // 5. GFM 表格
    if (trimmed.includes('|') && i + 1 < lines.length && isTableDelimiterLine(lines[i + 1])) {
      const headers = splitTableRow(lines[i])
      const aligns = parseTableAlignments(lines[i + 1])
      i += 2
      const rows: string[][] = []
      while (i < lines.length) {
        const rTrim = lines[i].trim()
        if (!rTrim || !rTrim.includes('|')) break
        rows.push(splitTableRow(lines[i]))
        i += 1
      }
      const thead = headers
        .map((cell, idx) => {
          const align = aligns[idx] || 'left'
          return `<th style="text-align: ${align};">${formatInline(cell, true)}</th>`
        })
        .join('')
      const tbody = rows
        .map((row) => {
          const tds = headers
            .map((_, idx) => {
              const align = aligns[idx] || 'left'
              const val = row[idx] ?? ''
              return `<td style="text-align: ${align};">${formatInline(val, true)}</td>`
            })
            .join('')
          return `<tr>${tds}</tr>`
        })
        .join('')
      htmlParts.push(
        `<div class="help-table-wrap"><table class="help-table"><thead><tr>${thead}</tr></thead><tbody>${tbody}</tbody></table></div>`
      )
      continue
    }

    // 6. 有序 / 无序 / 任务清单列表
    if (matchListLine(line) !== null) {
      const listLines: string[] = []
      while (i < lines.length) {
        const cur = lines[i]
        const curTrim = cur.trim()
        if (!curTrim) {
          // 如果空行后面紧跟列表项，则合并入同一列表；否则结束列表
          if (i + 1 < lines.length && matchListLine(lines[i + 1]) !== null) {
            i += 1
            continue
          }
          break
        }
        if (matchListLine(cur) !== null || /^\s{2,}\S/.test(cur)) {
          listLines.push(cur)
          i += 1
        } else {
          break
        }
      }
      htmlParts.push(renderListBlock(listLines))
      continue
    }

    // 7. 普通段落
    const paraLines: string[] = []
    while (i < lines.length && !isBlockStart(lines, i)) {
      paraLines.push(lines[i].trim())
      i += 1
    }
    if (paraLines.length > 0) {
      htmlParts.push(`<p class="help-p">${formatInline(paraLines.join(' '))}</p>`)
    } else {
      i += 1
    }
  }

  return {
    html: htmlParts.join('\n'),
    toc
  }
}

interface SearchSection {
  headingId: string
  headingText: string
  plainBody: string
}

function extractSectionsForSearch(chapter: SearchableChapter): SearchSection[] {
  const lines = chapter.markdown.replace(/\r\n/g, '\n').split('\n')
  const sections: SearchSection[] = []
  let secCounter = 0
  let inCodeFence = false

  let currentHeadingId = ''
  let currentHeadingText = chapter.shortTitle || chapter.title
  let buffer: string[] = []

  const flush = () => {
    const joined = buffer
      .map((l) => stripInlineMarkdown(l.replace(/^>\s?/, '').replace(/^[-*+]\s+/, '').replace(/^\d+\.\s+/, '')))
      .filter(Boolean)
      .join(' ')
      .replace(/\s+/g, ' ')
      .trim()
    sections.push({
      headingId: currentHeadingId,
      headingText: currentHeadingText,
      plainBody: joined
    })
    buffer = []
  }

  for (const line of lines) {
    const trimmed = line.trim()
    if (/^```/.test(trimmed)) {
      inCodeFence = !inCodeFence
      continue
    }
    if (inCodeFence) continue

    const hMatch = trimmed.match(/^(#{1,4})\s+(.+)$/)
    if (hMatch) {
      if (buffer.length > 0 || currentHeadingId) {
        flush()
      }
      secCounter += 1
      currentHeadingId = `sec-${secCounter}`
      currentHeadingText = stripInlineMarkdown(hMatch[2])
      continue
    }
    if (/^(-{3,}|\*{3,})$/.test(trimmed) || isTableDelimiterLine(trimmed)) {
      continue
    }
    if (trimmed.includes('|')) {
      buffer.push(splitTableRow(trimmed).join(' '))
    } else if (trimmed) {
      buffer.push(trimmed)
    }
  }
  flush()

  return sections
}

function buildHighlightedSnippet(text: string, terms: string[]): string {
  const lower = text.toLowerCase()
  let firstPos = -1
  for (const t of terms) {
    const p = lower.indexOf(t)
    if (p !== -1 && (firstPos === -1 || p < firstPos)) {
      firstPos = p
    }
  }
  const start = Math.max(0, firstPos === -1 ? 0 : firstPos - 28)
  const end = Math.min(text.length, start + 115)
  let rawSlice = text.slice(start, end)
  if (start > 0) rawSlice = `...${rawSlice}`
  if (end < text.length) rawSlice = `${rawSlice}...`

  let escaped = escapeHtml(rawSlice)
  // 按长度降序替换高亮，避免短词破坏长词匹配标签
  const sortedTerms = [...terms].sort((a, b) => b.length - a.length)
  for (const term of sortedTerms) {
    const safeTerm = escapeHtml(term).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    if (!safeTerm) continue
    const regex = new RegExp(`(${safeTerm})`, 'gi')
    escaped = escaped.replace(regex, '<mark class="help-search-mark">$1</mark>')
  }
  return escaped
}

export function searchHelpChapters(query: string, chapters: SearchableChapter[]): HelpSearchHit[] {
  const trimmed = query.trim().toLowerCase()
  if (!trimmed) return []

  const terms = trimmed.split(/\s+/).filter(Boolean)
  if (terms.length === 0) return []

  const hits: HelpSearchHit[] = []

  for (const chapter of chapters) {
    const sections = extractSectionsForSearch(chapter)
    for (const sec of sections) {
      const titleLower = `${chapter.title} ${chapter.shortTitle}`.toLowerCase()
      const headingLower = sec.headingText.toLowerCase()
      const bodyLower = sec.plainBody.toLowerCase()
      const combined = `${titleLower} ${headingLower} ${bodyLower}`

      if (!terms.every((t) => combined.includes(t))) continue

      let score = 0
      for (const t of terms) {
        if (titleLower.includes(t)) score += 6
        if (headingLower.includes(t)) score += 10
        if (bodyLower.includes(t)) score += 2
      }

      const snippetSource = sec.plainBody || sec.headingText
      hits.push({
        chapterId: chapter.id,
        chapterTitle: chapter.title,
        moduleId: chapter.moduleId,
        moduleName: chapter.moduleName,
        headingId: sec.headingId,
        headingText: sec.headingText,
        snippetHtml: buildHighlightedSnippet(snippetSource, terms),
        score
      })
    }
  }

  return hits
    .sort((a, b) => b.score - a.score)
    .slice(0, 20)
}
