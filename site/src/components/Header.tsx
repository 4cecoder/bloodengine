import Link from 'next/link'
import { Button } from '@seridian/ui-kit'
import { REPO } from '@/lib/site'

export function Header() {
  return (
    <header className="site-header">
      <a className="skip" href="#main">Skip to content</a>
      <div className="wrap bar">
        <Link href="/" className="brand" aria-label="Blood Engine, home">
          <svg viewBox="0 0 64 64" width="26" height="26" aria-hidden="true">
            <path d="M32 6c8 11 16 20 16 31a16 16 0 0 1-32 0C16 26 24 17 32 6Z" fill="#5ee0e8" />
          </svg>
          <span>Blood Engine</span>
        </Link>
        <nav aria-label="Main" className="nav">
          <Link href="/docs/getting-started/">Start</Link>
          <Link href="/docs/">Docs</Link>
          <Link href="/docs/faq/">FAQ</Link>
          <Button asChild variant="outline" size="sm">
            <a href={REPO}>GitHub</a>
          </Button>
        </nav>
      </div>
    </header>
  )
}
