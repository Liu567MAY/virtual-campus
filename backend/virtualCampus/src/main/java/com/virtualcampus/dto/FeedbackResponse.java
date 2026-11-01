package com.virtualcampus.dto;

import java.time.Instant;

public record FeedbackResponse(
        String id,
        Integer score,
        String favoriteFeature,
        String desiredFeature,
        String suggestion,
        Instant createdAt) {
}
