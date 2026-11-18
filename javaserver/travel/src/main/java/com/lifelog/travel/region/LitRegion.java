package com.lifelog.travel.region;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import com.lifelog.travel.config.JsonbRegionPathTypeHandler;
import lombok.Data;
import org.apache.ibatis.type.JdbcType;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;

/** 映射行政区点亮记录及其来源、路径和发生时间。 */
@Data
@TableName(value = "lit_region", autoResultMap = true)
public class LitRegion {
    @TableId(type = IdType.AUTO)
    private Long id;
    @TableField(value = "path", typeHandler = JsonbRegionPathTypeHandler.class, jdbcType = JdbcType.OTHER)
    private List<Map<String, Object>> path;
    private Long trajectoryId;
    private Long footprintId;
    private String type;
    @TableField("\"time\"")
    private OffsetDateTime time;
}
