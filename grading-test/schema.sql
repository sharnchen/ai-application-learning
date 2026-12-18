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
  media_bytes INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_day ON submissions(day);
CREATE INDEX IF NOT EXISTS idx_status ON submissions(status);
CREATE INDEX IF NOT EXISTS idx_student_day ON submissions(student_id, day);

CREATE TABLE IF NOT EXISTS media_chunks (submission_id TEXT NOT NULL, file_no INTEGER NOT NULL, part INTEGER NOT NULL, data TEXT NOT NULL, PRIMARY KEY(submission_id,file_no,part));

CREATE TABLE IF NOT EXISTS model_usage (id TEXT PRIMARY KEY, utc_day TEXT NOT NULL, created TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, status TEXT NOT NULL, neurons REAL, input_tokens INTEGER, output_tokens INTEGER); CREATE INDEX IF NOT EXISTS idx_model_usage_day_provider ON model_usage(utc_day,provider,model);
