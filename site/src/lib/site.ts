export const SITE_URL = 'https://4cecoder.github.io/bloodengine'
export const BASE = process.env.NEXT_PUBLIC_BASE_PATH ?? '/bloodengine'
export const REPO = 'https://github.com/4cecoder/bloodengine'
export const NAME = 'Blood Engine'
export const TAGLINE = 'A free, open source engine for multiplayer 3D worlds filled with believable people.'
export const DESCRIPTION =
  'Blood Engine is a free, open source game engine for multiplayer 3D worlds with lifelike characters, real physics and responsive online play.'

/** Absolute URL of a page; paths start with "/" and pages end with "/". */
export const abs = (path: string) => `${SITE_URL}${path}`
/** Path for a plain <img> or <a>, which Next does not prefix with the base path. */
export const asset = (path: string) => `${BASE}${path}`
