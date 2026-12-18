CREATE TABLE IF NOT EXISTS submissions (
  id TEXT PRIMARY KEY,
  day TEXT NOT NULL,
  created TEXT NOT NULL,
  label TEXT NOT NULL,
  work TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  result TEXT,
  error TEXT,
  student_id TEXT NOT NULL,
  lesson_id INTEGER NOT NULL,
  lesson_title TEXT NOT NULL,
  requirements TEXT NOT NULL DEFAULT '',
  files_json TEXT NOT NULL DEFAULT '[]',
  media_bytes INTEGER NOT NULL DEFAULT 0,
  gemini_consent INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_day ON submissions(day);
CREATE INDEX IF NOT EXISTS idx_status ON submissions(status);
CREATE INDEX IF NOT EXISTS idx_student_day ON submissions(student_id, day);

CREATE TABLE IF NOT EXISTS media_chunks (submission_id TEXT NOT NULL, file_no INTEGER NOT NULL, part INTEGER NOT NULL, data TEXT NOT NULL, PRIMARY KEY(submission_id,file_no,part));

CREATE TABLE IF NOT EXISTS model_usage (id TEXT PRIMARY KEY, utc_day TEXT NOT NULL, created TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, status TEXT NOT NULL, neurons REAL, input_tokens INTEGER, output_tokens INTEGER, provider_day TEXT); CREATE INDEX IF NOT EXISTS idx_model_usage_day_provider ON model_usage(utc_day,provider,model);

CREATE TABLE IF NOT EXISTS learning_accounts(student_id TEXT PRIMARY KEY,email TEXT NOT NULL,first_seen TEXT NOT NULL,last_seen TEXT NOT NULL); CREATE TABLE IF NOT EXISTS learning_sessions(session_hash TEXT PRIMARY KEY,student_id TEXT NOT NULL,day TEXT NOT NULL,first_seen TEXT NOT NULL,last_seen TEXT NOT NULL); CREATE INDEX IF NOT EXISTS idx_learning_sessions_day ON learning_sessions(day,student_id); CREATE INDEX IF NOT EXISTS idx_learning_sessions_student ON learning_sessions(student_id,first_seen); CREATE TABLE IF NOT EXISTS learning_daily(student_id TEXT NOT NULL,day TEXT NOT NULL,visits INTEGER NOT NULL DEFAULT 0,active_seconds INTEGER NOT NULL DEFAULT 0,last_ping_ms INTEGER NOT NULL DEFAULT 0,last_seen TEXT NOT NULL,PRIMARY KEY(student_id,day)); CREATE INDEX IF NOT EXISTS idx_learning_daily_day ON learning_daily(day); CREATE TABLE IF NOT EXISTS learning_progress(student_id TEXT NOT NULL,lesson_id INTEGER NOT NULL,visits INTEGER NOT NULL DEFAULT 0,done INTEGER NOT NULL DEFAULT 0,last_seen TEXT NOT NULL,completed_at TEXT,PRIMARY KEY(student_id,lesson_id)); CREATE INDEX IF NOT EXISTS idx_learning_progress_lesson ON learning_progress(lesson_id,done);
