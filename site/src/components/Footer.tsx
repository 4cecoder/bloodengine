import Link from 'next/link'
import { REPO } from '@/lib/site'

export function Footer() {
  return (
    <footer className="site-footer">
      <div className="wrap foot">
        <p>
          Blood Engine is free under the <a href={`${REPO}/blob/main/LICENSE`}>MIT licence</a> and written in the{' '}
          <a href="https://github.com/anomalyco/blood">Blood</a> language. It includes work from other open source projects, credited in the{' '}
          <a href={`${REPO}#licence`}>README</a>.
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
