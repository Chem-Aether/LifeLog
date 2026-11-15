package com.lifelog.auth.monitor;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;

@Data
@Component
@ConfigurationProperties(prefix = "monitor")
public class MonitorProperties {
    private List<Service> services = new ArrayList<>();
    private List<String> databases = new ArrayList<>();

    @Data
    public static class Service {
        private boolean enabled = true;
        private String id;
        private String name;
        private String url;
    }
}
