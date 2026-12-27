// @ts-check
import { defineConfig } from 'astro/config';

// Hard requirements for GitHub Pages project site:
// https://wssaidong.github.io/nacos-kong-sync-website/
export default defineConfig({
  site: 'https://wssaidong.github.io',
  base: '/nacos-kong-sync-website',
  trailingSlash: 'ignore',
  build: {
    format: 'directory',
  },
});
