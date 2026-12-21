import { defineConfig, devices } from '@playwright/test';

// Taste-benchmark harness (benchmarks/taste/RESULTS.md). Separate from
// playwright.config.ts (12-project matrix, pinned Docker baselines):
// this config runs anywhere a Chromium exists — set CHROMIUM_PATH when
// the pinned browser build is not downloaded. Baselines live beside the
// benchmark and are environment-sensitive; regenerate + eyeball, never
// blind-accept.
export default defineConfig({
  testDir: './specs',
  testMatch: 'taste.spec.ts',
  reporter: 'list',
  snapshotPathTemplate: '../benchmarks/taste/baselines/{arg}{ext}',
  expect: { toHaveScreenshot: { animations: 'disabled', caret: 'hide', maxDiffPixelRatio: 0.01 } },
  use: {
    baseURL: 'http://127.0.0.1:4174',
    launchOptions: process.env.CHROMIUM_PATH
      ? { executablePath: process.env.CHROMIUM_PATH, args: ['--no-sandbox'] }
      : {},
  },
  webServer: {
    command: 'python3 -m http.server 4174 --bind 127.0.0.1 --directory ..',
    url: 'http://127.0.0.1:4174/benchmarks/taste/variants/Y.html',
    reuseExistingServer: true,
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 900 } } },
    { name: 'mobile', use: { ...devices['Desktop Chrome'], viewport: { width: 390, height: 844 } } },
  ],
});
