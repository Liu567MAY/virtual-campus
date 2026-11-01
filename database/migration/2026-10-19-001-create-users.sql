-- Migration 2026-10-19-001: create users in an existing MySQL schema.
-- Inspect and back up the target first. Stop if users already exists.
-- Requires MySQL 8.0.16+, strict SQL mode, and UTC database sessions.

CREATE TABLE `users` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `student_id` VARCHAR(10) NOT NULL,
    `password_hash` VARCHAR(255) NOT NULL,
    `nickname` VARCHAR(32) NOT NULL,
    `major` VARCHAR(100) NULL,
    `admission_year` SMALLINT NULL,
    `interests` JSON NOT NULL DEFAULT (JSON_ARRAY()),
    `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (`id`),
    UNIQUE KEY `uq_users_student_id` (`student_id`),
    CONSTRAINT `ck_users_student_id_format`
        CHECK (REGEXP_LIKE(`student_id`, '^27[0-9]{8}$', 'c')),
    CONSTRAINT `ck_users_password_hash_nonblank`
        CHECK (CHAR_LENGTH(TRIM(`password_hash`)) > 0),
    CONSTRAINT `ck_users_nickname_nonblank`
        CHECK (CHAR_LENGTH(TRIM(`nickname`)) > 0),
    CONSTRAINT `ck_users_major_nonblank`
        CHECK (`major` IS NULL OR CHAR_LENGTH(TRIM(`major`)) > 0),
    CONSTRAINT `ck_users_admission_year_range`
        CHECK (`admission_year` IS NULL OR `admission_year` BETWEEN 1900 AND 2100),
    CONSTRAINT `ck_users_interests_array`
        CHECK (JSON_TYPE(`interests`) = 'ARRAY')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
