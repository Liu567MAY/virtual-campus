package com.virtualcampus.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.virtualcampus.dto.ApiResponse;
import com.virtualcampus.dto.FeedbackPage;
import com.virtualcampus.dto.FeedbackResponse;
import com.virtualcampus.security.CampusUserDetails;
import com.virtualcampus.service.FeedbackService;
import com.virtualcampus.validation.FeedbackInputValidator;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping(value = "/api/feedback", produces = MediaType.APPLICATION_JSON_VALUE)
public class FeedbackController {
    private final FeedbackService feedbacks;

    public FeedbackController(FeedbackService feedbacks) {
        this.feedbacks = feedbacks;
    }

    @PostMapping(consumes = MediaType.APPLICATION_JSON_VALUE)
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<FeedbackResponse> submit(@AuthenticationPrincipal CampusUserDetails principal,
                                                @RequestBody JsonNode body) {
        return ApiResponse.ok("反馈已提交", feedbacks.submit(principal.getUserId(),
                FeedbackInputValidator.submission(body)));
    }

    @GetMapping("/me")
    public ApiResponse<FeedbackPage> me(@AuthenticationPrincipal CampusUserDetails principal,
                                        @RequestParam MultiValueMap<String, String> query) {
        var page = FeedbackInputValidator.page(query);
        return ApiResponse.ok("成功", feedbacks.getMine(principal.getUserId(), page.beforeId(), page.limit()));
    }
}
