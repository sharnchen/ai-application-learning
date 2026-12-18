# AI application grading service — multimedia pilot

Formal site: https://sharnchen.github.io/ai-application-learning/

- Existing Google OAuth session verification for every API; server-side account identity and Taiwan-day quota of five submissions.
- D1 metadata and private binary chunk fallback. Optional R2 binding `FILES` enables larger private storage; no public URL or public bucket needed. D1 fallback: 2 MiB/image; 3 MiB/audio; 4 MiB/video; 5 MiB/request including sample frames; 40 MiB original+sample storage ceiling. R2: 5/10/20 MiB respectively, 24 MiB/request, 8 GiB ceiling. Quotas are application ceilings, not billing guarantees.
- Up to three JPG/JPEG/PNG/WebP images or one MP3/WAV or MP4/WebM file. Video uses three browser-sampled JPEG frames; student-supplied frames are not independent verification of the original video. Original files can be downloaded by their authenticated owner only.
- AI: Llama 4 Scout vision evidence; Whisper large v3 turbo speech transcript; Llama 3.3 grading (45/25/30). Video/audio results are provisional; manual review required for motion, audio quality, music, etc. No model analyzes video audio or continuous motion.
- The server owns the lesson requirements catalog, synchronized from the 51-lesson website. Per-submission grading and retries of pending records only. No automatic daily cron currently configured.
- API CORS allows the GitHub Pages origin. OAuth service: /public/challenge, /public/login, /public/session, /public/logout. No credentials or signing secrets copied.

## Bindings

- `DB`: existing D1 database
- `AI`: Workers AI
- `AUTH`: required Worker service binding to `ai-learning-studio-api` (production). Validate every request with `env.AUTH.fetch()` against `/public/session`; use the `global_fetch_strictly_public` compatibility flag for the explicitly configured public HTTPS fallback if the binding is temporarily unavailable. Both paths validate the same token at the same OAuth service; redirect mode is `manual` so the token is not forwarded to redirect targets. Temporary verification outages return HTTP 503 (`AUTH_UNAVAILABLE`), not HTTP 401. The browser confirms session expiration with the OAuth service before logging out.
- `FILES`: OPTIONAL private R2 bucket. R2 requires account activation; D1 fallback works without R2.

## Migration

New database: schema.sql. Existing OAuth pilot database: run the following once (non-destructive):

```sql
ALTER TABLE submissions ADD COLUMN files_json TEXT NOT NULL DEFAULT '[]'; ALTER TABLE submissions ADD COLUMN media_bytes INTEGER NOT NULL DEFAULT 0; CREATE TABLE IF NOT EXISTS media_chunks (submission_id TEXT NOT NULL, file_no INTEGER NOT NULL, part INTEGER NOT NULL, data TEXT NOT NULL, PRIMARY KEY(submission_id,file_no,part));
```

If migrating to R2 later, old D1 files remain readable. New submissions use R2. No automatic retention deletion, so monitor storage and remove data only according to teaching policy. Existing older records with no files remain readable. A client retry is safe after a failed storage write, but an interrupted upload may require administrative cleanup.

## Model usage monitoring

Admin-only `GET /api/admin/usage` requires a verified OAuth session with canManageDatabase and one of the two authorized administrator email addresses. All site AI calls create a usage record before invocation and record returned token counts and Neurons if supplied. Unknown/unreported usage remains null; failures are recorded. Data starts at this deployment; historical calls are not reconstructed. Daily usage uses UTC, with 00:00 UTC = 08:00 Asia/Taipei. Cloudflare's 10,000 free Neurons/day are account-wide; the site shows actual recorded consumption and an upper bound on remaining allocation, not an authoritative account balance. The account balance is not available through the current Worker binding. Gemini is not yet configured. This dashboard does not activate paid plans or enforce a new quota.

For existing databases, run this idempotent migration:

```sql
CREATE TABLE IF NOT EXISTS model_usage (id TEXT PRIMARY KEY, utc_day TEXT NOT NULL, created TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, status TEXT NOT NULL, neurons REAL, input_tokens INTEGER, output_tokens INTEGER); CREATE INDEX IF NOT EXISTS idx_model_usage_day_provider ON model_usage(utc_day,provider,model);
```

## Login and learning analytics

The application tracks verified site sessions using a SHA-256 digest of the bearer token (never stores the raw bearer token), account ID, verified email, first/latest activity, lesson visits, self-reported completion and estimated foreground course activity via a one-minute heartbeat. Taiwan calendar day (UTC+8) is used for learning analytics, separate from UTC-based Workers AI billing. Reloading one token does not count as a new login. Existing authenticated submissions contribute to grading statistics; legacy test submissions are excluded. D1 learning progress is account-scoped and synced; notes stay local and are stored separately by account. Old unassigned local browser data is not automatically attributed to any user. Existing historical sessions and unsynced progress are not reconstructed. The dashboard is restricted to the same two authorized administrators and shows at most 200 recent active accounts plus the newest 30 sessions; no raw tokens, notes or work contents are returned.

The time metric is an estimate, not a measure of attention. The browser sends a heartbeat only while the course page is visible; the server credits bounded time intervals per account per day. Completion is self-reported and not the same as submission or AI grade.

Idempotent migration:

```sql
CREATE TABLE IF NOT EXISTS learning_accounts(student_id TEXT PRIMARY KEY,email TEXT NOT NULL,first_seen TEXT NOT NULL,last_seen TEXT NOT NULL); CREATE TABLE IF NOT EXISTS learning_sessions(session_hash TEXT PRIMARY KEY,student_id TEXT NOT NULL,day TEXT NOT NULL,first_seen TEXT NOT NULL,last_seen TEXT NOT NULL); CREATE INDEX IF NOT EXISTS idx_learning_sessions_day ON learning_sessions(day,student_id); CREATE INDEX IF NOT EXISTS idx_learning_sessions_student ON learning_sessions(student_id,first_seen); CREATE TABLE IF NOT EXISTS learning_daily(student_id TEXT NOT NULL,day TEXT NOT NULL,visits INTEGER NOT NULL DEFAULT 0,active_seconds INTEGER NOT NULL DEFAULT 0,last_ping_ms INTEGER NOT NULL DEFAULT 0,last_seen TEXT NOT NULL,PRIMARY KEY(student_id,day)); CREATE INDEX IF NOT EXISTS idx_learning_daily_day ON learning_daily(day); CREATE TABLE IF NOT EXISTS learning_progress(student_id TEXT NOT NULL,lesson_id INTEGER NOT NULL,visits INTEGER NOT NULL DEFAULT 0,done INTEGER NOT NULL DEFAULT 0,last_seen TEXT NOT NULL,completed_at TEXT,PRIMARY KEY(student_id,lesson_id)); CREATE INDEX IF NOT EXISTS idx_learning_progress_lesson ON learning_progress(lesson_id,done);
```
