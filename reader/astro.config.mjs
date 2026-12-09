import { defineConfig } from 'astro/config';
// OSOS reader: static pages for /en/... and /fa/... built from the MyST JSON output and the OSOS API (see build-sites.sh).
export default defineConfig({
  output: 'static',
  trailingSlash: 'always',
  outDir: process.env.OSOS_OUT || './dist',
  build: { format: 'directory', assets: '_reader' },
  devToolbar: { enabled: false },
  vite: { build: { assetsInlineLimit: 0 } },
});
