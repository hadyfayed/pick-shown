import { defineConfig, devices } from '@playwright/test';
import matrix from './matrix.json';

// EN/AR x theme x viewport = 12 projects, generated from matrix.json
// (single source; tools/harness_check.py validates the same file).
// Baselines are environment-sensitive: generate/compare only in the
// pinned Playwright Docker image (see README + CI workflow), never
// from a random laptop, or snapshots flake on font rendering.
const projects = matrix.locales.flatMap((locale) =>
  matrix.themes.flatMap((theme) =>
    matrix.viewports.map((viewport) => ({
      name: `${locale.id}-${theme}-${viewport.id}`,
      use: {
        ...devices['Desktop Chrome'],
        viewport: { width: viewport.width, height: viewport.height },
        locale: locale.id === 'ar' ? 'ar-SA' : 'en-US',
        colorScheme: theme as 'light' | 'dark',
      },
      metadata: { locale: locale.id, dir: locale.dir, theme, viewport: viewport.id },
    })),
  ),
);

export default defineConfig({
  testDir: './specs',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['github'], ['html', { open: 'never' }]] : 'list',
  snapshotPathTemplate: 'snapshots/{projectName}/{arg}{ext}',
  expect: {
    toHaveScreenshot: {
      animations: 'disabled',
      caret: 'hide',
      maxDiffPixelRatio: 0.01,
    },
  },
  use: {
    baseURL: 'http://127.0.0.1:4173',
    trace: 'retain-on-failure',
  },
  webServer: {
    // Static file server over the kit root so the fixture can load
    // ../tokens/generated/tokens.css exactly as committed.
    command: 'python3 -m http.server 4173 --bind 127.0.0.1 --directory ..',
    url: 'http://127.0.0.1:4173/tests/fixtures/index.html',
    reuseExistingServer: !process.env.CI,
  },
  projects,
});
