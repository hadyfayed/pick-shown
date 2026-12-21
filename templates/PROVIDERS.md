# Providers — [PROJECT]

Chosen defaults: references/providers-defaults.md. Gate:
`python3 tools/provider_check.py PROVIDERS.md` (add `--launch` at
launch). One row per category; mode mock|sandbox|live|disabled;
status UNVERIFIED until a human account/contract/test proves it.
Env vars are NAMES only — values live in `.env`/CI secrets, never in
this file, code, or chat. Kit tools never file (ZATCA), sign
(stores), or charge (payments); a mock must never fake success to a
real user. Optional rows when used: observability, push, maps.

| Category | Provider | Mode | Env vars | Adapter | Data sent | Evidence | Owner | Status | Notes |
|---|---|---|---|---|---|---|---|---|---|
| auth | framework-native session auth (Keycloak if OIDC/SAML) | mock | SESSION_SECRET | scaffolds/adapters/auth/auth.py | none (local) | none yet — mock only | [PLACEHOLDER: name] | UNVERIFIED | PBKDF2+HMAC adapter contract; swap: framework auth at build |
| email | Resend (Mailpit catcher in dev) | mock | RESEND_API_KEY, EMAIL_FROM | references/placeholder-services.md | none (local catcher) | none yet — mock only | [PLACEHOLDER: name] | UNVERIFIED | SPF/DKIM/DMARC before live; swap: verified domain |
| sms | Unifonic (Twilio fallback intl) | mock | UNIFONIC_APP_SID, UNIFONIC_SECRET, SMS_SENDER_ID | local mock sender behind interface | none (local) | none yet — mock only | [PLACEHOLDER: name] | UNVERIFIED | Saudi sender-ID registration before live OTP |
| payments | Moyasar (HyperPay/Stripe alternates) | mock | MOYASAR_SECRET_KEY, PAYMENT_WEBHOOK_SECRET | scaffolds/adapters/payments/webhook.py | none (local) | none yet — mock only | [PLACEHOLDER: name] | UNVERIFIED | hosted checkout/fields only; webhook verify+dedupe; never card data on own server |
| storage | Cloudflare R2 (S3-compatible) | mock | S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY | local filesystem in dev | none (local) | none yet — mock only | [PLACEHOLDER: name] | UNVERIFIED | MinIO/Garage self-host is AGPL — licence review if used |
| deploy | Cloudflare Pages static + Docker VPS app | mock | DEPLOY_HOST, DEPLOY_SSH_KEY_PATH | scaffolds/adapters/deploy/compose.yaml | none (local) | none yet — mock only | [PLACEHOLDER: name] | UNVERIFIED | non-root container, healthcheck, TLS, backups, rollback recorded in RUNBOOK |
| analytics | Plausible (PostHog if product analytics) | mock | PLAUSIBLE_DOMAIN | no-op adapter in dev | none | none yet — mock only | [PLACEHOLDER: name] | UNVERIFIED | no fake metrics; consent/privacy per legal-privacy |
| zatca | accountant platform / ZATCA qualified provider | mock | ZATCA_PROVIDER_API_KEY | tools/gulf_format.py | none (local validation) | none yet — mock only | [PLACEHOLDER: name] | UNVERIFIED | kit validates fields/QR only; Phase-2 clearance, CSID, signing = provider/accountant |
| store-signing | Apple + Google Play via EAS/Xcode; Tauri desktop | mock | EAS_TOKEN, APPLE_TEAM_ID, ANDROID_KEYSTORE_PATH | scaffolds/mobile-app/eas.json | none (unsigned internal builds) | none yet — mock only | [PLACEHOLDER: name] | UNVERIFIED | certs/keys in CI secrets or EAS credentials, never repo; unsigned builds labelled |
