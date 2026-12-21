import { test, expect } from '@playwright/test';
import { fixtureUrl } from './helpers';

test('fixture renders (visual snapshot)', async ({ page }) => {
  await page.goto(fixtureUrl());
  await page.evaluate(() => document.fonts.ready);
  await expect(page).toHaveScreenshot('fixture.png', { fullPage: true });
});
