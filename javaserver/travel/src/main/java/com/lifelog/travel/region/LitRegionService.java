package com.lifelog.travel.region;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** 管理足迹打卡和轨迹途经产生的行政区点亮记录。 */
@Service
public class LitRegionService {
    private final LitRegionMapper mapper;
    private final ObjectMapper objectMapper;

    public LitRegionService(LitRegionMapper mapper, ObjectMapper objectMapper) {
        this.mapper = mapper;
        this.objectMapper = objectMapper;
    }

    public List<LitRegion> list(Integer year) {
        return mapper.selectAll(year);
    }

    @Transactional
    public void markVisited(Long footprintId, List<Map<String, Object>> path, LocalDate visitDate) {
        mapper.deleteByFootprintId(footprintId);
        List<Map<String, Object>> normalized = normalize(path);
        if (normalized.isEmpty()) return;
        mapper.insertVisited(footprintId, toJson(normalized), visitDate);
    }

    @Transactional
    public void replaceTransit(Long trajectoryId, List<List<Map<String, Object>>> paths) {
        if (trajectoryId == null || trajectoryId < 1 || paths == null || paths.size() > 5000) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "轨迹途经地区数据无效");
        }
        mapper.deleteByTrajectoryId(trajectoryId);
        Map<String, List<Map<String, Object>>> uniquePaths = new LinkedHashMap<>();
        for (List<Map<String, Object>> path : paths) {
            List<Map<String, Object>> normalized = normalize(path);
            if (!normalized.isEmpty()) uniquePaths.putIfAbsent(leafId(normalized), normalized);
        }
        for (List<Map<String, Object>> path : uniquePaths.values()) {
            mapper.insertTransit(trajectoryId, toJson(path));
        }
    }

    private List<Map<String, Object>> normalize(List<Map<String, Object>> path) {
        if (path == null || path.isEmpty()) return List.of();
        int leafIndex = -1;
        for (int index = path.size() - 1; index >= 0; index--) {
            Map<String, Object> node = path.get(index);
            if (node != null && node.get("id") != null && !"0".equals(String.valueOf(node.get("level")))) {
                leafIndex = index;
                break;
            }
        }
        if (leafIndex < 0) return List.of();
        List<Map<String, Object>> result = new ArrayList<>(path.subList(0, leafIndex + 1));
        return result.stream().allMatch(node -> node != null && node.get("id") != null) ? result : List.of();
    }

    private String leafId(List<Map<String, Object>> path) {
        return String.valueOf(path.get(path.size() - 1).get("id"));
    }

    private String toJson(List<Map<String, Object>> path) {
        try {
            return objectMapper.writeValueAsString(path);
        } catch (JsonProcessingException exception) {
            throw new IllegalArgumentException("行政区路径无法序列化", exception);
        }
    }
}
