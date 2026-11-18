package com.lifelog.common.monitor;

import com.sun.management.OperatingSystemMXBean;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.lang.management.ManagementFactory;
import java.time.Instant;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

/** 收集当前 Java 服务的请求速率、运行时长和资源指标。 */
@Component
public class RuntimeMetrics extends OncePerRequestFilter {
    private final long startedAt = System.nanoTime();
    private final AtomicLong requests = new AtomicLong();
    private final OperatingSystemMXBean os = (OperatingSystemMXBean) ManagementFactory.getOperatingSystemMXBean();
    private volatile long lastSampleAt = System.nanoTime();
    private volatile long lastSampleRequests;
    private volatile double requestsPerSecond;

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        return "/internal/monitor".equals(request.getServletPath());
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        requests.incrementAndGet();
        chain.doFilter(request, response);
    }

    public synchronized Map<String, Object> snapshot() {
        long now = System.nanoTime();
        long count = requests.get();
        double elapsed = (now - lastSampleAt) / 1_000_000_000.0;
        if (elapsed >= 1) {
            requestsPerSecond = (count - lastSampleRequests) / elapsed;
            lastSampleAt = now;
            lastSampleRequests = count;
        }
        Runtime runtime = Runtime.getRuntime();
        double cpu = os.getProcessCpuLoad();
        return Map.of(
                "status", "UP",
                "cpuPercent", cpu < 0 ? 0 : Math.round(cpu * 1000.0) / 10.0,
                "memoryBytes", runtime.totalMemory() - runtime.freeMemory(),
                "memoryLimitBytes", runtime.maxMemory(),
                "memoryKind", "JVM_HEAP",
                "requestsPerSecond", Math.round(requestsPerSecond * 100.0) / 100.0,
                "requestCount", count,
                "uptimeSeconds", (now - startedAt) / 1_000_000_000L,
                "checkedAt", Instant.now().toString()
        );
    }
}
