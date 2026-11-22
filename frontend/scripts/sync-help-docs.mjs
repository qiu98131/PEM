/**
 * 将仓库根目录 docs/help/ 下的 Markdown 帮助文档同步镜像到 frontend/src/content/help/
 * 供 Vite ?raw 导入并支持 Docker 前端独立构建上下文打包。
 */
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readdirSync,
  rmSync,
  statSync
} from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const scriptDir = dirname(fileURLToPath(import.meta.url))
const frontendRoot = dirname(scriptDir)
const repoRoot = dirname(frontendRoot)
const sourceRoot = join(repoRoot, 'docs', 'help')
const targetRoot = join(frontendRoot, 'src', 'content', 'help')

if (!existsSync(sourceRoot)) {
  console.error(`[help:sync] 未找到源帮助文档目录: ${sourceRoot}`)
  process.exit(1)
}

mkdirSync(targetRoot, { recursive: true })

// 清理目标目录中的旧 .md 文件，保留 .ts 等源码文件（如 registry.ts）
function cleanOldMarkdown(dir) {
  for (const entry of readdirSync(dir)) {
    const fullPath = join(dir, entry)
    const st = statSync(fullPath)
    if (st.isDirectory()) {
      cleanOldMarkdown(fullPath)
      if (readdirSync(fullPath).length === 0) {
        rmSync(fullPath, { recursive: true, force: true })
      }
    } else if (entry.toLowerCase().endsWith('.md')) {
      rmSync(fullPath, { force: true })
    }
  }
}

let syncedCount = 0

function copyMarkdownTree(srcDir) {
  for (const entry of readdirSync(srcDir)) {
    const srcPath = join(srcDir, entry)
    const st = statSync(srcPath)
    if (st.isDirectory()) {
      copyMarkdownTree(srcPath)
    } else if (entry.toLowerCase().endsWith('.md')) {
      const rel = relative(sourceRoot, srcPath)
      const destPath = join(targetRoot, rel)
      mkdirSync(dirname(destPath), { recursive: true })
      copyFileSync(srcPath, destPath)
      syncedCount += 1
    }
  }
}

cleanOldMarkdown(targetRoot)
copyMarkdownTree(sourceRoot)

console.log(`[help:sync] 已同步 ${syncedCount} 份帮助文档 → frontend/src/content/help/`)
