# AI application grading service

Cloudflare Worker used by the formal AI application learning website.

## Functions

- Accepts text and source-code assignments from all 51 lessons
- Stores assignment text and metadata in D1
- Limits each browser identity to five submissions per Taiwan calendar day
- Runs Workers AI grading with the 45 / 25 / 30 rubric
- Returns per-lesson submission history and skips graded submissions
- Allows CORS only from `https://sharnchen.github.io`
- Requires the `TEST_PASSCODE` Worker secret

## Bindings

- `DB`: D1 database
- `AI`: Workers AI
- `TEST_PASSCODE`: secret text

Run `schema.sql` for a new database. Existing pilot databases also require the four added columns and `idx_student_day` index.

## Current limitations

Authentication is a teacher-issued passcode plus a persistent random browser identifier, not verified Google OAuth. Binary image, audio and video files are not uploaded; learners provide a textual description and verification record. The formal site loads TXT, MD, JSON, CSV, Python, JavaScript, HTML and CSS files up to 24 KB and submits their text content.
