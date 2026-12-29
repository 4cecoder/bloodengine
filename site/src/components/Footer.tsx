import Link from 'next/link'
import { REPO } from '@/lib/site'

export function Footer() {
  return (
    <footer className="site-footer">
      <div className="wrap foot">
        <p>
          Blood Engine is written in <a href="https://github.com/anomalyco/blood">Blood</a> (this is the engine's site, not the language's). It is <a href={`${REPO}/blob/main/LICENSE`}>MIT licensed</a>. Parts are ported from other projects under their own
          licences, listed in the <a href={`${REPO}#licence`}>README</a>.
        </p>
        <ul>
          <li><a href={REPO}>GitHub</a></li>
          <li><Link href="/docs/">Docs</Link></li>
          <li><a href={`${REPO}/issues`}>Issues</a></li>
          <li><a href="https://seridian.dev">Made by Seridian</a></li>
        </ul>
      </div>
    </footer>
  )
}
