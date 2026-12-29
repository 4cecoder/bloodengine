// Static export for https://4cecoder.github.io/bloodengine/ (a gh-pages branch).
const basePath = '/bloodengine'

/** @type {import('next').NextConfig} */
export default {
  output: 'export',
  basePath,
  trailingSlash: true,
  images: { unoptimized: true },
  env: { NEXT_PUBLIC_BASE_PATH: basePath },
}
