CREATE TABLE IF NOT EXISTS uses (
  place TEXT NOT NULL,    -- blog.example.com, or with its path when the badge's Referer has one
  kind TEXT NOT NULL,     -- font or badge
  version TEXT NOT NULL,  -- v1.028, empty for the badge
  day TEXT NOT NULL,      -- in Korean time
  count INTEGER NOT NULL,
  PRIMARY KEY (place, kind, version, day)
) WITHOUT ROWID;
