import Link from 'next/link'
import { Badge, Button, Card, CardContent, CardDescription, CardHeader, CardTitle } from '@seridian/ui-kit'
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
  { src: 'pictures/beach.jpg', w: 952, h: 595, alt: 'A crowded beach with a kiosk on a wooden deck and apartment towers behind', cap: 'The beach at Barra da Tijuca: a crowd of people on sand, with a kiosk.' },
  { src: 'pictures/night-street.jpg', w: 952, h: 595, alt: 'A street at night with lit apartment blocks, planters and a lamp-lit pavement', cap: 'A street at night, lit by the sun and sky model and by lamps.' },
  { src: 'pictures/night-crossing.jpg', w: 952, h: 595, alt: 'A zebra crossing beside a lamp post and a bench, apartment blocks behind, dusk sky', cap: 'A crossing at dusk. Windows, lamps and the sky are drawn by the engine.' },
  { src: 'hospital/1.waiting.jpg', w: 864, h: 540, alt: 'A hospital waiting room with rows of blue chairs and bags left on seats', cap: 'A waiting room in the hospital, one of 13 levels of rooms the engine lays out.' },
  { src: 'rio-network.png', w: 900, h: 900, alt: 'A map of Barra da Tijuca in green relief with roads in white, yellow and red and the sea in blue', cap: 'The land is Barra da Tijuca, from real map and height data. Map data © OpenStreetMap contributors; relief from Copernicus GLO-30.' },
]

export default function Home() {
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />

      <section className="hero">
        <img src={pic('pictures/kiosk.jpg')} width={1600} height={927} alt="A beach kiosk in the engine: people at the bar and at tables, two people walking past on a mosaic pavement, the sea behind" fetchPriority="high" />
        <div className="wrap hero-text">
          <Badge variant="outline">Early: no release yet</Badge>
          <h1>Blood Engine</h1>
          <p className="lead">An open source multiplayer game engine for 3D worlds with people who seem alive.</p>
          <div className="actions">
            <Button asChild size="lg"><Link href="/docs/getting-started/">Your first 10 minutes</Link></Button>
            <Button asChild size="lg" variant="outline"><a href={REPO}>View on GitHub</a></Button>
          </div>
          <p className="small"><a href={REPO}>Star it on GitHub</a> if you want to see where it goes.</p>
        </div>
      </section>

      <section className="wrap block">
        <h2>What it is</h2>
        <p className="intro">
          A game engine written in <a href="https://github.com/anomalyco/blood">Blood</a>, a new programming language, and released
          under the MIT licence. Multiplayer comes first, and the first game it is built for is a city where you cannot tell which people
          are players.
        </p>
        <div className="cols">
          <Card>
            <CardHeader><CardTitle>Every machine, the same game</CardTitle></CardHeader>
            <CardContent>
              <CardDescription>
                The engine is <em>deterministic</em>: the same inputs give the same result on every machine, bit for bit. So a game only
                sends inputs. When a late input proves a guess wrong, <em>rollback</em> rewinds and replays. The netcode is a port of{' '}
                <a href="https://github.com/PurrNet/Cheetah">PurrNet Cheetah</a>.
              </CardDescription>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>People who seem alive</CardTitle></CardHeader>
            <CardContent>
              <CardDescription>
                Bodies and faces of any shape, hair, cloth, blinking and breathing, and minds that decide what to do from what they have
                seen. Feet land on the ground through <em>IK</em>, which works out how joints must bend to reach a point.
              </CardDescription>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle>A real place</CardTitle></CardHeader>
            <CardContent>
              <CardDescription>
                The map is Rio de Janeiro around Barra da Tijuca: land, streets, trees, buildings, a hospital and a mall, built from open
                map and height data.
              </CardDescription>
            </CardContent>
          </Card>
        </div>
      </section>

      <section className="block tint">
        <div className="wrap">
          <h2>From the engine</h2>
          <p className="intro">All of these are drawn by the engine. Some rough edges are still there, and the docs list them.</p>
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
        </div>
      </section>

      <section className="wrap block">
        <h2>What works today, and what does not</h2>
        <div className="cols two">
          <div>
            <h3>Works</h3>
            <ul className="ticks">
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
            <h3>Not yet</h3>
            <ul className="crosses">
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
        <p className="small">
          The exact state is in <Link href="/docs/porting/">the netcode port table</Link> and the <Link href="/docs/roadmap/">roadmap</Link>.
        </p>
      </section>

      <section className="block tint" id="run">
        <div className="wrap">
          <h2>Build and run</h2>
          <p className="intro">You need a Mac with Apple Silicon. The first demo opens no window.</p>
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
          <p className="small">
            Step by step, with what you should see and one small change to make: <Link href="/docs/getting-started/">Your first 10 minutes</Link>.
          </p>
        </div>
      </section>

      <section className="wrap block">
        <h2>Docs</h2>
        <div className="doc-groups">
          {groups().map((g) => (
            <div key={g.name}>
              <h3>{g.name}</h3>
              <ul>
                {g.docs.slice(0, 4).map((d) => (
                  <li key={d.slug}><Link href={`/docs/${d.slug}/`}>{d.title}</Link></li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <p><Link href="/docs/">All docs, by topic</Link></p>
      </section>

      <section className="wrap block cta">
        <h2>Come and look</h2>
        <p className="intro">Read the code, run a demo, tell us where you got stuck. Early projects get better when strangers try them.</p>
        <div className="actions">
          <Button asChild><a href={REPO}>Star it on GitHub</a></Button>
          <Button asChild variant="outline"><a href={`${REPO}/blob/main/CONTRIBUTING.md`}>How to help</a></Button>
        </div>
      </section>
    </>
  )
}
