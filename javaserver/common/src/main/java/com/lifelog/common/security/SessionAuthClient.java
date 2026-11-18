package com.lifelog.common.security;

import com.lifelog.common.config.JwtConfig;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.URI;
import java.nio.charset.StandardCharsets;

/** 通过认证服务校验会话，并取得当前用户角色。 */
@Component
@RequiredArgsConstructor
public class SessionAuthClient {
    private final JwtConfig jwtConfig;

    public String getRole(String token) throws IOException {
        JwtConfig.Auth auth = jwtConfig.getAuth();
        if (auth.getSessionUrl() == null || auth.getInternalSecret() == null) {
            throw new IOException("会话验证配置缺失");
        }
        HttpURLConnection connection = (HttpURLConnection) URI.create(auth.getSessionUrl()).toURL().openConnection();
        connection.setRequestMethod("POST");
        connection.setConnectTimeout(1500);
        connection.setReadTimeout(1500);
        connection.setDoOutput(true);
        connection.setRequestProperty("Content-Type", "application/json");
        connection.setRequestProperty("Accept", "text/plain");
        connection.setRequestProperty("X-Internal-Auth", auth.getInternalSecret());
        byte[] body = ("{\"token\":\"" + token + "\"}").getBytes(StandardCharsets.UTF_8);
        try {
            try (var output = connection.getOutputStream()) {
                output.write(body);
            }
            int status = connection.getResponseCode();
            if (status == HttpURLConnection.HTTP_UNAUTHORIZED) return null;
            if (status != HttpURLConnection.HTTP_OK) throw new IOException("会话验证服务返回 HTTP " + status);
            return new String(connection.getInputStream().readAllBytes(), StandardCharsets.UTF_8).trim();
        } finally {
            connection.disconnect();
        }
    }
}
