import type { Metadata, Viewport } from 'next'
import localFont from 'next/font/local'
import '@seridian/ui-kit/styles.css'
import './globals.css'
import { Header } from '@/components/Header'
import { Footer } from '@/components/Footer'
import { DESCRIPTION, NAME, SITE_URL, TAGLINE, abs } from '@/lib/site'

const anton = localFont({ src: '../../vendor/landing-base/public/fonts/anton.woff2', variable: '--font-anton', display: 'swap' })
const mono = localFont({
  src: [
    { path: '../../vendor/landing-base/public/fonts/openmono-regular-latin.woff2', weight: '400' },
    { path: '../../vendor/landing-base/public/fonts/openmono-bold-latin.woff2', weight: '700' },
  ],
  variable: '--font-mono',
  display: 'swap',
})
const cond = localFont({
  src: [
    { path: '../../vendor/landing-base/public/fonts/openmono-cond-300.woff2', weight: '300' },
    { path: '../../vendor/landing-base/public/fonts/openmono-cond-500.woff2', weight: '500' },
  ],
  variable: '--font-cond',
  display: 'swap',
})

export const viewport: Viewport = { themeColor: '#0a0a0a', colorScheme: 'dark' }

export const metadata: Metadata = {
  metadataBase: new URL(`${SITE_URL}/`),
  title: { default: `${NAME}: open source multiplayer 3D game engine`, template: `%s | ${NAME}` },
  description: DESCRIPTION,
  applicationName: NAME,
  alternates: { canonical: abs('/') },
  openGraph: {
    type: 'website',
    siteName: NAME,
    title: NAME,
    description: TAGLINE,
    url: abs('/'),
    images: [{ url: abs('/og.png'), width: 1200, height: 630, alt: 'Two men at a wooden table on a beach deck, drawn by Blood Engine, beside the words Blood Engine' }],
  },
  twitter: { card: 'summary_large_image', title: NAME, description: TAGLINE, images: [abs('/og.png')] },
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${anton.variable} ${mono.variable} ${cond.variable}`}>
      <body>
        <Header />
        <main id="main">{children}</main>
        <Footer />
      </body>
    </html>
  )
}
