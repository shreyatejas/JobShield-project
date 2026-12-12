-- MySQL 8 schema. Create the database first:
--   CREATE DATABASE scam_job_analysis CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
--   USE scam_job_analysis;

CREATE TABLE IF NOT EXISTS scam_cases (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    report_date DATE         NOT NULL,
    city        VARCHAR(80)  NOT NULL,
    company     VARCHAR(160) NOT NULL,
    scam_type   VARCHAR(60)  NOT NULL,
    platform    VARCHAR(40)  NOT NULL,
    victim_type VARCHAR(40)  NOT NULL DEFAULT 'Job Seekers',
    amount_lost INT          NOT NULL DEFAULT 0,
    risk_score  TINYINT UNSIGNED NOT NULL,
    reason      TEXT,
    source      VARCHAR(20)  NOT NULL DEFAULT 'seed',
    INDEX idx_cases_city (city),
    INDEX idx_cases_date (report_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS analyses (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    input_text  TEXT         NOT NULL,
    risk_score  TINYINT UNSIGNED NOT NULL,
    verdict     VARCHAR(20)  NOT NULL,
    city        VARCHAR(80),
    company     VARCHAR(160),
    scam_type   VARCHAR(60),
    platform    VARCHAR(40)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
