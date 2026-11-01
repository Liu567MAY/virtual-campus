-- Migration 2026-10-19-002: add authenticated campus experience feedback.
-- Apply once after users migration 2026-10-19-001; do not overwrite an existing feedback table.
-- Requires MySQL 8.0.16+, strict SQL mode, and UTC database sessions.

CREATE TABLE `feedback` (
    `id` BIGINT NOT NULL AUTO_INCREMENT,
    `user_id` BIGINT NOT NULL,
    `score` TINYINT NOT NULL,
    `favorite_feature` VARCHAR(200) NULL,
    `desired_feature` VARCHAR(1000) NULL,
    `suggestion` VARCHAR(2000) NULL,
    `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    PRIMARY KEY (`id`),
    KEY `idx_feedback_user_id_id` (`user_id`, `id`),
    CONSTRAINT `fk_feedback_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE RESTRICT,
    CONSTRAINT `ck_feedback_score_range` CHECK (`score` BETWEEN 1 AND 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
