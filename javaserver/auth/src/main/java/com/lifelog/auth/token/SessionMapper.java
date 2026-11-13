package com.lifelog.auth.token;

import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Mapper;

@Mapper
public interface SessionMapper {
    @Insert("INSERT INTO auth_session (session_id, user_id) VALUES (#{sessionId}, #{userId})")
    int create(@Param("sessionId") String sessionId, @Param("userId") Long userId);

    @Select("SELECT u.role FROM auth_session s JOIN app_user u ON u.user_id = s.user_id " +
            "WHERE s.session_id = #{sessionId} AND s.user_id = #{userId} AND u.enabled = TRUE")
    String selectActiveRole(@Param("sessionId") String sessionId, @Param("userId") Long userId);

    @Delete("DELETE FROM auth_session WHERE session_id = #{sessionId}")
    int revoke(String sessionId);

    @Delete("DELETE FROM auth_session WHERE user_id = #{userId} AND session_id <> #{currentSessionId}")
    int revokeOthers(@Param("userId") Long userId, @Param("currentSessionId") String currentSessionId);

    @Delete("DELETE FROM auth_session")
    int revokeAll();
}
