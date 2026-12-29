// Copies the pictures the docs use into public/docs-assets, so the docs stay the single source.
// Generated on every build and not committed.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync } from 'node:fs'
import { dirname, extname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))

const docs = resolve(here, '../../docs')
const out = resolve(here, '../public/docs-assets')
const kinds = new Set(['.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp'])

rmSync(out, { recursive: true, force: true })
let n = 0
function walk(dir: string, rel: string) {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name)
    if (statSync(full).isDirectory()) walk(full, join(rel, name))
    else if (kinds.has(extname(name).toLowerCase())) {
      mkdirSync(join(out, rel), { recursive: true })
      cpSync(full, join(out, rel, name))
      n++
    }
  }
}
walk(docs, '')
// Pictures the docs show from elsewhere in the repo, for example apps/light_demo/room08.png
const root = resolve(docs, '..')
for (const name of (readdirSync(docs, { recursive: true }) as string[]).filter((f) => f.endsWith('.md'))) {
  for (const m of readFileSync(join(docs, name), 'utf8').matchAll(/!\[[^\]]*\]\((\.\.\/[^)\s]+)\)/g)) {
    const src = resolve(docs, dirname(name), m[1])
    if (!src.startsWith(`${root}/`) || !existsSync(src)) continue
    const dest = join(out, '_repo', src.slice(root.length + 1))
    mkdirSync(dirname(dest), { recursive: true })
    cpSync(src, dest)
    n++
  }
}
console.log(`synced ${n} pictures`)
