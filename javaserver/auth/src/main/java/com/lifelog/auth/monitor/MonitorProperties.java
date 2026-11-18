package com.lifelog.auth.monitor;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;

/** 绑定监控服务地址、启用状态及数据库清单。 */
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
