package com.lifelog.travel.trajectory;

import com.lifelog.common.api.Result;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.*;

import java.util.List;

/** 提供 GPS 轨迹的管理和地图查询接口。 */
@RestController
@RequestMapping("/travel/trajectories")
@Tag(name = "轨迹管理接口")
public class TrajectoryController {
    @Autowired
    private TrajectoryService service;

    @GetMapping
    @Operation(summary = "分页查询轨迹记录")
    public Result list(@ModelAttribute TrajectoryQueryDTO query) {
        return Result.success(service.findPage(query));
    }

    @GetMapping("/map")
    @Operation(summary = "按坐标范围查询轨迹记录")
    public Result map(@ModelAttribute TrajectoryMapQueryDTO query) {
        return Result.success(service.findMapRoutes(query));
    }

    @GetMapping("/{id}")
    @Operation(summary = "查询单条轨迹")
    public Result get(@PathVariable Long id) { return Result.success(service.findById(id)); }

    @PostMapping
    @Operation(summary = "新增轨迹")
    public Result add(@RequestBody Trajectory trajectory) { return Result.success(service.save(trajectory)); }

    @PutMapping("/{id}")
    @Operation(summary = "修改轨迹")
    public Result update(@PathVariable Long id, @RequestBody Trajectory trajectory) { return Result.success(service.update(id, trajectory)); }

    @DeleteMapping("/{id}")
    @Operation(summary = "删除轨迹")
    public Result delete(@PathVariable Long id) { service.delete(id); return Result.success(); }

    @DeleteMapping("/batch")
    @Operation(summary = "批量删除轨迹")
    public Result deleteBatch(@RequestBody List<Long> ids) { return Result.success(service.deleteBatch(ids)); }
}
