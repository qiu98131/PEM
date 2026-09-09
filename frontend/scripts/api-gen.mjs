/**
 * 从后端导出 OpenAPI，再调用 @hey-api/openapi-ts 生成 src/api/generated/
 */
import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const frontendRoot = dirname(dirname(fileURLToPath(import.meta.url)))
const repoRoot = dirname(frontendRoot)
const backendRoot = join(repoRoot, 'backend')
const specPath = join(frontendRoot, 'openapi.json')

function run(command, args, cwd) {
  const result = spawnSync(command, args, {
    cwd,
    stdio: 'inherit',
    env: process.env,
    windowsHide: true
  })
  if (result.error) {
    console.warn(`[api:gen] 启动失败 ${command}: ${result.error.message}`)
    return false
  }
  return result.status === 0
}

function exportOpenApi() {
  const pythonCandidates = [
    ['uv', ['run', 'python', 'scripts/export_openapi.py']],
    ['python', ['scripts/export_openapi.py']],
    ['py', ['-3', 'scripts/export_openapi.py']]
  ]

  const venvPython = join(backendRoot, 'venv', 'Scripts', 'python.exe')
  if (existsSync(venvPython)) {
    pythonCandidates.unshift([venvPython, ['scripts/export_openapi.py']])
  }

  for (const [cmd, args] of pythonCandidates) {
    console.log(`[api:gen] 尝试导出 OpenAPI: ${cmd} ${args.join(' ')}`)
    if (run(cmd, args, backendRoot)) {
      return true
    }
  }
  return false
}

if (!exportOpenApi()) {
  if (existsSync(specPath)) {
    console.warn('[api:gen] 后端导出失败，将使用已有 frontend/openapi.json')
  } else {
    console.error('[api:gen] 无法导出 OpenAPI，且不存在 frontend/openapi.json')
    process.exit(1)
  }
}

if (!existsSync(specPath)) {
  console.error('[api:gen] 未找到 OpenAPI 规范文件:', specPath)
  process.exit(1)
}

console.log('[api:gen] 正在生成 TypeScript 客户端 → src/api/generated/')
const openapiTsCli = join(frontendRoot, 'node_modules', '@hey-api', 'openapi-ts', 'bin', 'run.js')
const genOk = run(process.execPath, [openapiTsCli], frontendRoot)
if (!genOk) {
  process.exit(1)
}
console.log('[api:gen] 完成。生成产物位于 frontend/src/api/generated/ ，禁止手工修改。')
