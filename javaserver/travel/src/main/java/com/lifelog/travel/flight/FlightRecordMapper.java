package com.lifelog.travel.flight;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.lifelog.travel.config.JsonbStopoversTypeHandler;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Result;
import org.apache.ibatis.annotations.Results;
import org.apache.ibatis.annotations.ResultMap;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

import java.util.List;

/** 提供航班记录的 MyBatis-Plus 数据访问操作。 */
@Mapper
public interface FlightRecordMapper extends BaseMapper<FlightRecord> {
    @Results(id = "FlightRecordResultMap", value = {
            @Result(property = "stopovers", column = "stopovers", typeHandler = JsonbStopoversTypeHandler.class)
    })
    @Select({"<script>",
            "SELECT flight_id, flight_no, airline, aircraft_type, aircraft_registration,",
            "departure_icao, departure_iata, departure_airport_name, ST_X(departure_location) AS \"departureLongitude\", ST_Y(departure_location) AS \"departureLatitude\",",
            "departure_terminal, boarding_method, departure_time,",
            "arrival_icao, arrival_iata, arrival_airport_name, ST_X(arrival_location) AS \"arrivalLongitude\", ST_Y(arrival_location) AS \"arrivalLatitude\",",
            "arrival_terminal, deboarding_method, arrival_time, stopovers,",
            "seat_no, cabin_class, distance_km, note FROM flight_record",
            "<where>",
            "<if test='dto.flightNo != null and dto.flightNo != \"\"'>AND flight_no LIKE CONCAT('%', #{dto.flightNo}, '%')</if>",
            "<if test='dto.departureIcao != null and dto.departureIcao != \"\"'>AND departure_icao LIKE CONCAT('%', #{dto.departureIcao}, '%')</if>",
            "<if test='dto.arrivalIcao != null and dto.arrivalIcao != \"\"'>AND arrival_icao LIKE CONCAT('%', #{dto.arrivalIcao}, '%')</if>",
            "<if test='dto.departureTimeStart != null'>AND departure_time &gt;= #{dto.departureTimeStart}</if>",
            "<if test='dto.departureTimeEnd != null'>AND departure_time &lt;= #{dto.departureTimeEnd}</if>",
            "</where>", "ORDER BY departure_time DESC, flight_id DESC", "</script>"})
    Page<FlightRecord> selectPageWithLocation(Page<FlightRecord> page, @Param("dto") FlightRecordQueryDTO dto);

    @ResultMap("FlightRecordResultMap")
    @Select("SELECT flight_id, flight_no, airline, aircraft_type, aircraft_registration, " +
            "departure_icao, departure_iata, departure_airport_name, ST_X(departure_location) AS \"departureLongitude\", ST_Y(departure_location) AS \"departureLatitude\", " +
            "departure_terminal, boarding_method, departure_time, " +
            "arrival_icao, arrival_iata, arrival_airport_name, ST_X(arrival_location) AS \"arrivalLongitude\", ST_Y(arrival_location) AS \"arrivalLatitude\", " +
            "arrival_terminal, deboarding_method, arrival_time, stopovers, " +
            "seat_no, cabin_class, distance_km, note FROM flight_record WHERE flight_id = #{id}")
    FlightRecord selectRecordById(@Param("id") Long id);

    @ResultMap("FlightRecordResultMap")
    @Select({"<script>",
            "SELECT flight_id, flight_no, airline, aircraft_type, aircraft_registration,",
            "departure_icao, departure_iata, departure_airport_name, ST_X(departure_location) AS \"departureLongitude\", ST_Y(departure_location) AS \"departureLatitude\",",
            "departure_terminal, boarding_method, departure_time,",
            "arrival_icao, arrival_iata, arrival_airport_name, ST_X(arrival_location) AS \"arrivalLongitude\", ST_Y(arrival_location) AS \"arrivalLatitude\",",
            "arrival_terminal, deboarding_method, arrival_time, stopovers,",
            "seat_no, cabin_class, distance_km, note FROM flight_record",
            "<if test='year != null'>WHERE departure_time &gt;= make_date(#{year},1,1) AND departure_time &lt; make_date(#{year}+1,1,1)</if>",
            "ORDER BY departure_time DESC, flight_id DESC", "</script>"})
    List<FlightRecord> selectRecords(@Param("year") Integer year);

    @Update("UPDATE flight_record SET departure_location = CASE WHEN #{departureLongitude} IS NULL OR #{departureLatitude} IS NULL THEN NULL ELSE ST_SetSRID(ST_MakePoint(#{departureLongitude}, #{departureLatitude}), 4326) END, " +
            "arrival_location = CASE WHEN #{arrivalLongitude} IS NULL OR #{arrivalLatitude} IS NULL THEN NULL ELSE ST_SetSRID(ST_MakePoint(#{arrivalLongitude}, #{arrivalLatitude}), 4326) END WHERE flight_id = #{id}")
    int updateAirportLocations(@Param("id") Long id,
                               @Param("departureLongitude") java.math.BigDecimal departureLongitude,
                               @Param("departureLatitude") java.math.BigDecimal departureLatitude,
                               @Param("arrivalLongitude") java.math.BigDecimal arrivalLongitude,
                               @Param("arrivalLatitude") java.math.BigDecimal arrivalLatitude);
}
