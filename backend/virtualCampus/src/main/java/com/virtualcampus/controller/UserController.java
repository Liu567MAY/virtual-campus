package com.virtualcampus.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.virtualcampus.dto.ApiResponse;
import com.virtualcampus.dto.UserResponse;
import com.virtualcampus.security.CampusUserDetails;
import com.virtualcampus.service.UserService;
import com.virtualcampus.validation.UserInputValidator;
import org.springframework.http.MediaType;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping(value = "/api/users/me", produces = MediaType.APPLICATION_JSON_VALUE)
public class UserController {
    private final UserService users;

    public UserController(UserService users) {
        this.users = users;
    }

    @GetMapping
    public ApiResponse<UserResponse> me(@AuthenticationPrincipal CampusUserDetails principal) {
        return ApiResponse.ok("成功", users.getMe(principal.getUserId()));
    }

    @PatchMapping(consumes = MediaType.APPLICATION_JSON_VALUE)
    public ApiResponse<UserResponse> update(@AuthenticationPrincipal CampusUserDetails principal,
                                           @RequestBody JsonNode body) {
        return ApiResponse.ok("资料已更新", users.updateMe(principal.getUserId(), UserInputValidator.profile(body)));
    }
}
