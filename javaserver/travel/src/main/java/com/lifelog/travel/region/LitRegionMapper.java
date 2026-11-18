package com.lifelog.travel.region;

import com.lifelog.travel.config.JsonbRegionPathTypeHandler;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Result;
import org.apache.ibatis.annotations.Results;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/** 提供行政区点亮记录的查询、写入和来源清理操作。 */
@Mapper
public interface LitRegionMapper {
    @Results(id = "LitRegionResult", value = {
            @Result(property = "id", column = "id", id = true),
            @Result(property = "path", column = "path", typeHandler = JsonbRegionPathTypeHandler.class)
    })
    @Select({"<script>", "SELECT id, path, trajectory_id AS \"trajectoryId\", footprint_id AS \"footprintId\", type, \"time\" FROM lit_region",
            "<if test='year != null'>WHERE record_year = #{year}</if>",
            "ORDER BY \"time\", id", "</script>"})
    List<LitRegion> selectAll(@Param("year") Integer year);

    @Delete("DELETE FROM lit_region WHERE footprint_id = #{footprintId}")
    int deleteByFootprintId(@Param("footprintId") Long footprintId);

    @Insert("INSERT INTO lit_region (footprint_id, path, \"time\") " +
            "SELECT #{footprintId}, CAST(#{pathJson} AS jsonb), COALESCE(#{visitTime}::date::timestamp AT TIME ZONE 'Asia/Shanghai', created_at) " +
            "FROM footprint WHERE footprint_id = #{footprintId} AND CAST(#{pathJson} AS jsonb) <> '[]'::jsonb " +
            "ON CONFLICT DO NOTHING")
    int insertVisited(@Param("footprintId") Long footprintId, @Param("pathJson") String pathJson,
                      @Param("visitTime") java.time.LocalDate visitTime);

    @Delete("DELETE FROM lit_region WHERE trajectory_id = #{trajectoryId}")
    int deleteByTrajectoryId(@Param("trajectoryId") Long trajectoryId);

    @Insert("INSERT INTO lit_region (trajectory_id, path, \"time\") " +
            "SELECT #{trajectoryId}, CAST(#{pathJson} AS jsonb), started_at FROM trajectory " +
            "WHERE trajectory_id = #{trajectoryId} " +
            "ON CONFLICT DO NOTHING")
    int insertTransit(@Param("trajectoryId") Long trajectoryId, @Param("pathJson") String pathJson);

}
