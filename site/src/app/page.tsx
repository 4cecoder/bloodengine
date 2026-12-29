import Link from 'next/link'
import { Badge, Button } from '@seridian/ui-kit'
import { groups } from '@/lib/docs'
import { DESCRIPTION, NAME, REPO, abs, asset } from '@/lib/site'

const pic = (p: string) => asset(`/docs-assets/${p}`)

const jsonLd = {
  '@context': 'https://schema.org',
  '@type': 'SoftwareSourceCode',
  name: NAME,
  description: DESCRIPTION,
  url: abs('/'),
  codeRepository: REPO,
  programmingLanguage: { '@type': 'ComputerLanguage', name: 'Blood', url: 'https://github.com/anomalyco/blood' },
  license: 'https://opensource.org/license/mit',
  image: abs('/og.png'),
  runtimePlatform: 'macOS (Metal)',
  keywords: 'open source game engine, multiplayer game engine, rollback netcode, deterministic simulation, 3D, NPC',
}

const gallery = [
  { src: 'pictures/deck-1.jpg', w: 1440, h: 900, alt: 'People at a table on a beach deck with a red parasol, the promenade and towers behind', cap: 'A table on a beach deck, with the promenade and towers of Barra behind.' },
  { src: 'pictures/deck-2.jpg', w: 1440, h: 900, alt: 'A man and a woman at a table on a deck above a crowded beach, a rail in front of them', cap: 'The same deck, looking out over a busy beach.' },
  { src: 'pictures/deck-3.jpg', w: 1240, h: 775, alt: 'A woman in an orange top drinking at a table beside a kiosk, a mosaic promenade beside her', cap: 'Beside a kiosk, on a mosaic promenade.' },
  { src: 'game/pictures/hospital/1.waiting.jpg', w: 864, h: 540, alt: 'A hospital waiting room with rows of blue chairs and bags left on seats', cap: 'The waiting room of the hospital, which has 13 floors.' },
  { src: 'game/pictures/rio-network.png', w: 900, h: 900, alt: 'A map of Barra da Tijuca in green relief with roads in white, yellow and red and the sea in blue', cap: 'The demo world from above. Map data © OpenStreetMap contributors; relief from Copernicus GLO-30.' },
]

function Row({ label, note, children, id }: { label: string; note?: React.ReactNode; children: React.ReactNode; id?: string }) {
  return (
    <section className="row" id={id}>
      <div className="wrap row-grid">
        <div className="label">
          <h2>{label}</h2>
          {note && <p>{note}</p>}
        </div>
        <div className="body">{children}</div>
      </div>
    </section>
  )
}

