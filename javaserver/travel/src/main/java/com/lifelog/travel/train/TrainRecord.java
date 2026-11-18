package com.lifelog.travel.train;

import com.baomidou.mybatisplus.annotation.*;
import lombok.Data;

import java.time.LocalDateTime;
import java.util.List;

/** 映射铁路车票业务信息及其关联轨迹。 */
@Data
@TableName(value = "train_record", autoResultMap = true)
public class TrainRecord {
    /** 行程 ID。 */
@TableId(value = "train_id", type = IdType.AUTO)
    private Long trainId;
    private Long trajectoryId;
    /** 车次号。 */
    private String trainNo;
    /** 铁路类型，例如高速铁路或普速铁路。 */
    private String trainType;
    /** 列车型号。 */
    private String trainModel;
    /** 乘车记录中的出发站名称。 */
    private String startStationName;
    /** 发车时间。 */
    private LocalDateTime departureTime;
    /** 乘车记录中的到达站名称。 */
    private String endStationName;
    /** 到达时间。 */
    private LocalDateTime arrivalTime;
    /** 列车始发站名称。 */
    private String originStationName;
    /** 列车终到站名称。 */
    private String terminalStationName;
    /** 车厢号。 */
    private String carriageNo;
    /** 座位号。 */
    private String seatNo;
    /** 席别。 */
    private String seatType;
    /** 行程里程，单位为千米。 */
    private java.math.BigDecimal mileageKm;
    /** 按顺序排列的经停站名称和坐标。 */
    @TableField(exist = false)
    private List<TrainWaypoint> waypoints;
    /** 关联轨迹的 GeoJSON 几何，仅用于接口传输。 */
    @TableField(exist = false)
    private String routeGeoJson;
    @TableField(exist = false)
    private List<List<java.util.Map<String, Object>>> regionPaths;
    /** 行程备注。 */
    private String note;
}
