package com.lifelog.common.monitor;

import com.lifelog.common.config.JwtConfig;
import jakarta.servlet.http.HttpServletRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import java.util.Map;

/** 提供受内部密钥保护的服务运行指标接口。 */
@RestController
@RequiredArgsConstructor
@ConditionalOnProperty(name = "monitor.enabled", havingValue = "true", matchIfMissing = true)
public class InternalMonitorController {
    private final RuntimeMetrics metrics;
    private final JwtConfig jwtConfig;

    @GetMapping("/internal/monitor")
    public Map<String, Object> metrics(HttpServletRequest request) {
        String expected = jwtConfig.getAuth().getInternalSecret();
        if (expected == null || expected.isBlank() || !expected.equals(request.getHeader("X-Internal-Auth"))) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN);
        }
        return metrics.snapshot();
    }
}
