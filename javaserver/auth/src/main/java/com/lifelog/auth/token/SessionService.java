package com.lifelog.auth.token;

import com.auth0.jwt.exceptions.JWTVerificationException;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

/** 管理可撤销登录会话及内部会话校验。 */
@Service
@RequiredArgsConstructor
public class SessionService implements ApplicationRunner {
    private final SessionMapper sessionMapper;
    private final JwtUtil jwtUtil;
    @Value("${jwt.auth.internal-secret}")
    private String internalSecret;

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        sessionMapper.revokeAll();
    }

    @Transactional
    public String create(Long userId) {
        String sessionId = UUID.randomUUID().toString();
        sessionMapper.create(sessionId, userId);
        return sessionId;
    }

    public boolean isActive(String token) {
        return activeRole(token) != null;
    }

    public String activeRole(String token) {
        if (token == null || token.isBlank()) return null;
        try {
            String sessionId = jwtUtil.getSessionId(token);
            Long userId = jwtUtil.getUserId(token);
            return sessionId == null || userId == null ? null : sessionMapper.selectActiveRole(sessionId, userId);
        } catch (JWTVerificationException | IllegalArgumentException exception) {
            return null;
        }
    }

    public void requireActive(String token) {
        if (!isActive(token)) throw new RuntimeException("登录会话已失效，请重新登录");
    }

    public void revoke(String token) {
        requireActive(token);
        sessionMapper.revoke(jwtUtil.getSessionId(token));
    }

    public void revokeOtherSessions(Long userId, String currentSessionId) {
        sessionMapper.revokeOthers(userId, currentSessionId);
    }

    public String validateInternal(String token, String suppliedSecret) {
        return internalSecret != null && internalSecret.equals(suppliedSecret) ? activeRole(token) : null;
    }
}
