// UnoCSS adapter: Wind4 preset (Tailwind-v4 vocabulary, cheap port
// from the default stack) themed from the kit DTCG projection.
// On copy-out, replace the relative import with the project's
// tokens/generated/uno-theme.ts. Logical utilities only
// (ms-/me-/ps-/pe-/start-/text-start) — rtl_check/stack_lint floor
// physical direction utilities.
import { defineConfig, presetWind4 } from 'unocss';
import { unoTheme } from '../../../tokens/generated/uno-theme';

export default defineConfig({
  presets: [presetWind4()],
  theme: unoTheme.theme,
  shortcuts: {
    btn: 'inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-md font-semibold cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2',
    'btn-solid': 'btn bg-accent text-background hover:opacity-90',
    card: 'border border-neutral-pale border-s-6 border-s-accent rounded-md p-4 text-start',
  },
  content: { filesystem: ['index.html', 'src/**/*.{ts,html}'] },
});
