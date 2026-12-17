import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath, URL } from 'node:url'

import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

function readEnvPassword(filePath: string): string {
  if (!fs.existsSync(filePath)) return ''
  for (const rawLine of fs.readFileSync(filePath, 'utf-8').split(/\r?\n/)) {
    const line = rawLine.trim()
    if (!line || line.startsWith('#')) continue
    const match = line.match(/^API_PASSWORD\s*=\s*(.+)$/)
    if (!match) continue
    const value = match[1].trim()
    if (
      (value.startsWith('"') && value.endsWith('"')) ||
      (value.startsWith("'") && value.endsWith("'"))
    ) {
      return value.slice(1, -1)
    }
    return value
  }
  return ''
}

function resolveApiPassword(): string {
  if (process.env.API_PASSWORD) return process.env.API_PASSWORD
  const rootDir = fileURLToPath(new URL('..', import.meta.url))
  return (
    readEnvPassword(path.join(rootDir, 'backend', '.env')) ||
    readEnvPassword(path.join(rootDir, '.env'))
  )
}

const apiPassword = resolveApiPassword()

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        configure(proxy) {
          if (!apiPassword) return
          proxy.on('proxyReq', (proxyReq) => {
            proxyReq.setHeader('Authorization', `Bearer ${apiPassword}`)
          })
        },
      },
    },
  },
})
