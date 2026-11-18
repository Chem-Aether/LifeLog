package com.lifelog.auth.monitor;

import com.auth0.jwt.exceptions.JWTVerificationException;
import com.lifelog.auth.token.JwtUtil;
import com.lifelog.auth.token.SessionService;
import com.lifelog.auth.user.User;
import com.lifelog.auth.user.UserService;
import com.lifelog.common.api.Result;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** 提供仅管理员可访问的系统监控接口。 */
@RestController
@RequestMapping("/admin/monitor")
@RequiredArgsConstructor
public class MonitorController {
    private final MonitorService monitorService;
    private final JwtUtil jwtUtil;
    private final SessionService sessionService;
    private final UserService userService;

    @GetMapping
    public ResponseEntity<Result> snapshot(@RequestHeader(value = "token", required = false) String token) {
        try {
            if (token == null || token.isBlank()) throw new RuntimeException("请先登录");
            sessionService.requireActive(token);
            User user = userService.findByAccount(jwtUtil.getAccount(token));
            if (!UserService.ADMIN.equals(user.getRole())) throw new RuntimeException("仅家庭管理员可查看系统监控");
            return ResponseEntity.ok(Result.success(monitorService.snapshot()));
        } catch (JWTVerificationException exception) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body(Result.error("登录已过期，请重新登录"));
        } catch (RuntimeException exception) {
            HttpStatus status = "请先登录".equals(exception.getMessage()) ? HttpStatus.UNAUTHORIZED : HttpStatus.FORBIDDEN;
            return ResponseEntity.status(status).body(Result.error(exception.getMessage()));
        }
    }
}
