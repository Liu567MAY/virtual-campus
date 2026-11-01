package com.virtualcampus.service;

import java.time.ZoneOffset;
import java.util.List;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.virtualcampus.dto.FeedbackPage;
import com.virtualcampus.dto.FeedbackResponse;
import com.virtualcampus.entity.Feedback;
import com.virtualcampus.mapper.FeedbackMapper;
import com.virtualcampus.validation.FeedbackInputValidator.SubmitInput;

@Service
public class FeedbackService {
    private final FeedbackMapper feedbackMapper;

    public FeedbackService(FeedbackMapper feedbackMapper) {
        this.feedbackMapper = feedbackMapper;
    }

    @Transactional
    public FeedbackResponse submit(long userId, SubmitInput input) {
        Feedback feedback = new Feedback();
        feedback.setUserId(userId);
        feedback.setScore(input.score());
        feedback.setFavoriteFeature(input.favoriteFeature());
        feedback.setDesiredFeature(input.desiredFeature());
        feedback.setSuggestion(input.suggestion());
        feedbackMapper.insert(feedback);
        return toResponse(feedbackMapper.selectOwnedById(userId, feedback.getId()));
    }

    @Transactional(readOnly = true)
    public FeedbackPage getMine(long userId, Long beforeId, int limit) {
        List<Feedback> rows = feedbackMapper.selectOwnedPage(userId, beforeId, limit + 1);
        boolean hasMore = rows.size() > limit;
        List<FeedbackResponse> items = rows.subList(0, Math.min(rows.size(), limit)).stream()
                .map(FeedbackService::toResponse).toList();
        String nextBeforeId = hasMore ? items.get(items.size() - 1).id() : null;
        return new FeedbackPage(items, hasMore, nextBeforeId);
    }

    private static FeedbackResponse toResponse(Feedback feedback) {
        return new FeedbackResponse(
                feedback.getId().toString(),
                feedback.getScore(),
                feedback.getFavoriteFeature(),
                feedback.getDesiredFeature(),
                feedback.getSuggestion(),
                feedback.getCreatedAt().toInstant(ZoneOffset.UTC));
    }
}
