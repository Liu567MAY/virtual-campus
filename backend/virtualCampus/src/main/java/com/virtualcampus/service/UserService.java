package com.virtualcampus.service;

import java.sql.SQLException;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import java.util.Objects;

import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.virtualcampus.dto.UserResponse;
import com.virtualcampus.entity.User;
import com.virtualcampus.exception.ApiException;
import com.virtualcampus.mapper.UserMapper;

@Service
public class UserService {

    private final UserMapper userMapper;
    private final PasswordEncoder passwordEncoder;

    public UserService(UserMapper userMapper, PasswordEncoder passwordEncoder) {
        this.userMapper = userMapper;
        this.passwordEncoder = passwordEncoder;
    }

    @Transactional
    public UserResponse register(String studentId, String rawPassword, String nickname, String major,
            Integer admissionYear, List<String> interests) {
        User user = new User();
        user.setStudentId(studentId);
        user.setPasswordHash(passwordEncoder.encode(rawPassword));
        user.setNickname(nickname);
        user.setMajor(major);
        user.setAdmissionYear(admissionYear);
        user.setInterests(List.copyOf(interests));

        try {
            userMapper.insert(user);
        } catch (DuplicateKeyException exception) {
            if (isStudentIdConflict(exception)) {
                throw new ApiException(HttpStatus.CONFLICT, "STUDENT_ID_EXISTS", "该学号已注册");
            }
            throw exception;
        }
        return toResponse(userMapper.selectById(user.getId()));
    }

    public User findByStudentId(String studentId) {
        return userMapper.selectOne(new LambdaQueryWrapper<User>().eq(User::getStudentId, studentId));
    }

    public UserResponse getMe(long userId) {
        return toResponse(requireUser(userMapper.selectById(userId)));
    }

    @Transactional
    public UserResponse updateMe(long userId, Map<String, Object> changes) {
        User user = requireUser(userMapper.selectByIdForUpdate(userId));
        String nickname = changes.containsKey("nickname") ? (String) changes.get("nickname") : user.getNickname();
        String major = changes.containsKey("major") ? (String) changes.get("major") : user.getMajor();
        Integer admissionYear = changes.containsKey("admissionYear")
                ? (Integer) changes.get("admissionYear") : user.getAdmissionYear();
        List<String> interests = changes.containsKey("interests")
                ? stringList(changes.get("interests")) : user.getInterests();

        if (Objects.equals(nickname, user.getNickname())
                && Objects.equals(major, user.getMajor())
                && Objects.equals(admissionYear, user.getAdmissionYear())
                && Objects.equals(interests, user.getInterests())) {
            return toResponse(user);
        }

        user.setNickname(nickname);
        user.setMajor(major);
        user.setAdmissionYear(admissionYear);
        user.setInterests(interests);
        userMapper.updateProfile(user);
        return toResponse(requireUser(userMapper.selectById(userId)));
    }

    @SuppressWarnings("unchecked")
    private static List<String> stringList(Object value) {
        return List.copyOf((List<String>) value);
    }

    private static User requireUser(User user) {
        if (user == null) {
            throw new ApiException(HttpStatus.UNAUTHORIZED, "UNAUTHORIZED", "请先登录");
        }
        return user;
    }

    private static UserResponse toResponse(User user) {
        return new UserResponse(
                user.getId().toString(),
                user.getStudentId(),
                user.getNickname(),
                user.getMajor(),
                user.getAdmissionYear(),
                List.copyOf(user.getInterests()),
                user.getCreatedAt().toInstant(ZoneOffset.UTC),
                user.getUpdatedAt().toInstant(ZoneOffset.UTC));
    }

    private static boolean isStudentIdConflict(DuplicateKeyException exception) {
        for (Throwable cause = exception; cause != null; cause = cause.getCause()) {
            if (cause instanceof SQLException sqlException
                    && sqlException.getErrorCode() == 1062
                    && sqlException.getMessage() != null
                    && sqlException.getMessage().contains("uq_users_student_id")) {
                return true;
            }
        }
        return false;
    }
}
