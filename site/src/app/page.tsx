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
  { src: 'pictures/sunset.jpg', w: 1600, h: 900, alt: 'Two people on a red cycle path at sunset, a woman in a straw hat sitting on the verge beside it', cap: 'Sunset on the promenade.' },
  { src: 'pictures/coast.jpg', w: 1600, h: 900, alt: 'Waves, a long beach with parasols, white towers and mountains, seen from the air', cap: 'The same coast from the air.' },
  { src: 'pictures/dusk.jpg', w: 1600, h: 900, alt: 'A promenade at dusk, palms, lit windows in the towers and a street lamp', cap: 'Dusk, as the windows light up.' },
  { src: 'pictures/rooftop.jpg', w: 1600, h: 900, alt: 'A hotel roof terrace with green sofas and a glass rail, looking along the coast into the sun', cap: 'The roof terrace of the hotel.' },
  { src: 'pictures/lobby.jpg', w: 1600, h: 900, alt: 'A hotel lobby with a long front desk, evening sun through tall windows across a polished floor', cap: 'Evening sun in the hotel lobby.' },
  { src: 'pictures/mountains.jpg', w: 1600, h: 900, alt: 'Hundreds of towers with a lagoon and mountains behind them under heavy cloud', cap: 'The city, the lagoon and the mountains.' },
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
            Build <span className="hl">multiplayer</span> 3D worlds{' '}
            <br />
            filled with <span className="hl">believable people</span>.{' '}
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
          <img src={pic('pictures/hero.jpg')} width={1600} height={900} alt="Evening on the beach at Barra da Tijuca: people on the sand and on a mosaic promenade, two palms, and towers in low sun" fetchPriority="high" />
          <figcaption>Evening in Barra da Tijuca, rendered in real time. <Badge variant="outline">Work in progress</Badge></figcaption>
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

      <Row label="Screenshots" note="Straight from the engine, only cropped.">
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