export default function Home() {
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />

      <section className="hero">
        <div className="wrap">
          <h1 className="wordmark">
            <svg viewBox="0 0 64 64" aria-hidden="true"><path d="M32 6c8 11 16 20 16 31a16 16 0 0 1-32 0C16 26 24 17 32 6Z" fill="#dc1f3a" /></svg>
            Blood Engine
          </h1>
          <p className="pitch">
            Build <span className="hl">multiplayer</span> 3D worlds
            <br />
            filled with <span className="hl">believable people</span>.
            <br />
            Free and <span className="hl">open source</span>.
          </p>
          <p className="warn">
            Early development. You can build and run it from source on a Mac today. There is no packaged download yet.
          </p>
          <div className="actions">
            <Button asChild size="lg"><Link href="/docs/getting-started/">Get started</Link></Button>
            <a className="star" href={REPO}><span aria-hidden="true">★</span> Star on GitHub</a>
          </div>
        </div>
        <figure className="wrap shot">
          <img src={pic('pictures/hero.jpg')} width={1130} height={706} alt="A bearded man in a cream shirt drinks from a red cup at a wooden table on a beach deck; a second man sits behind him, and the beach and towers of Barra da Tijuca stretch away" fetchPriority="high" />
          <figcaption>A beach bar in Rio, rendered in real time. <Badge variant="outline">Work in progress</Badge></figcaption>
        </figure>
      </section>

      <Row label="Why Blood Engine">
        <div className="trio">
          <div>
            <h3>Multiplayer from the start</h3>
            <p>
              Every player&apos;s machine works out exactly the same world, so the game sends button presses instead of the whole
              scene. If a message arrives late, the engine rewinds a moment and corrects itself. This is called rollback, and it
              keeps online play responsive. The netcode is based on <a href="https://github.com/PurrNet/Cheetah">PurrNet Cheetah</a>.
            </p>
          </div>
          <div>
            <h3>People, not mannequins</h3>
            <p>
              Characters come in every shape, with their own face, hair, clothes and way of walking. They look around, talk, sit
              down for a drink and decide what to do next.
            </p>
          </div>
          <div>
            <h3>Physics you can trust</h3>
            <p>
              Chairs slide and tip. Glasses fall and break. Cloth and hair move with the body. Objects share one physics system,
              so what happens to one can affect the next.
            </p>
          </div>
        </div>
      </Row>

      <Row label="The demo world" note="Barra da Tijuca, Rio de Janeiro">
        <p>
          We build the engine by making a real place with it: a stretch of Rio, with its beach, streets, hotel, hospital and
          mall, based on open map and height data.
        </p>
      </Row>

      <Row label="Screenshots" note="Straight from the engine, not retouched.">
        <ul className="gallery">
          {gallery.map((g) => (
            <li key={g.src}>
              <figure>
                <img src={pic(g.src)} width={g.w} height={g.h} alt={g.alt} loading="lazy" />
                <figcaption>{g.cap}</figcaption>
              </figure>
            </li>
          ))}
        </ul>
      </Row>

      <Row label="What works today" note={<>For details, see the <Link href="/docs/roadmap/">roadmap</Link>.</>}>
        <div className="two">
          <div>
            <h3 className="tab on">Ready to try</h3>
            <ul className="plain">
              <li>A seaside town you can walk around in</li>
              <li>Characters with faces, hair, clothes and everyday behaviour</li>
              <li>Physics for objects, joints, cloth and hair</li>
              <li>Realistic light, shadows, sky and weather</li>
              <li>Cars, buses, bikes and boats</li>
              <li>The building blocks of the netcode, tested on a simulated bad connection</li>
              <li>Scripts that play the game and take screenshots, for tests and AI coding agents</li>
            </ul>
          </div>
          <div>
            <h3 className="tab">Still to come</h3>
            <ul className="plain">
              <li>Online matches between real players</li>
              <li>A packaged download</li>
              <li>Windows and Linux support</li>
              <li>A visual editor</li>
              <li>A step-by-step guide to making your own game</li>
            </ul>
          </div>
        </div>
      </Row>

      <Row label="Try it" note="You need a Mac with Apple Silicon." id="run">
        <pre><code>{`curl -fsSL https://blood-lang.org/install.sh | sh   # Install the Blood language
export PATH="$HOME/.blood/bin:$PATH"
git clone https://github.com/4cecoder/bloodengine && cd bloodengine
blood run loopback_demo.main                        # Run the netcode demo`}</code></pre>
        <p>
          The demo simulates two players on a bad connection. If it ends with <code>same world: true</code>, both stayed in sync.
          Next, try the characters:
        </p>
        <pre><code>{`tools/human/build.sh                    # Once: downloads the body models (170 MB)
blood run --release anim_demo.main      # Saves a walk to out/, frame by frame
blood run --release human_demo.main     # Saves four people to out/people.obj
blood run --release viewer.main         # Opens a window: drag to look around, press F for the face`}</code></pre>
        <p className="dim">
          New to this? Follow the step-by-step guide: <Link href="/docs/getting-started/">Your first 10 minutes</Link>.
        </p>
      </Row>

      <Row label="Documentation" note={<Link href="/docs/">Browse all topics</Link>}>
        <div className="doc-groups">
          {groups().map((g) => (
            <div key={g.name}>
              <h3>{g.name}</h3>
              <ul className="plain">
                {g.docs.slice(0, 4).map((d) => (
                  <li key={d.slug}><Link href={`/docs/${d.slug}/`}>{d.title}</Link></li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </Row>

      <Row label="Get involved">
        <p>Blood Engine is built in the open. Try a demo, report what breaks, or send your first change.</p>
        <div className="actions">
          <Button asChild><a href={REPO}>Star on GitHub</a></Button>
          <Button asChild variant="outline"><a href={`${REPO}/blob/main/CONTRIBUTING.md`}>How to contribute</a></Button>
        </div>
      </Row>
    </>
  )
}
