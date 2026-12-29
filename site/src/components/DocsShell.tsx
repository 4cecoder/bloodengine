import Link from 'next/link'
import { groups, type Doc } from '@/lib/docs'
import { REPO } from '@/lib/site'

function Nav({ current }: { current: string }) {
  return (
    <nav aria-label="Docs">
      <p className="side-top">
        <Link href="/docs/" aria-current={current === '' ? 'page' : undefined}>All docs</Link>
      </p>
      {groups().map((g) => (
        <section key={g.name}>
          <h2>{g.name}</h2>
          <ul>
            {g.docs.map((d) => (
              <li key={d.slug}>
                <Link href={`/docs/${d.slug}/`} aria-current={d.slug === current ? 'page' : undefined}>
                  {d.title}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </nav>
  )
}

export function DocsShell({ doc }: { doc: Doc }) {
  return (
    <div className="wrap docs">
      <details className="side-mobile">
        <summary>Docs menu</summary>
        <Nav current={doc.slug} />
      </details>
      <aside className="side">
        <Nav current={doc.slug} />
      </aside>
      <article className="prose">
        <nav aria-label="Breadcrumb" className="crumbs">
          <Link href="/docs/">Docs</Link>
          {doc.slug !== '' && (
            <>
              <span aria-hidden="true"> / </span>
              <span aria-current="page">{doc.title}</span>
            </>
          )}
        </nav>
        <h1>{doc.slug === '' ? 'Docs' : doc.title}</h1>
        <div dangerouslySetInnerHTML={{ __html: doc.html }} />
        <p className="source">
          <a href={`${REPO}/blob/main/${doc.file}`}>See this page on GitHub</a>
        </p>
      </article>
    </div>
  )
}
