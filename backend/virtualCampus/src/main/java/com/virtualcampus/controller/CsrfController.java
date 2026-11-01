package com.virtualcampus.controller;

import com.virtualcampus.dto.ApiResponse;
import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class CsrfController {
    @GetMapping("/api/auth/csrf")
    public ApiResponse<CsrfResponse> csrf(CsrfToken csrfToken) {
        return ApiResponse.ok("成功", new CsrfResponse(csrfToken.getHeaderName(), csrfToken.getToken()));
    }

    public record CsrfResponse(String headerName, String token) { }
}
