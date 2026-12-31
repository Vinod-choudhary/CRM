IOFT CRM — Global Phone Number and Personal Name Validation Update

Scope
-----
- CRM phone/contact fields accept exactly 10 ASCII digits (0–9), with no spaces, + sign, hyphens, brackets or other characters.
- Personal names (full name, contact person, trainer/user name, institution contact name and agreement representative name) must contain 4–25 characters after trimming surrounding whitespace.
- Institution/business names and titles are intentionally not constrained by the personal-name rule.
- WhatsApp destination numbers remain in international E.164 format because the WhatsApp provider requires that format; they are not ordinary CRM contact-number fields.
- Alternate phone fields remain optional, but when supplied must contain exactly 10 digits.

Frontend coverage
-----------------
Institution profile phone fields, institution contacts, lead contact numbers, trainer phone fields, personal profile name/phone fields, user names and agreement representative names have corresponding browser-side input constraints. Contact phone inputs strip non-digits while typing and cap input at 10 digits.

Backend coverage
----------------
Shared validation aliases are applied to institution/contact schemas, lead contact fields, trainer schemas and identity requests, user creation/update, self-profile updates and agreement acceptance. CSV/import flows that validate through these create schemas inherit the same rules.

Verification
------------
- Python compileall backend/app: passed.
- Frontend TypeScript project build check (npx tsc -b): passed.
- Pydantic validation checks: valid 10-digit numbers accepted; 9/11 digit, +country-code, hyphenated and spaced numbers rejected; names under 4 and over 25 rejected.
- No database connection, database update or migration was performed.
- No Git commit or push was performed.

Apply
-----
Extract this ZIP into the existing IOFT-CRM project root and replace the listed files. Restart the FastAPI backend and Vite frontend. No migration is required.

Existing stored data is not rewritten. Legacy records may still display old phone/name values until edited; all new/updated API submissions are validated.
