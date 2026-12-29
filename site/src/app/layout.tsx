import type { Metadata, Viewport } from 'next'
import '@seridian/ui-kit/styles.css'
import './globals.css'
import { Header } from '@/components/Header'
import { Footer } from '@/components/Footer'
import { DESCRIPTION, NAME, SITE_URL, TAGLINE, abs } from '@/lib/site'

export const viewport: Viewport = { themeColor: '#071224', colorScheme: 'dark' }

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
    images: [{ url: abs('/og.png'), width: 1200, height: 630, alt: 'A beach kiosk with people in Blood Engine, over the words Blood Engine' }],
  },
  twitter: { card: 'summary_large_image', title: NAME, description: TAGLINE, images: [abs('/og.png')] },
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Header />
        <main id="main">{children}</main>
        <Footer />
      </body>
    </html>
  )
}
