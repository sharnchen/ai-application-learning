# AI application grading service

Cloudflare Worker used by the formal AI application learning website.

## Functions

- Uses the existing AI Learning Studio Google OAuth service
- Accepts assignments from all 51 lessons
- Stores assignment text and metadata in D1
- Limits each verified Google account to five submissions per Taiwan calendar day
- Runs Workers AI grading with the 45 / 25 / 30 rubric
- Returns per-account, per-lesson history and skips graded submissions
- Allows CORS only from `https://sharnchen.github.io`

## Authentication

The browser obtains a short-lived bearer token from:

- `/public/challenge`
- Google Identity Services
- `/public/login`

The grading Worker validates every bearer token with the existing `/public/session` endpoint and uses its server-verified `accountId` as the D1 identity. Google credentials and session-signing secrets are not copied into this repository or grading Worker.

## Bindings

- `DB`: D1 database
- `AI`: Workers AI

Run `schema.sql` for a new database. Existing pilot databases also require the four added columns and `idx_student_day` index.

## Current limitation

Binary image, audio and video files are not uploaded. Learners provide a textual description and verification record. The formal site loads TXT, MD, JSON, CSV, Python, JavaScript, HTML and CSS files up to 24 KB and submits their text content.
