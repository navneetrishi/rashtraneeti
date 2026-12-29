CREATE TABLE IF NOT EXISTS votes (
  seat   TEXT NOT NULL,
  device TEXT NOT NULL,
  choice TEXT NOT NULL,
  ip     TEXT NOT NULL,
  day    TEXT NOT NULL,
  PRIMARY KEY (seat, device)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS votes_ip ON votes (ip, day);
