# Scaffolds per path (guidance; marketing-site ships code)

| Path | Scaffold | Status |
|---|---|---|
| marketing-site | `scaffolds/marketing-site/` zero-dep static EN/AR, tokens, CMS/form hooks, launch_check | shipped, verified by launch_check on stamp |
| mobile-app | `scaffolds/mobile-app/` Expo app/eas config + PWA/Capacitor + offline queue | shipped config+queue tested; store/signing human UNVERIFIED |
| saas-rust | frontend scaffold + Rust backend (axum/actix per intake), auth/data gate | guidance only — GAP, no Rust fetch yet |
| saas-typescript | Next/full-stack per intake, ORM/host gate | guidance only — GAP |
| desktop-tool | `scaffolds/desktop-tool/` Tauri shell config | shipped config gated; signing/notarization human UNVERIFIED |
| backend-api | `scaffolds/backend-api/` composed adapters + OpenAPI | shipped, adapter smoke PASS; provider/host UNVERIFIED |
| api-product | backend-api + keys/billing gate | scaffold above; billing provider human |
Stack choice is a human intake decision; scaffold follows it.
| adapters | `scaffolds/adapters/` backend/auth/payments/deploy/mobile reference implementations | adapter_check gated; provider/store/host UNVERIFIED |
