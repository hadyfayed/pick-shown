# Desktop scaffold — {{PROJECT}}
Tauri shell over the web build (smaller than Electron; Electron only
if Node APIs required — intake decision). Signing/notarization/
updater keys: human-provided, UNVERIFIED until first signed build.
Never ship unsigned auto-update. Verify: adapter_check config gate.
