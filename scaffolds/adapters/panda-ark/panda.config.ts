// Panda + Ark adapter: second design-system stack (typed tokens /
// semanticTokens / recipes, _dark + _rtl conditions). Tokens come
// from the kit DTCG projection — on copy-out, replace the relative
// import with the project's tokens/generated/panda-tokens.ts.
// Panda extracts styles statically: dynamic values emit NO CSS and
// fail silently, so every style below is a static literal (official
// panda-css skill rule; fetch profile: --stacks=panda).
import { defineConfig } from '@pandacss/dev';
import { pandaTokens } from '../../../tokens/generated/panda-tokens';

export default defineConfig({
  preflight: true,
  include: ['./src/**/*.{ts,tsx}'],
  exclude: [],
  outdir: 'styled-system',
  conditions: {
    extend: {
      dark: '[data-theme="dark"] &',
      rtl: '[dir="rtl"] &',
    },
  },
  theme: {
    extend: {
      semanticTokens: pandaTokens.semanticTokens,
      recipes: {
        button: {
          className: 'button',
          base: {
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '2',
            paddingBlock: '2.5',
            paddingInline: '5',
            borderRadius: 'md',
            fontWeight: 'semibold',
            cursor: 'pointer',
            '&:focus-visible': { outline: '2px solid currentColor', outlineOffset: '2px' },
            _rtl: { flexDirection: 'row-reverse' },
          },
          variants: {
            variant: {
              solid: { background: 'accent', color: 'background' },
              outline: { border: '1px solid', borderColor: 'accent', color: 'accent' },
            },
          },
          defaultVariants: { variant: 'solid' },
        },
      },
    },
  },
});
