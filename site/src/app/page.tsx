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
  { src: 'pictures/deck-2.jpg', w: 1440, h: 900, alt: 'A man and a woman at a table on a deck above a crowded beach, a rail in front of them', cap: 'The same deck, looking out over a beach full of people.' },
  { src: 'pictures/deck-3.jpg', w: 1240, h: 775, alt: 'A woman in an orange top drinking at a table beside a kiosk, a mosaic promenade beside her', cap: 'Beside a kiosk, on a mosaic promenade.' },
  { src: 'game/pictures/hospital/1.waiting.jpg', w: 864, h: 540, alt: 'A hospital waiting room with rows of blue chairs and bags left on seats', cap: 'A hospital waiting room. The engine lays out 13 levels of rooms.' },
  { src: 'game/pictures/rio-network.png', w: 900, h: 900, alt: 'A map of Barra da Tijuca in green relief with roads in white, yellow and red and the sea in blue', cap: 'The land is Barra da Tijuca, from map and height data. Map data © OpenStreetMap contributors; relief from Copernicus GLO-30.' },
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
            an <span className="hl">open source</span> <span className="hl">multiplayer</span> game engine
            <br />
            for 3D worlds where people <span className="hl">seem alive</span>.
            <br />
            written in <a href="https://github.com/anomalyco/blood">Blood</a>. MIT licence.
          </p>
          <p className="warn">
            early. no release yet, so nothing to download. pictures draw on macOS with Metal today.
          </p>
          <div className="actions">
            <Button asChild size="lg"><Link href="/docs/getting-started/">Your first 10 minutes</Link></Button>
            <a className="star" href={REPO}><span aria-hidden="true">★</span> Star on GitHub</a>
          </div>
        </div>
        <figure className="wrap shot">
          <img src={pic('pictures/hero.jpg')} width={1130} height={706} alt="A bearded man in a cream shirt drinks from a red cup at a wooden table on a beach deck; a second man sits behind him, and the beach and towers of Barra da Tijuca stretch away" fetchPriority="high" />
          <figcaption>Drawn by the engine. <Badge variant="outline">early</Badge> Some rough edges are still there.</figcaption>
        </figure>
      </section>

      <Row label="What it is" note="in three parts">
        <div className="trio">
          <div>
            <h3>Same game everywhere</h3>
            <p>
              The engine is <em>deterministic</em>: the same inputs give the same result on every machine, bit for bit. So a game only
              sends inputs. When a late input proves a guess wrong, <em>rollback</em> rewinds and replays. The netcode is a port of{' '}
              <a href="https://github.com/PurrNet/Cheetah">PurrNet Cheetah</a>.
            </p>
          </div>
          <div>
            <h3>People who seem alive</h3>
            <p>
              Bodies and faces of any shape, hair, cloth, blinking and breathing, and minds that decide what to do from what they have
              seen. Feet land on the ground through <em>IK</em>, which works out how joints must bend to reach a point.
            </p>
          </div>
          <div>
            <h3>A real place</h3>
            <p>
              The map is Rio de Janeiro around Barra da Tijuca: land, streets, trees, buildings, a hospital and a mall, built from open
              map and height data.
            </p>
          </div>
        </div>
      </Row>

      <Row label="From the engine" note="all drawn by the engine">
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

      <Row label="Today" note={<>what works, and what does not. exact state: <Link href="/docs/porting/">netcode table</Link>, <Link href="/docs/roadmap/">roadmap</Link>.</>}>
        <div className="two">
          <div>
            <h3 className="tab on">Works</h3>
            <ul className="plain">
              <li>Netcode basics: hashes, random numbers, entity keys, addresses, wire formats, a pretend bad network, deterministic maths, game state as pages with deltas</li>
              <li>Rigid-body physics ported from Box3D: joints, sleep and ray casts</li>
              <li>People: Google&apos;s body models, animation, feet on the ground, eyes that follow</li>
              <li>A renderer on Metal, with sun, soft shadows, sky and skin that sweats</li>
              <li>Land, streets, trees, plants and buildings of Barra da Tijuca, a hospital, a mall</li>
              <li>Cars, buses, bikes and boats</li>
              <li>A town you can play by script, with no window</li>
            </ul>
          </div>
          <div>
            <h3 className="tab">Not yet</h3>
            <ul className="plain">
              <li>A session that predicts and rolls back between real players (step 7 of the netcode port)</li>
              <li>Real network sockets, rooms, relays, WebRTC, replays and dedicated servers</li>
              <li>A published release: nothing to download</li>
              <li>Drawing on Windows or Linux: Metal is the only graphics backend</li>
              <li>Cloth on the graphics card: it runs on the processor, so a reference and not fast</li>
              <li>An editor, or a guide to making your own game</li>
              <li>Minds and crowds are partly done</li>
            </ul>
          </div>
        </div>
      </Row>

      <Row label="Build and run" note="a Mac with Apple Silicon. the first demo opens no window." id="run">
        <pre><code>{`curl -fsSL https://blood-lang.org/install.sh | sh   # Installs Blood, the language
export PATH="$HOME/.blood/bin:$PATH"
git clone https://github.com/4cecoder/bloodengine && cd bloodengine
blood run loopback_demo.main                        # Two machines, a bad network, one world`}</code></pre>
        <p>It should end with <code>same world: true</code>. More, from the README:</p>
        <pre><code>{`blood test

tools/human/build.sh                    # Once: downloads Google's models, 170 MB
blood run --release anim_demo.main      # Saves a walk to out/, frame by frame
blood run --release human_demo.main     # Saves four people to out/people.obj
blood run --release viewer.main         # Opens a window with someone walking: drag to look round, F for the face`}</code></pre>
        <p className="dim">
          Step by step, with what you should see and one small change to make: <Link href="/docs/getting-started/">Your first 10 minutes</Link>.
        </p>
      </Row>

      <Row label="Docs" note={<Link href="/docs/">all docs, by topic</Link>}>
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

      <Row label="Come and look" note="early projects get better when strangers try them.">
        <p>Read the code, run a demo, tell us where you got stuck.</p>
        <div className="actions">
          <Button asChild><a href={REPO}>Star it on GitHub</a></Button>
          <Button asChild variant="outline"><a href={`${REPO}/blob/main/CONTRIBUTING.md`}>How to help</a></Button>
        </div>
      </Row>
    </>
  )
}
