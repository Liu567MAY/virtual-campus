package com.virtualcampus.dto;

import java.util.List;

public record BuildingDto(
        String id,
        String name,
        String category,
        String region,
        ScenePosition scenePosition,
        String description,
        List<String> images) {

    public record ScenePosition(double x, double z) {
    }

    public record Catalog(String layoutVersion, List<BuildingDto> items) {
    }

    public record Detail(String layoutVersion, BuildingDto building) {
    }
}
