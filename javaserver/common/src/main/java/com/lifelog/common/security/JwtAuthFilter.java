package com.lifelog.common.security;

import com.lifelog.common.config.JwtConfig;
import com.auth0.jwt.JWT;
import com.auth0.jwt.algorithms.Algorithm;
import com.auth0.jwt.exceptions.JWTVerificationException;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.Set;

/** 在请求到达控制器前校验 JWT；公开图标配置、接口文档和预检请求不要求令牌。 */
@Component
@ConditionalOnProperty(name = "jwt.auth.enabled", havingValue = "true")
@RequiredArgsConstructor
public class JwtAuthFilter extends OncePerRequestFilter {
    private static final Set<String> KNOWN_ROLES = Set.of("ADMIN", "MEMBER", "VISITOR");
    private final JwtConfig jwtConfig;
    private final SessionAuthClient sessionAuthClient;

    /**
     * 判断请求是否属于无需 JWT 校验的 API 文档路径。
     * @param request 当前 HTTP 请求
     * @return 无需执行认证过滤时返回 {@code true}
     */
    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        String path = request.getServletPath();
        return path.equals("/travel/icons")
                || path.startsWith("/travel/icons/")
                || path.equals("/diary/weather")
                || path.startsWith("/diary/weather/")
                || path.equals("/internal/monitor")
                || path.equals("/swagger-ui.html")
                || path.startsWith("/swagger-ui/")
                || path.startsWith("/v3/api-docs");
    }

    /**
     * 校验请求头中的 JWT，通过后继续过滤链。
     * @param request 当前 HTTP 请求
     * @param response 当前 HTTP 响应
     * @param chain Servlet 过滤器链
     * @throws ServletException 过滤器处理失败时抛出
     * @throws IOException 请求或响应读写失败时抛出
     */
    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        if ("OPTIONS".equalsIgnoreCase(request.getMethod())) {
            chain.doFilter(request, response);
            return;
        }
        String token = request.getHeader("token");
        if (token == null || token.isBlank()) {
            unauthorized(response);
            return;
        }
        try {
            JWT.require(Algorithm.HMAC256(jwtConfig.getSecret())).build().verify(token);
            String role = sessionAuthClient.getRole(token);
            if (role == null) {
                unauthorized(response);
                return;
            }
            if (!KNOWN_ROLES.contains(role)) {
                response.setStatus(HttpServletResponse.SC_FORBIDDEN);
                response.setContentType("application/json;charset=UTF-8");
                response.getWriter().write("{\"msg\":\"账号角色无效，请联系管理员\"}");
                return;
            }
            if ("VISITOR".equals(role) && !isReadOnlyRequest(request)) {
                response.setStatus(HttpServletResponse.SC_FORBIDDEN);
                response.setContentType("application/json;charset=UTF-8");
                response.getWriter().write("{\"msg\":\"游客账号只有只读权限\"}");
                return;
            }
            chain.doFilter(request, response);
        } catch (JWTVerificationException exception) {
            unauthorized(response);
        } catch (IOException | IllegalArgumentException exception) {
            response.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
            response.setContentType("application/json;charset=UTF-8");
            response.getWriter().write("{\"msg\":\"认证服务暂时不可用，请稍后重试\"}");
        }
    }

    private boolean isReadOnlyRequest(HttpServletRequest request) {
        String method = request.getMethod();
        if ("GET".equalsIgnoreCase(method) || "HEAD".equalsIgnoreCase(method)
                || "OPTIONS".equalsIgnoreCase(method)) return true;
        return false;
    }

    /**
     * 写入统一的未授权 JSON 响应。
     * @param response 当前 HTTP 响应
     * @throws IOException 响应写入失败时抛出
     */
    private void unauthorized(HttpServletResponse response) throws IOException {
        response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
        response.setContentType("application/json;charset=UTF-8");
        response.getWriter().write("{\"msg\":\"请先登录或登录已过期\"}");
    }
}
