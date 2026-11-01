package com.virtualcampus.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.virtualcampus.dto.ApiResponse;
import com.virtualcampus.dto.UserResponse;
import com.virtualcampus.security.CampusUserDetails;
import com.virtualcampus.service.UserService;
import com.virtualcampus.validation.UserInputValidator;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.authentication.session.SessionAuthenticationStrategy;
import org.springframework.security.web.context.SecurityContextRepository;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping(value = "/api/auth", produces = MediaType.APPLICATION_JSON_VALUE)
public class AuthController {
    private final UserService users;
    private final AuthenticationManager authenticationManager;
    private final SessionAuthenticationStrategy loginSessionStrategy;
    private final SecurityContextRepository contexts;

    public AuthController(UserService users, AuthenticationManager authenticationManager,
                          SessionAuthenticationStrategy loginSessionStrategy, SecurityContextRepository contexts) {
        this.users = users;
        this.authenticationManager = authenticationManager;
        this.loginSessionStrategy = loginSessionStrategy;
        this.contexts = contexts;
    }

    @PostMapping(value = "/register", consumes = MediaType.APPLICATION_JSON_VALUE)
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<UserResponse> register(@RequestBody JsonNode body) {
        var input = UserInputValidator.registration(body);
        return ApiResponse.ok("注册成功", users.register(input.studentId(), input.password(), input.nickname(),
                input.major(), input.admissionYear(), input.interests()));
    }

    @PostMapping(value = "/login", consumes = MediaType.APPLICATION_JSON_VALUE)
    public ApiResponse<UserResponse> login(@RequestBody JsonNode body, HttpServletRequest request,
                                           HttpServletResponse response) {
        var input = UserInputValidator.login(body);
        var authentication = authenticationManager.authenticate(
                UsernamePasswordAuthenticationToken.unauthenticated(input.studentId(), input.password()));
        var principal = (CampusUserDetails) authentication.getPrincipal();
        UserResponse user = users.getMe(principal.getUserId());
        loginSessionStrategy.onAuthentication(authentication, request, response);
        var context = SecurityContextHolder.createEmptyContext();
        context.setAuthentication(authentication);
        SecurityContextHolder.setContext(context);
        contexts.saveContext(context, request, response);
        return ApiResponse.ok("登录成功", user);
    }
}
