-- v0.62 (arch §11.1, §2.1).
-- Dev keys: the dev box's own key for reading what the app recorded (attempts with their key
-- presses, the client log, microphone recordings), which no longer need only the home network.
-- Made on the server with `python -m app.admin dev-key NAME`; stored as hashes, like skill tokens.
CREATE TABLE IF NOT EXISTS dev_keys (
  token_hash TEXT PRIMARY KEY,                 -- sha256 of the key the dev box holds
  name       TEXT NOT NULL,                    -- which machine it's for
  created_at TEXT NOT NULL,
  last_used  TEXT
);

-- What a student's device sent through its outbox besides attempts (a concept lesson finished),
-- by the id the device gave it: a resend after a Wi-Fi drop gets the first answer back and changes
-- nothing. Kept 90 days.
CREATE TABLE IF NOT EXISTS client_writes (
  id          TEXT PRIMARY KEY,                -- made by the client
  student_id  TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  kind        TEXT NOT NULL,                   -- lesson
  received_at TEXT NOT NULL,
  response    TEXT NOT NULL                    -- JSON: what the first request was answered
);
CREATE INDEX IF NOT EXISTS client_writes_received ON client_writes (received_at);
