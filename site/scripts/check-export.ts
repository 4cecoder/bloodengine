// Checks the static export in out/: every internal link and picture resolves, and every page has its metadata.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const out = resolve(dirname(fileURLToPath(import.meta.url)), '../out')
const base = '/bloodengine'
const site = 'https://4cecoder.github.io/bloodengine'
const problems: string[] = []
let pages = 0
let refs = 0

function walk(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const f = join(dir, n)
    return statSync(f).isDirectory() ? walk(f) : [f]
  })
}
const exists = (urlPath: string) => {
  const p = join(out, urlPath.slice(base.length))
  return existsSync(p) && (!statSync(p).isDirectory() || existsSync(join(p, 'index.html')))
}

for (const f of walk(out).filter((f) => f.endsWith('.html') && !f.endsWith('404.html'))) {
  pages++
  const html = readFileSync(f, 'utf8')
  const rel = f.slice(out.length)
  for (const m of html.matchAll(/\s(?:href|src)="([^"]+)"/g)) {
    const u = m[1]
    if (u.startsWith('#') || /^(mailto:|data:)/.test(u)) continue
    if (/^https?:/.test(u)) {
      if (u.startsWith(site) && !exists(u.slice(site.length) ? base + u.slice(site.length) : base + '/')) problems.push(`${rel}: dead absolute ${u}`)
      continue
    }
    refs++
    const path = u.split('#')[0].split('?')[0]
    if (!path.startsWith(base)) problems.push(`${rel}: link without base path ${u}`)
    else if (!exists(path)) problems.push(`${rel}: dead ${u}`)
  }
  for (const m of html.matchAll(/href="([^"#]*)#([^"]+)"/g)) {
    // anchors on same-site pages
    const target = m[1] === '' ? f : m[1].startsWith(base) ? join(out, m[1].slice(base.length), 'index.html') : null
    if (target && existsSync(target) && !readFileSync(target, 'utf8').includes(`id="${m[2]}"`)) problems.push(`${rel}: missing anchor #${m[2]} in ${m[1] || 'this page'}`)
  }
  const need = [/<title>[^<]+<\/title>/, /<meta name="description" content="[^"]+"/, /<link rel="canonical" href="https:\/\/4cecoder\.github\.io\/bloodengine\/[^"]*"/, /<meta property="og:title"/, /<meta property="og:description"/, /<meta property="og:image" content="https:\/\/4cecoder\.github\.io\/bloodengine\/og\.png"/, /<meta name="twitter:card" content="summary_large_image"/, /<meta name="twitter:image" content="https:\/\/4cecoder\.github\.io\/bloodengine\/og\.png"/]
  for (const re of need) if (!re.test(html)) problems.push(`${rel}: missing ${re}`)
}
for (const must of ['.nojekyll', 'robots.txt', 'sitemap.xml', 'og.png', 'icon.svg']) if (!existsSync(join(out, must))) problems.push(`missing ${must}`)
let gone = 0
for (const f of walk(out).filter((f) => f.endsWith('.html'))) gone += (readFileSync(f, 'utf8').match(/class="gone"/g) ?? []).length
console.log(`${gone} links to files that are not in the repository were shown as plain text`)
console.log(`${pages} pages, ${refs} internal references checked`)
if (problems.length) {
  console.log([...new Set(problems)].slice(0, 80).join('\n'), `\n${problems.length} problems`)
  process.exit(1)
}
console.log('ok')
