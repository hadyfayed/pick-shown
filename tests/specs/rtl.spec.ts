import { test, expect } from '@playwright/test';
import { fixtureUrl } from './helpers';

test('direction, mirroring, LTR islands, no horizontal overflow', async ({ page }) => {
  const meta = test.info().project.metadata as { locale: string; dir: string };
  await page.goto(fixtureUrl());
  await expect(page.locator('html')).toHaveAttribute('dir', meta.dir);
  await expect(page.locator('html')).toHaveAttribute('lang', meta.locale);
  // Latin product name stays an LTR island inside Arabic text.
  await expect(page.locator('.ltr-island')).toHaveCSS('direction', 'ltr');
  // Card accent border is on the inline-start side in both directions:
  // physical side flips with dir, which is the mirroring proof.
  const sides = await page.locator('.card').evaluate((el) => {
    const s = getComputedStyle(el);
    return { left: s.borderLeftWidth, right: s.borderRightWidth };
  });
  if (meta.dir === 'rtl') {
    expect(sides.right).toBe('6px');
    expect(sides.left).toBe('1px');
  } else {
    expect(sides.left).toBe('6px');
    expect(sides.right).toBe('1px');
  }
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
});
