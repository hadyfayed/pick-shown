# Provider defaults (chosen, sandbox-first)

Decided 2026-12-21 so no project waits on a human to *start*:
every category has a chosen default, a kit mock/sandbox that runs
today, env-var names, and a swap trigger. What stays external is
only what is genuinely external — account creation, contracts,
sender-ID/store approval, accountant sign-off. Until that evidence
exists the row is `mode=mock|sandbox, status=UNVERIFIED` in the
project `PROVIDERS.md` (templates/PROVIDERS.md, gate
`tools/provider_check.py`, `--launch` floors mock/UNVERIFIED).
Pricing, fees, method availability, and qualification lists change:
verify at contract time; nothing here quotes them. A mock must
never fake success to a real user (placeholder-services.md).

## Defaults

| Category | Default (live) | Alternates | Kit mock/sandbox today | Env vars (names only) | Swap trigger |
|---|---|---|---|---|---|
| auth | framework-native session auth; Keycloak self-host when OIDC/SAML/SSO required | authentik, Supabase Auth, Clerk, Auth0 | `scaffolds/adapters/auth/auth.py` + backend adapter (PBKDF2, HMAC session, reset tokens, RBAC) | `SESSION_SECRET` | picked stack's auth wired + reset/rate-limit tests |
| email | Resend | Amazon SES (volume), Postmark, SendGrid | Mailpit catcher (placeholder-services registry) | `RESEND_API_KEY`, `EMAIL_FROM` | verified sending domain: SPF/DKIM/DMARC records live |
| sms | Unifonic (Saudi) | Twilio (international fallback), Vonage | local mock sender behind interface; OTP codes never logged in prod | `UNIFONIC_APP_SID`, `UNIFONIC_SECRET`, `SMS_SENDER_ID` | Saudi sender-ID registration approved; OTP rate-limit + expiry tested |
| payments | Moyasar (Saudi entity) | HyperPay (enterprise), Stripe/PayPal where entity supports, Tap, Checkout.com | `scaffolds/adapters/payments/webhook.py` (verify+dedupe) + provider test mode | `MOYASAR_SECRET_KEY`, `PAYMENT_WEBHOOK_SECRET` | merchant contract + test-mode webhook/refund/3DS evidence |
| storage | Cloudflare R2 (S3 API) | AWS S3 (residency), Supabase Storage; MinIO/Garage self-host = AGPL review | local filesystem in dev | `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | bucket + least-privilege keys + lifecycle/backup policy |
| deploy | Cloudflare Pages (static) + Docker on one VPS (app) | Fly.io (multi-region), Railway/Render, Vercel/Netlify (static) | `scaffolds/adapters/deploy/` compose + Dockerfile + CI | `DEPLOY_HOST`, `DEPLOY_SSH_KEY_PATH` (path, key file outside repo) | named host + TLS + healthcheck + backup/rollback in RUNBOOK |
| analytics | Plausible | PostHog (product analytics/flags), Umami/Matomo self-host | no-op adapter; no fake metrics | `PLAUSIBLE_DOMAIN` | privacy/consent decision recorded (legal-privacy) |
| zatca | the entity accountant's platform; else a provider on ZATCA's qualified list at adoption time (e.g. Wafeq/Qoyod/ClearTax class) | — | `tools/gulf_format.py zatca-check` fields+QR TLV validation only | `ZATCA_PROVIDER_API_KEY` | accountant confirms phase/duties + provider onboarding (CSID etc.) |
| store-signing | Apple Developer + Google Play App Signing via EAS/Xcode; Tauri updater signing + Apple notarization / Windows Authenticode for desktop | Azure Trusted Signing (Windows) | unsigned/internal builds, labelled (`scaffolds/mobile-app/eas.json`, desktop Tauri config) | `EAS_TOKEN`, `APPLE_TEAM_ID`, `ANDROID_KEYSTORE_PATH` (path only) | store accounts + certs/keys in CI secrets/EAS credentials |

Optional rows when a project uses them (same gate):
observability = Sentry (self-host/GlitchTip alternate), push =
Expo/FCM/APNs, maps = OpenFreeMap+MapLibre or self-host Photon
(placeholder-services rules; public Nominatim is not generic
geocoding).

## Rules (all categories)

- **Env-only secrets.** Values in `.env` (gitignored) or CI/host
  secret store; never in repo, PROVIDERS.md, code, screenshots, or
  chat. provider_check floors secret-looking values and env cells
  holding values. Separate sandbox/live keys; webhook secret
  distinct from API key; least-privilege scopes; rotate on leak or
  staff change; a committed secret is rotated, not just deleted.
- **Never file/sign/charge from the kit.** ZATCA clearance/reporting
  and invoice signing, store code-signing with real certificates,
  and live charges happen in the provider/CI under the human's
  account. Kit tools validate records and payloads only
  (`gulf_format zatca-check`, `provider_check`, `release_sign`
  checksums). Release authenticity: references/release-signing.md.
- **Data sent is recorded per row** (what leaves the system, to
  whom, region). Saudi PDPL/residency and sector rules are a
  per-project legal-privacy check — defaults above do not settle
  them; if residency binds, prefer the S3/VPS/Keycloak self-host
  alternates and record why.
- **Payments:** hosted checkout/fields only — card data never
  touches own server/logs; webhook signature verify + idempotency
  dedupe before trusting events (adapter contract); amounts in
  integer halalas; refunds/chargebacks path tested in test mode.
- **Auth:** library/framework KDF and session handling, never
  handrolled crypto primitives; reset tokens hashed, single-use,
  expiring; rate-limit login/OTP; audit log on auth events.
- **Email/SMS:** transactional and marketing streams separated;
  unsubscribe + suppression honoured; OTP expiry/attempt caps;
  sender identity registered before live sends, not after a block.
- **Swap is a launch item, not a hope:** `--launch` gate floors
  mock/sandbox/UNVERIFIED/placeholder rows; disabled categories
  need a written reason. Evidence cell records the proof (sandbox
  test, contract, approval, accountant name/date) — "account
  exists" alone is not evidence for payments/ZATCA/signing.
- **Unknown provider** (outside the allowlist in provider_check)
  needs a rationale in Notes and terms/licence verification at
  contract; the gate warns, launch review decides.
