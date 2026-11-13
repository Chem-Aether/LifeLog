package com.lifelog.common.config;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

/** 绑定 JWT 密钥和令牌有效期配置。 */
@Component
@ConfigurationProperties(prefix = "jwt")
@Data
public class JwtConfig {
    private String secret;
    private Auth auth = new Auth();

    @Data
    public static class Auth {
        private String sessionUrl;
        private String internalSecret;
    }
}
