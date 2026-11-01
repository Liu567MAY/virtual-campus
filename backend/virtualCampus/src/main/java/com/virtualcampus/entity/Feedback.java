package com.virtualcampus.entity;

import java.time.LocalDateTime;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;

@TableName("feedback")
public class Feedback {

    @TableId(value = "id", type = IdType.AUTO)
    private Long id;

    @TableField("user_id")
    private Long userId;

    @TableField("score")
    private Integer score;

    @TableField("favorite_feature")
    private String favoriteFeature;

    @TableField("desired_feature")
    private String desiredFeature;

    @TableField("suggestion")
    private String suggestion;

    @TableField("created_at")
    private LocalDateTime createdAt;

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public Long getUserId() {
        return userId;
    }

    public void setUserId(Long userId) {
        this.userId = userId;
    }

    public Integer getScore() {
        return score;
    }

    public void setScore(Integer score) {
        this.score = score;
    }

    public String getFavoriteFeature() {
        return favoriteFeature;
    }

    public void setFavoriteFeature(String favoriteFeature) {
        this.favoriteFeature = favoriteFeature;
    }

    public String getDesiredFeature() {
        return desiredFeature;
    }

    public void setDesiredFeature(String desiredFeature) {
        this.desiredFeature = desiredFeature;
    }

    public String getSuggestion() {
        return suggestion;
    }

    public void setSuggestion(String suggestion) {
        this.suggestion = suggestion;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(LocalDateTime createdAt) {
        this.createdAt = createdAt;
    }
}
