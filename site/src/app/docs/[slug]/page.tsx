import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { DocsShell } from '@/components/DocsShell'
import { allSlugs, getDoc } from '@/lib/docs'
import { abs } from '@/lib/site'

export const dynamicParams = false
export const generateStaticParams = () => allSlugs().map((slug) => ({ slug }))

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params
  const d = await getDoc(slug)
  const url = abs(`/docs/${slug}/`)
  const title = `${d.title} | Blood Engine docs`
  return {
    title: d.title,
    description: d.description,
    alternates: { canonical: url },
    openGraph: { type: 'article', title, description: d.description, url, images: [abs('/og.png')] },
    twitter: { card: 'summary_large_image', title, description: d.description, images: [abs('/og.png')] },
  }
}

export default async function Page({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params
  if (!allSlugs().includes(slug)) notFound()
  return <DocsShell doc={await getDoc(slug)} />
}
