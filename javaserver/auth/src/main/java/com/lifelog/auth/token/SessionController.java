package com.lifelog.auth.token;

import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/** 提供供业务服务调用的内部会话验证接口。 */
@RestController
@RequestMapping("/internal/session")
@RequiredArgsConstructor
public class SessionController {
    private final SessionService sessionService;

    @PostMapping(value = "/validate", produces = MediaType.TEXT_PLAIN_VALUE)
    public ResponseEntity<String> validate(@RequestHeader(value = "X-Internal-Auth", required = false) String secret,
                                           @RequestBody Map<String, String> request) {
        String token = request == null ? null : request.get("token");
        String role = sessionService.validateInternal(token, secret);
        if (role != null) return ResponseEntity.ok(role);
        return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body("");
    }
}
