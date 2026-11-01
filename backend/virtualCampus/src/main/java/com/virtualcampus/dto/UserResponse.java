package com.virtualcampus.dto;

import java.time.Instant;
import java.util.List;

public record UserResponse(
        String id,
        String studentId,
        String nickname,
        String major,
        Integer admissionYear,
        List<String> interests,
        Instant createdAt,
        Instant updatedAt) {
}
