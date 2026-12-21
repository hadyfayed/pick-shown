import { test } from '@playwright/test';

export function fixtureUrl(): string {
  const meta = test.info().project.metadata as { locale: string; theme: string };
  return `/tests/fixtures/index.html?lang=${meta.locale}&theme=${meta.theme}`;
}
