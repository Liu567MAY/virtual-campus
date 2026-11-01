package com.virtualcampus.dto;

import java.util.List;

public record FeedbackPage(
        List<FeedbackResponse> items,
        boolean hasMore,
        String nextBeforeId) {
}
