package com.lifelog.travel.footprint;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.lifelog.travel.config.JsonbRegionPathTypeHandler;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Result;
import org.apache.ibatis.annotations.ResultMap;
import org.apache.ibatis.annotations.Results;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.SelectProvider;
import org.apache.ibatis.annotations.Update;
import java.util.List;
import java.util.Map;

/** 定义足迹记录及其地理坐标的数据库操作。 */
@Mapper
public interface FootSpotMapper extends BaseMapper<FootSpot> {
    /** 根据 ID 查询足迹并读取经纬度及 JSON 数据。 */
    @Results(id = "FootSpotResultMap", value = {
            @Result(property = "regionPath", column = "region_path", typeHandler = JsonbRegionPathTypeHandler.class)
    })
    @Select("SELECT footprint_id, place_name, visit_type, visit_date, region_id, region_path, location_type, note, media_urls::text AS \"mediaUrlsJson\", " +
            "ST_X(location) AS longitude, ST_Y(location) AS latitude FROM footprint WHERE footprint_id = #{id}")
    FootSpot selectRecordById(@Param("id") Long id);

    /** 更新足迹的 PostGIS 点位。 */
    @Update("UPDATE footprint SET location = CASE WHEN #{longitude} IS NULL OR #{latitude} IS NULL THEN NULL " +
            "ELSE ST_SetSRID(ST_MakePoint(#{longitude}, #{latitude}), 4326) END WHERE footprint_id = #{id}")
    int updateLocation(@Param("id") Long id, @Param("longitude") java.math.BigDecimal longitude,
                       @Param("latitude") java.math.BigDecimal latitude);

    /** 导出场景查询足迹记录，可按到访年份筛选。 */
    @ResultMap("FootSpotResultMap")
    @Select({"<script>", "SELECT footprint_id, place_name, visit_type, visit_date, region_id, region_path, location_type, note, media_urls::text AS \"mediaUrlsJson\",",
            "ST_X(location) AS longitude, ST_Y(location) AS latitude FROM footprint",
            "<if test='year != null'>WHERE visit_date &gt;= make_date(#{year},1,1) AND visit_date &lt; make_date(#{year}+1,1,1)</if>",
            "ORDER BY visit_date DESC NULLS LAST", "</script>"})
    List<FootSpot> selectRecords(@Param("year") Integer year);

    /** 分页查询足迹记录。 */
    @ResultMap("FootSpotResultMap")
    @SelectProvider(type = Sql.class, method = "selectPage")
    List<FootSpot> selectPage(@Param("visitType") String visitType, @Param("locationType") String locationType,
                              @Param("keyword") String keyword,
                              @Param("year") Integer year,
                              @Param("regionKeyword") String regionKeyword,
                              @Param("sortBy") String sortBy, @Param("sortOrder") String sortOrder,
                              @Param("limit") int limit, @Param("offset") long offset);

    /** 不分页查询足迹记录，用于行政区筛选等场景。 */
    @ResultMap("FootSpotResultMap")
    @SelectProvider(type = Sql.class, method = "searchRecords")
    List<FootSpot> searchRecords(@Param("visitType") String visitType, @Param("locationType") String locationType,
                                 @Param("keyword") String keyword,
                                 @Param("year") Integer year,
                                 @Param("regionKeyword") String regionKeyword,
                                 @Param("sortBy") String sortBy, @Param("sortOrder") String sortOrder);

    /** 统计符合条件的足迹记录数。 */
    @SelectProvider(type = Sql.class, method = "countRecords")
    long countRecords(@Param("visitType") String visitType, @Param("locationType") String locationType,
                      @Param("keyword") String keyword,
                      @Param("regionKeyword") String regionKeyword,
                      @Param("year") Integer year);

    final class Sql {
        /** 根据筛选参数构造足迹查询条件。 */
        private static StringBuilder where(Map<String, Object> params) {
            StringBuilder sql = new StringBuilder(" FROM footprint WHERE 1=1");
            if (params.get("visitType") != null) sql.append(" AND visit_type=#{visitType}");
            if (params.get("locationType") != null) sql.append(" AND location_type=#{locationType}");
            if (params.get("keyword") != null) sql.append(" AND place_name ILIKE #{keyword}");
            if (params.get("regionKeyword") != null) {
                sql.append(" AND EXISTS (SELECT 1 FROM jsonb_array_elements(region_path) AS path_node(value) WHERE path_node.value->>'name' ILIKE #{regionKeyword})");
            }
            if (params.get("year") != null) sql.append(" AND visit_date >= make_date(#{year},1,1) AND visit_date < make_date(#{year}+1,1,1)");
            return sql;
        }

        private static String selectColumns() {
            return "SELECT footprint_id, place_name, visit_type, visit_date, region_id, region_path, location_type, note, media_urls::text AS \"mediaUrlsJson\", ST_X(location) AS longitude, ST_Y(location) AS latitude";
        }

        /** 生成分页足迹查询 SQL。 */
        public static String selectPage(Map<String, Object> params) {
            String sort = sortColumn(params.get("sortBy"));
            String order = "asc".equals(params.get("sortOrder")) ? "ASC" : "DESC";
            StringBuilder sql = new StringBuilder(selectColumns()).append(where(params));
            return sql.append(" ORDER BY ").append(sort).append(' ').append(order)
                    .append(" NULLS LAST, footprint_id DESC LIMIT #{limit} OFFSET #{offset}").toString();
        }

        /** 生成不分页足迹查询 SQL。 */
        public static String searchRecords(Map<String, Object> params) {
            String sort = sortColumn(params.get("sortBy"));
            String order = "asc".equals(params.get("sortOrder")) ? "ASC" : "DESC";
            StringBuilder sql = new StringBuilder(selectColumns()).append(where(params));
            return sql.append(" ORDER BY ").append(sort).append(' ').append(order)
                    .append(" NULLS LAST, footprint_id DESC").toString();
        }

        /** 生成足迹数量统计 SQL。 */
        public static String countRecords(Map<String, Object> params) {
            return new StringBuilder("SELECT count(*)").append(where(params)).toString();
        }

        /** 将排序字段映射为允许使用的数据库列名。 */
        private static String sortColumn(Object value) {
            return switch (String.valueOf(value)) {
                case "placeName" -> "place_name";
                case "visitType" -> "visit_type";
                case "locationType" -> "location_type";
                default -> "visit_date";
            };
        }
    }
}
