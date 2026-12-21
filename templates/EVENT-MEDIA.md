# Event media manifest — attendee/studio model

model: attendee-studio
deployment: demo
join: code+qr
guest-browse: without-account
identity: account
auth: phone-whatsapp-or-sms
find-me: selfie
matching-access: account-gated
biometric-consent: not-observed
selfie-retention: not-observed
fallback: browse-gallery
surfaces: attendee, auth, event, gallery, lightbox, reel, profile, studio, studio-login
uploads: live
studio-roles: owner, photographer
privacy: account-gated
retention: not-observed
deletion: not-observed
archive: not-observed

## Decisions (human picks)
- Production: replace every not-observed (checker floors them).
- Biometric legal review (PDPL/GDPR), storage location: [PLACEHOLDER]
