CREATE TABLE IF NOT EXISTS votes (
  seat   TEXT NOT NULL,
  device TEXT NOT NULL,
  choice TEXT NOT NULL,
  ip     TEXT NOT NULL,
  day    TEXT NOT NULL,
  PRIMARY KEY (seat, device)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS votes_ip ON votes (ip, day);
-- Running totals, kept by the triggers, so that showing a result never counts every vote again.
CREATE TABLE IF NOT EXISTS tally (seat TEXT NOT NULL, choice TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (seat, choice)) WITHOUT ROWID;
CREATE TRIGGER IF NOT EXISTS vote_new AFTER INSERT ON votes BEGIN INSERT INTO tally VALUES (NEW.seat, NEW.choice, 1) ON CONFLICT (seat, choice) DO UPDATE SET n = n + 1; END;
CREATE TRIGGER IF NOT EXISTS vote_gone AFTER DELETE ON votes BEGIN UPDATE tally SET n = n - 1 WHERE seat = OLD.seat AND choice = OLD.choice; END;
CREATE TRIGGER IF NOT EXISTS vote_changed AFTER UPDATE OF choice ON votes WHEN NEW.choice <> OLD.choice BEGIN UPDATE tally SET n = n - 1 WHERE seat = OLD.seat AND choice = OLD.choice; INSERT INTO tally VALUES (NEW.seat, NEW.choice, 1) ON CONFLICT (seat, choice) DO UPDATE SET n = n + 1; END;
