CREATE TABLE IF NOT EXISTS scam_cases (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date TEXT    NOT NULL,            -- ISO date YYYY-MM-DD
    city        TEXT    NOT NULL,
    company     TEXT    NOT NULL,
    scam_type   TEXT    NOT NULL,
    platform    TEXT    NOT NULL,
    victim_type TEXT    NOT NULL DEFAULT 'Job Seekers',
    amount_lost INTEGER NOT NULL DEFAULT 0,  -- INR
    risk_score  INTEGER NOT NULL,            -- 0-100
    reason      TEXT,
    source      TEXT    NOT NULL DEFAULT 'seed'  -- seed | user_report
);

CREATE INDEX IF NOT EXISTS idx_cases_city ON scam_cases (city);
CREATE INDEX IF NOT EXISTS idx_cases_date ON scam_cases (report_date);

CREATE TABLE IF NOT EXISTS analyses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    input_text  TEXT    NOT NULL,
    risk_score  INTEGER NOT NULL,
    verdict     TEXT    NOT NULL,
    city        TEXT,
    company     TEXT,
    scam_type   TEXT,
    platform    TEXT
);
