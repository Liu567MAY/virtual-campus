package com.virtualcampus.validation;

import com.fasterxml.jackson.databind.JsonNode;
import com.virtualcampus.exception.ApiException;
import org.springframework.http.HttpStatus;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/** Keeps JSON types strict and distinguishes an omitted PATCH field from null. */
public final class UserInputValidator {
    private static final Pattern STUDENT_ID = Pattern.compile("^27[0-9]{8}$");
    private static final Set<String> PROFILE_FIELDS = Set.of("nickname", "major", "admissionYear", "interests");
    private static final Set<String> REGISTER_FIELDS = Set.of("studentId", "password", "nickname", "major", "admissionYear", "interests");

    private UserInputValidator() { }

    public static RegisterInput registration(JsonNode body) {
        var errors = new LinkedHashMap<String, String>();
        object(body, REGISTER_FIELDS, errors);
        String studentId = studentId(body, errors);
        String password = string(body, "password", errors);
        if (password != null && (!validUnicode(password) || codePoints(password) < 8
                || codePoints(password) > 64 || password.getBytes(StandardCharsets.UTF_8).length > 72
                || stripSpace(password).isEmpty())) {
            errors.put("password", "密码须为8–64个字符、UTF-8不超过72字节，且不能全为空白");
        }
        String nickname = nickname(body, errors);
        String major = body.has("major") ? major(body.get("major"), errors) : null;
        Integer year = body.has("admissionYear") ? year(body.get("admissionYear"), errors) : null;
        List<String> interests = body.has("interests") ? interests(body.get("interests"), errors) : List.of();
        check(errors);
        return new RegisterInput(studentId, password, nickname, major, year, interests);
    }

    public static LoginInput login(JsonNode body) {
        var errors = new LinkedHashMap<String, String>();
        object(body, Set.of("studentId", "password"), errors);
        String studentId = studentId(body, errors);
        String password = string(body, "password", errors);
        if (password != null && password.isEmpty()) {
            errors.put("password", "请输入密码");
        }
        check(errors);
        // Reject before bcrypt can truncate/reject an overlong value.
        if (!validUnicode(password) || codePoints(password) > 64
                || password.getBytes(StandardCharsets.UTF_8).length > 72) {
            throw new ApiException(HttpStatus.UNAUTHORIZED, "INVALID_CREDENTIALS", "学号或密码错误");
        }
        return new LoginInput(studentId, password);
    }

    public static Map<String, Object> profile(JsonNode body) {
        var errors = new LinkedHashMap<String, String>();
        object(body, PROFILE_FIELDS, errors);
        if (body.isEmpty()) errors.put("body", "至少提交一个可修改字段");
        var changes = new LinkedHashMap<String, Object>();
        if (body.has("nickname")) changes.put("nickname", nickname(body, errors));
        if (body.has("major")) changes.put("major", major(body.get("major"), errors));
        if (body.has("admissionYear")) changes.put("admissionYear", year(body.get("admissionYear"), errors));
        if (body.has("interests")) changes.put("interests", interests(body.get("interests"), errors));
        check(errors);
        return changes;
    }

    private static void object(JsonNode body, Set<String> allowed, Map<String, String> errors) {
        if (body == null || !body.isObject()) {
            throw validation(Map.of("body", "请求体必须是 JSON 对象"));
        }
        body.fieldNames().forEachRemaining(name -> {
            if (!allowed.contains(name)) errors.put("body", "请求包含不支持的字段");
        });
    }

    private static String string(JsonNode body, String field, Map<String, String> errors) {
        JsonNode value = body.get(field);
        if (value == null || !value.isTextual()) {
            errors.put(field, "此字段必填且必须为字符串");
            return null;
        }
        return value.textValue();
    }

    private static String studentId(JsonNode body, Map<String, String> errors) {
        String value = string(body, "studentId", errors);
        if (value != null && !STUDENT_ID.matcher(value).matches()) {
            errors.put("studentId", "学号须为以27开头的10位数字");
        }
        return value;
    }

    private static String nickname(JsonNode body, Map<String, String> errors) {
        String value = string(body, "nickname", errors);
        if (value == null) return null;
        value = stripSpace(value);
        if (!validUnicode(value) || value.isEmpty() || codePoints(value) > 32) {
            errors.put("nickname", "昵称去除首尾空白后须为1–32个字符");
        }
        return value;
    }

    private static String major(JsonNode node, Map<String, String> errors) {
        if (node.isNull()) return null;
        if (!node.isTextual()) {
            errors.put("major", "专业必须为字符串或null");
            return null;
        }
        String value = stripSpace(node.textValue());
        if (!validUnicode(value) || codePoints(value) > 100) errors.put("major", "专业最多100个字符");
        return value.isEmpty() ? null : value;
    }

    private static Integer year(JsonNode node, Map<String, String> errors) {
        if (node.isNull()) return null;
        if (!node.isIntegralNumber() || !node.canConvertToInt() || node.intValue() < 1900 || node.intValue() > 2100) {
            errors.put("admissionYear", "入学年份须为1900–2100之间的整数或null");
            return null;
        }
        return node.intValue();
    }

    private static List<String> interests(JsonNode node, Map<String, String> errors) {
        if (!node.isArray() || node.size() > 10) {
            errors.put("interests", "兴趣须为字符串数组，最多10项；清空请传[]");
            return List.of();
        }
        var values = new ArrayList<String>();
        var seen = new HashSet<String>();
        for (JsonNode item : node) {
            if (!item.isTextual()) {
                errors.put("interests", "每项兴趣必须是字符串");
                continue;
            }
            String value = stripSpace(item.textValue());
            if (!validUnicode(value) || value.isEmpty() || codePoints(value) > 20) {
                errors.put("interests", "每项兴趣去除首尾空白后须为1–20个字符");
            } else if (!seen.add(value)) {
                errors.put("interests", "兴趣不能重复");
            } else {
                values.add(value);
            }
        }
        return List.copyOf(values);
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

    private static int codePoints(String value) {
        return value.codePointCount(0, value.length());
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
        return new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "请求参数不正确", Map.of("fieldErrors", errors));
    }

    public record RegisterInput(String studentId, String password, String nickname, String major,
                                Integer admissionYear, List<String> interests) {
        @Override public String toString() { return "RegisterInput[redacted]"; }
    }

    public record LoginInput(String studentId, String password) {
        @Override public String toString() { return "LoginInput[redacted]"; }
    }
}
