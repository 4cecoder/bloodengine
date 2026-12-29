import type { MetadataRoute } from 'next'
import { allSlugs } from '@/lib/docs'
import { abs } from '@/lib/site'

export const dynamic = 'force-static'

export default function sitemap(): MetadataRoute.Sitemap {
  const pages = ['/', '/docs/', ...allSlugs().map((s) => `/docs/${s}/`)]
  return pages.map((p) => ({ url: abs(p) }))
}
