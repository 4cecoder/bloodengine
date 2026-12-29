// Serves out/ under /bloodengine, the way GitHub Pages will. Stop it with Ctrl-C when done.
import { existsSync, statSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const out = resolve(dirname(fileURLToPath(import.meta.url)), '../out')
const port = Number(process.env.PORT ?? 4173)
const base = '/bloodengine'

Bun.serve({
  port,
  hostname: '127.0.0.1',
  fetch(req) {
    let p = decodeURIComponent(new URL(req.url).pathname)
    if (!p.startsWith(`${base}/`) && p !== base) return new Response('not found', { status: 404 })
    p = p.slice(base.length) || '/'
    let file = join(out, p)
    if (!file.startsWith(out)) return new Response('no', { status: 403 })
    if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html')
    if (!existsSync(file)) return new Response(Bun.file(join(out, '404.html')), { status: 404 })
    return new Response(Bun.file(file))
  },
})
console.log(`http://127.0.0.1:${port}${base}/`)
