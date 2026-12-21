# GULF-FORMAT — per-project Gulf format decisions

Tool: `tools/gulf_format.py` (references/gulf-format.md).
Detector `gulf.*` floors missing decisions below.

- Calendar: [Gregorian / Hijri / dual — official-date source:
  Umm al-Qura verification owner]
- Digits: [Western / Arabic-Indic per surface; where each applies]
- Phone: [countries served; display format; tel:/WhatsApp route;
  LTR-isolated in AR: yes]
- IBAN: [display grouped / masked; where full IBAN may appear;
  never in logs/analytics]
- Money/VAT: [currency; VAT-inclusive display; rate + treatment
  confirmed by accountant name/date; halala rounding]
- ZATCA: [phase/duties for this entity; provider/accountant;
  simplified QR fields tested: evidence link; Phase-2 route]
- Bidi fixtures rendered EN+AR: [proof link; phone/IBAN/price/
  code tokens isolated]
