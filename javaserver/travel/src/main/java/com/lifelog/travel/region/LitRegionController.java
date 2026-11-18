package com.lifelog.travel.region;

import com.lifelog.common.api.Result;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;


/** 提供地图读取行政区点亮记录的接口。 */
@RestController
@RequestMapping("/travel/lit-regions")
@Tag(name = "点亮地区管理接口", description = "")
public class LitRegionController {
    private final LitRegionService service;

    public LitRegionController(LitRegionService service) {
        this.service = service;
    }

    @GetMapping
    public Result list(@RequestParam(required = false) Integer year) {
        return Result.success(service.list(year));
    }
}
