package com.lifelog.travel.config;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.apache.ibatis.type.BaseTypeHandler;
import org.apache.ibatis.type.JdbcType;
import org.postgresql.util.PGobject;

import java.io.IOException;
import java.sql.CallableStatement;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.List;
import java.util.Map;

/** Converts cached administrative paths between Java and PostgreSQL JSONB. */
public class JsonbRegionPathTypeHandler extends BaseTypeHandler<List<Map<String, Object>>> {
    private static final ObjectMapper OBJECT_MAPPER = new ObjectMapper();
    private static final TypeReference<List<Map<String, Object>>> TYPE = new TypeReference<>() {};

    @Override
    public void setNonNullParameter(PreparedStatement ps, int index, List<Map<String, Object>> value,
                                    JdbcType jdbcType) throws SQLException {
        try {
            PGobject jsonb = new PGobject();
            jsonb.setType("jsonb");
            jsonb.setValue(OBJECT_MAPPER.writeValueAsString(value));
            ps.setObject(index, jsonb);
        } catch (JsonProcessingException exception) {
            throw new SQLException("行政区路径无法序列化", exception);
        }
    }

    @Override
    public List<Map<String, Object>> getNullableResult(ResultSet rs, String columnName) throws SQLException {
        return parse(rs.getString(columnName));
    }

    @Override
    public List<Map<String, Object>> getNullableResult(ResultSet rs, int columnIndex) throws SQLException {
        return parse(rs.getString(columnIndex));
    }

    @Override
    public List<Map<String, Object>> getNullableResult(CallableStatement cs, int columnIndex) throws SQLException {
        return parse(cs.getString(columnIndex));
    }

    private static List<Map<String, Object>> parse(String json) throws SQLException {
        if (json == null) return List.of();
        try {
            return OBJECT_MAPPER.readValue(json, TYPE);
        } catch (IOException exception) {
            throw new SQLException("行政区路径 JSONB 数据无效", exception);
        }
    }
}
