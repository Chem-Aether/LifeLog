package com.lifelog.auth.monitor;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.core.type.TypeReference;
import com.lifelog.common.config.JwtConfig;
import com.lifelog.common.monitor.RuntimeMetrics;
import com.lifelog.common.storage.MediaStorageProperties;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import software.amazon.awssdk.auth.credentials.AwsBasicCredentials;
import software.amazon.awssdk.auth.credentials.StaticCredentialsProvider;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.model.ListObjectsV2Request;

import java.net.HttpURLConnection;
import java.net.URI;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;

/** 汇总各服务、数据库和媒体存储的运行状态与资源用量。 */
@Service
@RequiredArgsConstructor
public class MonitorService {
    private final MonitorProperties properties;
    private final RuntimeMetrics runtimeMetrics;
    private final JwtConfig jwtConfig;
    private final ObjectMapper objectMapper;
    private final JdbcTemplate jdbcTemplate;
    private final ObjectProvider<MediaStorageProperties> mediaProperties;
    private final AtomicReference<Map<String, Object>> mediaUsage = new AtomicReference<>(Map.of("name", "媒体文件", "status", "PENDING", "modules", List.of()));
    private final AtomicBoolean mediaScanRunning = new AtomicBoolean();
    private volatile long mediaScannedAt;

    public Map<String, Object> snapshot() {
        List<CompletableFuture<Map<String, Object>>> checks = properties.getServices().stream().filter(MonitorProperties.Service::isEnabled)
                .map(service -> CompletableFuture.supplyAsync(() -> check(service)))
                .toList();
        List<Map<String, Object>> services = new ArrayList<>();
        services.add(serviceRow("auth", "认证服务", "UP", 0, runtimeMetrics.snapshot()));
        properties.getServices().stream().filter(service -> !service.isEnabled()).forEach(service ->
                services.add(serviceRow(service.getId(), service.getName(), "DISABLED", 0, Map.of())));
        checks.forEach(check -> {
            try { services.add(check.join()); }
            catch (RuntimeException ignored) { }
        });
        return Map.of(
                "checkedAt", Instant.now().toString(),
                "services", services,
                "databases", databaseSizes(),
                "media", mediaSize()
        );
    }

    private Map<String, Object> check(MonitorProperties.Service service) {
        long started = System.nanoTime();
        try {
            HttpURLConnection connection = (HttpURLConnection) URI.create(service.getUrl()).toURL().openConnection();
            connection.setRequestMethod("GET");
            connection.setConnectTimeout(700);
            connection.setReadTimeout(900);
            connection.setRequestProperty("X-Internal-Auth", jwtConfig.getAuth().getInternalSecret());
            try {
                int status = connection.getResponseCode();
                if (status != 200) return serviceRow(service.getId(), service.getName(), "DOWN", elapsed(started), Map.of());
                Map<String, Object> metrics = objectMapper.readValue(connection.getInputStream(), new TypeReference<>() {});
                return serviceRow(service.getId(), service.getName(), "UP", elapsed(started), metrics);
            } finally { connection.disconnect(); }
        } catch (Exception exception) {
            return serviceRow(service.getId(), service.getName(), "DOWN", elapsed(started), Map.of());
        }
    }

    private Map<String, Object> serviceRow(String id, String name, String status, long latency, Map<String, Object> metrics) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("id", id);
        row.put("name", name);
        row.put("status", status);
        row.put("responseTimeMs", latency);
        row.putAll(metrics);
        return row;
    }

    private List<Map<String, Object>> databaseSizes() {
        List<String> databases = properties.getDatabases();
        if (databases.isEmpty()) return List.of();
        try {
            String placeholders = String.join(",", Collections.nCopies(databases.size(), "?"));
            return jdbcTemplate.query("SELECT datname, pg_database_size(datname) AS size_bytes FROM pg_database WHERE datname IN (" + placeholders + ") ORDER BY datname",
                    (rs, row) -> Map.<String, Object>of("name", rs.getString("datname"), "sizeBytes", rs.getLong("size_bytes")), databases.toArray());
        } catch (Exception exception) {
            return List.of(Map.of("name", "PostgreSQL", "status", "UNAVAILABLE"));
        }
    }

    private Map<String, Object> mediaSize() {
        MediaStorageProperties config = mediaProperties.getIfAvailable();
        if (config == null || config.getEndpoint() == null || config.getBucket() == null
                || config.getAccessKey() == null || config.getSecretKey() == null) {
            return Map.of("name", "媒体文件", "status", "NOT_CONFIGURED");
        }
        if (System.currentTimeMillis() - mediaScannedAt > 300_000 && mediaScanRunning.compareAndSet(false, true)) {
            CompletableFuture.runAsync(() -> scanMedia(config));
        }
        return mediaUsage.get();
    }

    private void scanMedia(MediaStorageProperties config) {
        try (S3Client client = S3Client.builder()
                .endpointOverride(URI.create(config.getEndpoint()))
                .region(Region.of(config.getRegion() == null ? "us-east-1" : config.getRegion()))
                .credentialsProvider(StaticCredentialsProvider.create(AwsBasicCredentials.create(config.getAccessKey(), config.getSecretKey())))
                .forcePathStyle(true)
                .build()) {
            Map<String, String> moduleNames = Map.of("travel", "旅行", "diary", "日记", "bill", "账单", "shared", "共享");
            Map<String, Long> moduleBytes = new LinkedHashMap<>();
            moduleNames.keySet().forEach(id -> moduleBytes.put(id, 0L));
            String token = null;
            do {
                var requestBuilder = ListObjectsV2Request.builder().bucket(config.getBucket());
                if (token != null) requestBuilder.continuationToken(token);
                var request = requestBuilder.build();
                var response = client.listObjectsV2(request);
                response.contents().forEach(item -> {
                    String key = item.key();
                    String prefix = key == null || !key.contains("/") ? "other" : key.substring(0, key.indexOf('/'));
                    moduleBytes.merge(prefix, item.size() == null ? 0L : item.size(), Long::sum);
                });
                token = response.nextContinuationToken();
            } while (token != null);
            List<Map<String, Object>> modules = new ArrayList<>();
            moduleBytes.forEach((id, bytes) -> modules.add(Map.of(
                    "id", id,
                    "name", moduleNames.getOrDefault(id, "其他"),
                    "sizeBytes", bytes)));
            long totalBytes = moduleBytes.values().stream().mapToLong(Long::longValue).sum();
            mediaUsage.set(Map.of("name", "媒体文件", "status", "UP", "sizeBytes", totalBytes, "modules", modules));
        } catch (Exception exception) {
            mediaUsage.set(Map.of("name", "媒体文件", "status", "UNAVAILABLE", "modules", List.of()));
        } finally {
            mediaScannedAt = System.currentTimeMillis();
            mediaScanRunning.set(false);
        }
    }

    private long elapsed(long started) { return (System.nanoTime() - started) / 1_000_000; }
}
