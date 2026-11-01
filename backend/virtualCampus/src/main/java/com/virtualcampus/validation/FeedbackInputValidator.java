package com.virtualcampus.validation;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

import com.fasterxml.jackson.databind.JsonNode;
import com.virtualcampus.exception.ApiException;
import org.springframework.http.HttpStatus;
import org.springframework.util.MultiValueMap;

public final class FeedbackInputValidator {
    private static final Set<String> BODY_FIELDS = Set.of("score", "favoriteFeature", "desiredFeature", "suggestion");
    private static final Set<String> QUERY_FIELDS = Set.of("beforeId", "limit");
    private static final Pattern POSITIVE_DECIMAL = Pattern.compile("[1-9][0-9]*");

    private FeedbackInputValidator() { }

    public static SubmitInput submission(JsonNode body) {
        var errors = new LinkedHashMap<String, String>();
        if (body == null || !body.isObject()) {
            throw validation(Map.of("body", "请求体必须是 JSON 对象"));
        }
        body.fieldNames().forEachRemaining(name -> {
            if (!BODY_FIELDS.contains(name)) errors.put("body", "请求包含不支持的字段");
        });

        JsonNode scoreNode = body.get("score");
        Integer score = null;
        if (scoreNode == null || !scoreNode.isIntegralNumber() || !scoreNode.canConvertToInt()
                || scoreNode.intValue() < 1 || scoreNode.intValue() > 5) {
            errors.put("score", "评分须为1–5之间的整数");
        } else {
            score = scoreNode.intValue();
        }
        String favorite = optionalText(body.get("favoriteFeature"), "favoriteFeature", 200, errors);
        String desired = optionalText(body.get("desiredFeature"), "desiredFeature", 1000, errors);
        String suggestion = optionalText(body.get("suggestion"), "suggestion", 2000, errors);
        check(errors);
        return new SubmitInput(score, favorite, desired, suggestion);
    }

    public static PageInput page(MultiValueMap<String, String> query) {
        var errors = new LinkedHashMap<String, String>();
        query.forEach((name, values) -> {
            if (!QUERY_FIELDS.contains(name)) errors.put("query", "查询包含不支持的参数");
            if (values == null || values.size() != 1) errors.put(name, "参数只能提供一次");
        });

        String beforeIdValue = single(query, "beforeId", errors);
        String limitValue = single(query, "limit", errors);
        Long beforeId = beforeIdValue == null ? null : positiveLong(beforeIdValue, "beforeId", errors);
        int limit = 20;
        if (limitValue != null) {
            Long parsed = positiveLong(limitValue, "limit", errors);
            if (parsed != null) {
                if (parsed > 50) errors.put("limit", "每页数量须为1–50");
                else limit = parsed.intValue();
            }
        }
        check(errors);
        return new PageInput(beforeId, limit);
    }

    private static String single(MultiValueMap<String, String> query, String name, Map<String, String> errors) {
        if (!query.containsKey(name)) return null;
        var values = query.get(name);
        if (values == null || values.size() != 1) {
            errors.put(name, "参数只能提供一次");
            return null;
        }
        String value = values.get(0);
        if (value == null) errors.put(name, "参数不能为空");
        return value;
    }

    private static Long positiveLong(String value, String name, Map<String, String> errors) {
        if (!POSITIVE_DECIMAL.matcher(value).matches()) {
            errors.put(name, "参数须为正整数十进制字符串");
            return null;
        }
        try {
            return Long.parseLong(value);
        } catch (NumberFormatException exception) {
            errors.put(name, "参数超过允许范围");
            return null;
        }
    }

    private static String optionalText(JsonNode node, String name, int maxCodePoints,
                                       Map<String, String> errors) {
        if (node == null || node.isNull()) return null;
        if (!node.isTextual()) {
            errors.put(name, "此字段必须是字符串或null");
            return null;
        }
        String value = node.textValue();
        if (!validUnicode(value)) {
            errors.put(name, "此字段包含非法Unicode字符");
            return null;
        }
        value = stripSpace(value);
        if (value.codePointCount(0, value.length()) > maxCodePoints) {
            errors.put(name, "此字段最多" + maxCodePoints + "个字符");
        }
        return value.isEmpty() ? null : value;
    }

    private static String stripSpace(String value) {
        int start = 0;
        int end = value.length();
        while (start < end && space(value.codePointAt(start))) start += Character.charCount(value.codePointAt(start));
        while (end > start && space(value.codePointBefore(end))) end -= Character.charCount(value.codePointBefore(end));
        return value.substring(start, end);
    }

    private static boolean space(int codePoint) {
        return Character.isWhitespace(codePoint) || Character.isSpaceChar(codePoint);
    }

    private static boolean validUnicode(String value) {
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            if (Character.isHighSurrogate(c)) {
                if (++i >= value.length() || !Character.isLowSurrogate(value.charAt(i))) return false;
            } else if (Character.isLowSurrogate(c)) return false;
        }
        return true;
    }

    private static void check(Map<String, String> errors) {
        if (!errors.isEmpty()) throw validation(errors);
    }

    private static ApiException validation(Map<String, String> errors) {
        return new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "请求参数不正确",
                Map.of("fieldErrors", errors));
    }

    public record SubmitInput(Integer score, String favoriteFeature, String desiredFeature, String suggestion) { }

    public record PageInput(Long beforeId, int limit) { }
}
