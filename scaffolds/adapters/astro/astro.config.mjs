// Astro adapter (marketing/docs path). Scaffold rule: official
// create-astro first, then overlay this config/layout/tokens; merge
// the generated AGENTS.md, never clobber it (references/frontend-landscape.md).
import { defineConfig } from 'astro/config';

export default defineConfig({
  // TODO(human): real origin before launch (canonical/OG/sitemap).
  site: 'https://example.com',
  i18n: {
    locales: ['en', 'ar'],
    defaultLocale: 'en',
    routing: { prefixDefaultLocale: false },
  },
});
