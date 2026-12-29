import type { Metadata } from 'next'
import { DocsShell } from '@/components/DocsShell'
import { getDoc } from '@/lib/docs'
import { abs } from '@/lib/site'

const description = 'Blood Engine docs by topic: netcode, people, drawing, land and plants, buildings, vehicles. Start with your first 10 minutes.'

export const metadata: Metadata = {
  title: 'Docs',
  description,
  alternates: { canonical: abs('/docs/') },
  openGraph: { title: 'Blood Engine docs', description, url: abs('/docs/'), images: [abs('/og.png')] },
  twitter: { card: 'summary_large_image', title: 'Blood Engine docs', description, images: [abs('/og.png')] },
}

export default async function Page() {
  return <DocsShell doc={await getDoc('')} />
}
