package com.virtualcampus.controller;

import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.virtualcampus.dto.ApiResponse;
import com.virtualcampus.dto.BuildingDto;
import com.virtualcampus.service.BuildingCatalogService;

@RestController
@RequestMapping(value = "/api/buildings", produces = MediaType.APPLICATION_JSON_VALUE)
public class BuildingController {

    private final BuildingCatalogService catalog;

    public BuildingController(BuildingCatalogService catalog) {
        this.catalog = catalog;
    }

    @GetMapping
    public ApiResponse<BuildingDto.Catalog> list() {
        return ApiResponse.ok("成功", catalog.list());
    }

    @GetMapping("/{id}")
    public ApiResponse<BuildingDto.Detail> detail(@PathVariable String id) {
        return ApiResponse.ok("成功", catalog.get(id));
    }
}
