import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import registry from '../fixtures/components/registry.json';

// Per-library a11y/RTL contract spec (frontend-landscape item 9).
// Runs against CONTRACT fixtures today; when a stack is scaffolded,
// point the same assertions at the real library render and only then
// upgrade registry liveRender from UNVERIFIED. Browser run status:
// see tests/README.md (pinned Docker image / host).
for (const lib of registry.libraries) {
  test.describe(lib.id, () => {
    test.beforeEach(async ({ page }) => {
      await page.goto(`/${lib.fixture}`);
    });

    test('axe WCAG 2 A/AA clean', async ({ page }) => {
      const results = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();
      expect(results.violations).toEqual([]);
    });

    test('dialog: keyboard open, Escape close, focus returns', async ({ page }) => {
      const trigger = page.locator('#open-dialog');
      await trigger.focus();
      await page.keyboard.press('Enter');
      await expect(page.locator('#dlg')).toBeVisible();
      await expect(page.locator('#close-dialog')).toBeFocused();
      await page.keyboard.press('Escape');
      await expect(page.locator('#dlg')).toBeHidden();
      await expect(trigger).toBeFocused();
    });

    test('tabs: arrow keys move selection (roving tabindex)', async ({ page }) => {
      await page.locator('#tab-1').focus();
      await page.keyboard.press('ArrowRight');
      await expect(page.locator('#tab-2')).toBeFocused();
      await expect(page.locator('#tab-2')).toHaveAttribute('aria-selected', 'true');
      await expect(page.locator('#panel-2')).toBeVisible();
      await page.keyboard.press('ArrowLeft');
      await expect(page.locator('#tab-1')).toHaveAttribute('aria-selected', 'true');
    });

    test('RTL section mirrors, LTR island stays LTR', async ({ page }) => {
      const rtl = page.locator('section[dir="rtl"]');
      await expect(rtl).toHaveAttribute('lang', 'ar');
      await expect(rtl.locator('.ltr-island')).toHaveCSS('direction', 'ltr');
      // border-inline-start is the physical right side under RTL.
      const sides = await rtl.evaluate((el) => {
        const s = getComputedStyle(el);
        return { left: s.borderLeftWidth, right: s.borderRightWidth };
      });
      expect(sides.right).toBe('6px');
      expect(sides.left).toBe('1px');
    });
  });
}
