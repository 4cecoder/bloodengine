export const SITE_URL = 'https://4cecoder.github.io/bloodengine'
export const BASE = process.env.NEXT_PUBLIC_BASE_PATH ?? '/bloodengine'
export const REPO = 'https://github.com/4cecoder/bloodengine'
export const NAME = 'Blood Engine'
export const TAGLINE = 'An open source multiplayer 3D game engine, written in Blood.'
export const DESCRIPTION =
  'Blood Engine is an open source (MIT), multiplayer-first 3D game engine written in the Blood language. Deterministic rollback netcode, realistic people, a real city. Early, macOS first.'

/** Absolute URL of a page; paths start with "/" and pages end with "/". */
export const abs = (path: string) => `${SITE_URL}${path}`
/** Path for a plain <img> or <a>, which Next does not prefix with the base path. */
export const asset = (path: string) => `${BASE}${path}`
