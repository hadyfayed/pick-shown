import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { fixtureUrl } from './helpers';

test('fixture has no axe violations (WCAG 2 A/AA)', async ({ page }) => {
  await page.goto(fixtureUrl());
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  expect(results.violations).toEqual([]);
});
