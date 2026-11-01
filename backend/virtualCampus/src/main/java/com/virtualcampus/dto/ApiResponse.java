package com.virtualcampus.dto;

public record ApiResponse<T>(String code, String message, T data) {
    public static <T> ApiResponse<T> ok(String message, T data) {
        return new ApiResponse<>("OK", message, data);
    }

    public static ApiResponse<Object> error(String code, String message, Object data) {
        return new ApiResponse<>(code, message, data);
    }
}
