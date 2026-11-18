package com.lifelog.travel.trajectory;

import lombok.Data;

/** 地图视野范围内的轨迹查询参数。 */
@Data
public class TrajectoryMapQueryDTO {
    private Double west;
    private Double south;
    private Double east;
    private Double north;
    private Double zoom;
    private Integer year;
}
