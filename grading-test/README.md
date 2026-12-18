# AI grading pilot V0.1

Isolated text-only pilot for unit 01. Worker bindings: `DB` (separate D1), `AI` (Workers AI), `TEST_PASSCODE` (secret). Deploy with `worker.js` as module; execute `schema.sql` on a separate test database. Do not commit the passcode. No student data or production deployment.

Manual batch mode: submit up to 5 works/day (Taipei time), then run batch. Scoring 45/25/30, output validation and total computation server-side, successful work is skipped in subsequent batches. Text only, shared test account; no Google OAuth, R2, daily scheduler or Codex CLI integration yet.

2026-12-18 test: complete sample 85/100 (40/20/25), incomplete sample 15/100 (10/5/0). Both saved; repeat batch 0 graded, 0 failed. Initial old model deprecated; replacement is Llama 3.3 70B. Note that model suggested more words for a valid under-100-character output; refine rubric and add objective checks before production.
