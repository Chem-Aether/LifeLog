package com.lifelog.travel.train;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/** 提供列车行程和关联线路的查询。 */
@Mapper
public interface TrainRecordMapper extends BaseMapper<TrainRecord> {
    @Select({"<script>",
            "SELECT tr.train_id AS \"trainId\", tr.trajectory_id AS \"trajectoryId\", tr.train_no AS \"trainNo\", tr.train_type AS \"trainType\", tr.train_model AS \"trainModel\",",
            "tr.start_station_name AS \"startStationName\", tr.departure_time AS \"departureTime\",",
            "tr.end_station_name AS \"endStationName\", tr.arrival_time AS \"arrivalTime\",",
            "tr.origin_station_name AS \"originStationName\", tr.terminal_station_name AS \"terminalStationName\",",
            "tr.carriage_no AS \"carriageNo\", tr.seat_no AS \"seatNo\", tr.seat_type AS \"seatType\", tr.mileage_km AS \"mileageKm\",",
            "ST_AsGeoJSON(route.route_geometry) AS \"routeGeoJson\", tr.note FROM train_record tr",
            "JOIN trajectory route ON route.trajectory_id = tr.trajectory_id",
            "<where>",
            "<if test='dto.trainNo != null and dto.trainNo != \"\"'>AND tr.train_no LIKE CONCAT('%', #{dto.trainNo}, '%')</if>",
            "<if test='dto.startStationName != null and dto.startStationName != \"\"'>AND tr.start_station_name LIKE CONCAT('%', #{dto.startStationName}, '%')</if>",
            "<if test='dto.endStationName != null and dto.endStationName != \"\"'>AND tr.end_station_name LIKE CONCAT('%', #{dto.endStationName}, '%')</if>",
            "<if test='dto.departureTimeStart != null'>AND tr.departure_time &gt;= #{dto.departureTimeStart}</if>",
            "<if test='dto.departureTimeEnd != null'>AND tr.departure_time &lt;= #{dto.departureTimeEnd}</if>",
            "</where>", "ORDER BY tr.departure_time DESC, tr.train_id DESC", "</script>"})
    Page<TrainRecord> selectPageWithRoute(Page<TrainRecord> page, @Param("dto") TrainRecordQueryDTO dto);

    @Select("SELECT tr.train_id AS \"trainId\", tr.trajectory_id AS \"trajectoryId\", tr.train_no AS \"trainNo\", tr.train_type AS \"trainType\", tr.train_model AS \"trainModel\", " +
            "tr.start_station_name AS \"startStationName\", tr.departure_time AS \"departureTime\", tr.end_station_name AS \"endStationName\", tr.arrival_time AS \"arrivalTime\", " +
            "tr.origin_station_name AS \"originStationName\", tr.terminal_station_name AS \"terminalStationName\", tr.carriage_no AS \"carriageNo\", tr.seat_no AS \"seatNo\", tr.seat_type AS \"seatType\", tr.mileage_km AS \"mileageKm\", " +
            "ST_AsGeoJSON(route.route_geometry) AS \"routeGeoJson\", tr.note FROM train_record tr JOIN trajectory route ON route.trajectory_id = tr.trajectory_id WHERE tr.train_id = #{id}")
    TrainRecord selectRecordById(@Param("id") Long id);

    @Select({"<script>",
            "SELECT tr.train_id AS \"trainId\", tr.trajectory_id AS \"trajectoryId\", tr.train_no AS \"trainNo\", tr.train_type AS \"trainType\", tr.train_model AS \"trainModel\",",
            "tr.start_station_name AS \"startStationName\", tr.departure_time AS \"departureTime\", tr.end_station_name AS \"endStationName\", tr.arrival_time AS \"arrivalTime\",",
            "tr.origin_station_name AS \"originStationName\", tr.terminal_station_name AS \"terminalStationName\", tr.carriage_no AS \"carriageNo\", tr.seat_no AS \"seatNo\", tr.seat_type AS \"seatType\", tr.mileage_km AS \"mileageKm\",",
            "ST_AsGeoJSON(route.route_geometry) AS \"routeGeoJson\", tr.note FROM train_record tr",
            "JOIN trajectory route ON route.trajectory_id = tr.trajectory_id",
            "<if test='year != null'>WHERE tr.departure_time &gt;= make_date(#{year},1,1) AND tr.departure_time &lt; make_date(#{year}+1,1,1)</if>",
            "ORDER BY tr.departure_time DESC, tr.train_id DESC", "</script>"})
    List<TrainRecord> selectRecords(@Param("year") Integer year);
}
