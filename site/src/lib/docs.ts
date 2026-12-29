import { execFileSync } from 'node:child_process'
import { readdirSync, readFileSync } from 'node:fs'
import { basename, dirname, join, posix, relative, resolve } from 'node:path'
import { unified } from 'unified'
import remarkParse from 'remark-parse'
import remarkGfm from 'remark-gfm'
import remarkRehype from 'remark-rehype'
import rehypeSlug from 'rehype-slug'
import rehypeStringify from 'rehype-stringify'
import { visit } from 'unist-util-visit'
import type { Element, Root, Text } from 'hast'
import { BASE, REPO } from './site'

const ROOT = resolve(process.cwd(), '..')
const DOCS = join(ROOT, 'docs')

export type DocLink = { slug: string; title: string; note: string }
export type DocGroup = { name: string; docs: DocLink[] }
export type Doc = { slug: string; title: string; description: string; html: string; file: string }

export const slugOf = (file: string) => basename(file, '.md').toLowerCase().replace(/_/g, '-')

// What is in the repo, from git, so a link to something that is not there is not sent to a GitHub 404.
const tracked = new Set<string>()
const dirs = new Set<string>([''])
for (const f of execFileSync('git', ['ls-files', '-z'], { cwd: ROOT, maxBuffer: 1 << 28 }).toString().split('\0').filter(Boolean)) {
  tracked.add(f)
  for (let d = posix.dirname(f); d !== '.' && !dirs.has(d); d = posix.dirname(d)) dirs.add(d)
}
export const missingLinks: string[] = []

// Pages live in folders (docs/start, docs/engine, ...). A page's slug is its file name, so names must be unique across folders.
const files = (readdirSync(DOCS, { recursive: true }) as string[]).map((f) => f.split('\\').join('/')).filter((f) => f.endsWith('.md'))
const bySlug = new Map(files.map((f) => [slugOf(f), f]))

export const allSlugs = () => files.filter((f) => f !== 'README.md').map(slugOf)

/** The sidebar is docs/README.md: "## Group" headings with "- [Title](FILE.md): note" bullets. */
export function groups(): DocGroup[] {
  const out: DocGroup[] = []
  for (const line of readFileSync(join(DOCS, 'README.md'), 'utf8').split('\n')) {
    const h = /^## (.+)$/.exec(line)
    if (h) out.push({ name: h[1], docs: [] })
    const b = /^- \[([^\]]+)\]\(([^)]+\.md)\)(?:: (.*))?$/.exec(line)
    if (b && out.length) out[out.length - 1].docs.push({ slug: slugOf(b[2]), title: b[1], note: b[3] ?? '' })
  }
  return out
}

const textOf = (n: Element | Text): string =>
  n.type === 'text' ? n.value : (n.children as (Element | Text)[]).map(textOf).join('')

/** GitHub URL of a path in the repo, or null if git has no such file or folder. */
function blobUrl(abs: string, hash: string) {
  const rel = relative(ROOT, abs).split('\\').join('/')
  const kind = tracked.has(rel) ? 'blob' : dirs.has(rel) ? 'tree' : null
  return kind && `${REPO}/${kind}/main/${rel}${hash}`
}

/** Links and pictures in a doc, as they were written for the repo, made to work on the site. */
function rewrite(file: string) {
  const dir = dirname(join(DOCS, file))
  return (tree: Root, vfile: { data: Record<string, unknown> }) => {
    let title = ''
    let description = ''
    tree.children = tree.children.filter((n) => {
      if (!title && n.type === 'element' && n.tagName === 'h1') {
        title = textOf(n)
        return false
      }
      return true
    })
    for (const n of tree.children) {
      if (!description && n.type === 'element' && n.tagName === 'p') description = textOf(n).replace(/\s+/g, ' ').trim()
    }
    visit(tree, 'element', (el, index, parent) => {
      if (el.tagName === 'a' && typeof el.properties.href === 'string') {
        const href = el.properties.href
        if (/^[a-z][a-z0-9+.-]*:/i.test(href)) {
          el.properties.rel = ['noopener']
        } else if (!href.startsWith('#')) {
          const [path, hash = ''] = href.split('#')
          const h = hash ? `#${hash}` : ''
          const target = resolve(dir, decodeURIComponent(path))
          if (target === join(DOCS, 'README.md')) el.properties.href = `${BASE}/docs/${h}`
          else if (target.startsWith(`${DOCS}/`) && target.endsWith('.md') && bySlug.has(slugOf(target)))
            el.properties.href = `${BASE}/docs/${slugOf(target)}/${h}`
          else if (target.startsWith(ROOT)) {
            const url = blobUrl(target, h)
            if (url) el.properties.href = url
            else {
              missingLinks.push(`${file}: ${href}`)
              el.tagName = 'span'
              el.properties = { className: ['gone'], title: 'Not in the repository (yet)' }
            }
          }
        }
      }
      if (el.tagName === 'img' && typeof el.properties.src === 'string' && !/^[a-z][a-z0-9+.-]*:/i.test(el.properties.src)) {
        const target = resolve(dir, el.properties.src)
        const inDocs = target.startsWith(`${DOCS}/`)
        const rel = relative(inDocs ? DOCS : ROOT, target).split('\\').join('/')
        el.properties.src = `${BASE}/docs-assets/${inDocs ? '' : '_repo/'}${posix.normalize(rel)}`
        el.properties.loading = 'lazy'
      }
    })
    visit(tree, 'element', (el, index, parent) => {
      if (el.tagName === 'table' && parent && typeof index === 'number') {
        parent.children[index] = {
          type: 'element',
          tagName: 'div',
          properties: { className: ['table-wrap'], tabIndex: 0, role: 'region', 'aria-label': 'Table, scrolls sideways' },
          children: [el],
        }
        return 'skip'
      }
    })
    vfile.data.title = title
    vfile.data.description = description
  }
}

export async function getDoc(slug: string): Promise<Doc> {
  const file = slug === '' ? 'README.md' : bySlug.get(slug)
  if (!file) throw new Error(`no doc ${slug}`)
  const out = await unified()
    .use(remarkParse)
    .use(remarkGfm)
    .use(remarkRehype)
    .use(rehypeSlug)
    .use(rewrite, file)
    .use(rehypeStringify)
    .process(readFileSync(join(DOCS, file), 'utf8'))
  const d = out.data as { title: string; description: string }
  const description = d.description.length > 200 ? `${d.description.slice(0, 197).replace(/\s+\S*$/, '')}...` : d.description
  return { slug, title: d.title || slug, description, html: String(out), file: `docs/${file}` }
}
