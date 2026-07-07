-- ============================================================
--  EduReport — Supabase Database Setup
--  Run this in: Supabase Dashboard → SQL Editor → New Query
-- ============================================================

-- 1. Schools table (one row per school account)
CREATE TABLE IF NOT EXISTS schools (
  id              UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id         UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  school_name     TEXT NOT NULL,
  address         TEXT,
  motto           TEXT,
  accent_color    TEXT DEFAULT '#c89b3c',
  columns         TEXT DEFAULT '[]',        -- JSON array of {name, type}
  optional_fields TEXT DEFAULT '{}',        -- JSON object of booleans
  badge_url       TEXT DEFAULT '',
  created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Uploads history table
CREATE TABLE IF NOT EXISTS uploads (
  id            UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  school_id     UUID NOT NULL REFERENCES schools(id) ON DELETE CASCADE,
  term          TEXT,
  year          TEXT,
  class_name    TEXT,
  student_count INT,
  created_at    TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Row Level Security — each school only sees their own data
ALTER TABLE schools ENABLE ROW LEVEL SECURITY;
ALTER TABLE uploads ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Schools: owner access only"
  ON schools FOR ALL
  USING (auth.uid() = user_id);

CREATE POLICY "Uploads: owner access only"
  ON uploads FOR ALL
  USING (
    school_id IN (
      SELECT id FROM schools WHERE user_id = auth.uid()
    )
  );

-- ============================================================
--  Storage bucket for school badges
--  Run this separately after creating the tables
-- ============================================================

-- Go to: Supabase Dashboard → Storage → New Bucket
--   Name: badges
--   Public: YES (tick the checkbox)
--
-- Then add this storage policy:
-- Dashboard → Storage → badges → Policies → New Policy
--   Policy name: Allow authenticated uploads
--   Allowed operations: SELECT, INSERT, UPDATE, DELETE
--   Target roles: authenticated

-- ============================================================
--  Done! Copy your Project URL and anon key from:
--  Supabase Dashboard → Settings → API
--  and paste them into your .env file
-- ============================================================
