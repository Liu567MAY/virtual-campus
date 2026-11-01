package com.virtualcampus.mapper;

import java.util.List;

import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.virtualcampus.entity.Feedback;

@Mapper
public interface FeedbackMapper extends BaseMapper<Feedback> {

    @Select("SELECT id, user_id, score, favorite_feature, desired_feature, suggestion, created_at "
            + "FROM feedback WHERE user_id = #{userId} AND id = #{id}")
    Feedback selectOwnedById(@Param("userId") long userId, @Param("id") long id);

    @Select({
            "<script>",
            "SELECT id, user_id, score, favorite_feature, desired_feature, suggestion, created_at",
            "FROM feedback WHERE user_id = #{userId}",
            "<if test='beforeId != null'>AND id &lt; #{beforeId}</if>",
            "ORDER BY id DESC LIMIT #{limit}",
            "</script>"
    })
    List<Feedback> selectOwnedPage(@Param("userId") long userId, @Param("beforeId") Long beforeId,
                                   @Param("limit") int limit);
}
