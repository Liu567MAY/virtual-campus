package com.virtualcampus.service;

import java.io.IOException;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import org.springframework.core.io.ClassPathResource;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.virtualcampus.dto.BuildingDto;
import com.virtualcampus.exception.ApiException;

@Service
public class BuildingCatalogService {

    private static final Set<String> CATEGORIES = Set.of(
            "academic", "library", "administration", "residence", "sports", "dining", "service");
    private static final Set<String> REGIONS = Set.of("south", "east", "west", "north");
    private static final String RESOURCE = "catalog/buildings.json";

    private final BuildingDto.Catalog catalog;
    private final Map<String, BuildingDto> byId;

    public BuildingCatalogService(ObjectMapper objectMapper) {
        ObjectMapper strictMapper = objectMapper.copy()
                .enable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
                .enable(DeserializationFeature.FAIL_ON_MISSING_CREATOR_PROPERTIES)
                .enable(DeserializationFeature.FAIL_ON_NULL_FOR_PRIMITIVES);
        BuildingDto.Catalog source;
        try (InputStream input = new ClassPathResource(RESOURCE).getInputStream()) {
            source = strictMapper.readValue(input, BuildingDto.Catalog.class);
        } catch (IOException exception) {
            throw new IllegalStateException("Cannot load building catalog: " + RESOURCE, exception);
        }

        if (source == null || blank(source.layoutVersion()) || source.items() == null || source.items().isEmpty()) {
            throw new IllegalStateException("Building catalog is missing its version or items");
        }

        List<BuildingDto> items = new ArrayList<>(source.items().size());
        Map<String, BuildingDto> index = new HashMap<>();
        for (BuildingDto item : source.items()) {
            validate(item);
            BuildingDto immutableItem = new BuildingDto(
                    item.id(), item.name(), item.category(), item.region(), item.scenePosition(),
                    item.description(), List.copyOf(item.images()));
            if (index.putIfAbsent(immutableItem.id(), immutableItem) != null) {
                throw new IllegalStateException("Duplicate building id: " + immutableItem.id());
            }
            items.add(immutableItem);
        }
        this.catalog = new BuildingDto.Catalog(source.layoutVersion(), List.copyOf(items));
        this.byId = Map.copyOf(index);
    }

    public BuildingDto.Catalog list() {
        return catalog;
    }

    public BuildingDto.Detail get(String id) {
        BuildingDto building = byId.get(id);
        if (building == null) {
            throw new ApiException(HttpStatus.NOT_FOUND, "BUILDING_NOT_FOUND", "建筑不存在");
        }
        return new BuildingDto.Detail(catalog.layoutVersion(), building);
    }

    private static void validate(BuildingDto item) {
        if (item == null || blank(item.id()) || blank(item.name())
                || item.category() == null || !CATEGORIES.contains(item.category())
                || item.region() == null || !REGIONS.contains(item.region())
                || item.scenePosition() == null
                || !Double.isFinite(item.scenePosition().x()) || !Double.isFinite(item.scenePosition().z())
                || item.images() == null || item.images().stream().anyMatch(image -> image == null || image.isBlank())) {
            throw new IllegalStateException("Building catalog contains an invalid item");
        }
    }

    private static boolean blank(String value) {
        return value == null || value.isBlank();
    }
}
