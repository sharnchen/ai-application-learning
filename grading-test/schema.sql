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
  requirements TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_day ON submissions(day);
CREATE INDEX IF NOT EXISTS idx_status ON submissions(status);
CREATE INDEX IF NOT EXISTS idx_student_day ON submissions(student_id, day);
