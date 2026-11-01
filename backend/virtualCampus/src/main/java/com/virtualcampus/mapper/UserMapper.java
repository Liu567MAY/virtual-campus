package com.virtualcampus.mapper;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Result;
import org.apache.ibatis.annotations.Results;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.virtualcampus.entity.User;

@Mapper
public interface UserMapper extends BaseMapper<User> {

    @Select("SELECT id, student_id, password_hash, nickname, major, admission_year, interests, created_at, updated_at "
            + "FROM users WHERE id = #{id} FOR UPDATE")
    @Results({
            @Result(id = true, column = "id", property = "id"),
            @Result(column = "student_id", property = "studentId"),
            @Result(column = "password_hash", property = "passwordHash"),
            @Result(column = "nickname", property = "nickname"),
            @Result(column = "major", property = "major"),
            @Result(column = "admission_year", property = "admissionYear"),
            @Result(column = "interests", property = "interests", typeHandler = StringListJsonTypeHandler.class),
            @Result(column = "created_at", property = "createdAt"),
            @Result(column = "updated_at", property = "updatedAt")
    })
    User selectByIdForUpdate(long id);

    @Update("UPDATE users SET nickname = #{nickname}, major = #{major}, admission_year = #{admissionYear}, "
            + "interests = #{interests,typeHandler=com.virtualcampus.mapper.StringListJsonTypeHandler}, "
            + "updated_at = UTC_TIMESTAMP(3) WHERE id = #{id}")
    int updateProfile(User user);
}
