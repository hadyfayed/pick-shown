import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

// Taste benchmark gate: kit-route variant + scaffold homes must stay
// axe-clean (target 0) with visual baselines. Baseline/rival variants
// are measured in benchmarks/taste/run.mjs, not gated here.
const pages: Record<string, string> = {
  'kit-variant': '/benchmarks/taste/variants/Y.html',
  'scaffold-en': '/scaffolds/marketing-site/index.html',
  'scaffold-ar': '/scaffolds/marketing-site/ar/index.html',
};

for (const [name, url] of Object.entries(pages)) {
  test(`${name}: axe WCAG 2 A/AA = 0`, async ({ page }) => {
    await page.goto(url);
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
      .analyze();
    expect(results.violations).toEqual([]);
  });

  test(`${name}: visual baseline`, async ({ page }, testInfo) => {
    await page.goto(url);
    await page.evaluate(() => document.fonts.ready);
    await expect(page).toHaveScreenshot(`${name}-${testInfo.project.name}.png`);
  });
}
