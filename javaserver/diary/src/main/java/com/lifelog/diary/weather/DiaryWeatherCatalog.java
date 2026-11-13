package com.lifelog.diary.weather;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.io.InputStream;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

/** 从服务端资源读取天气选项，供接口和写入校验共用。 */
@Component
public class DiaryWeatherCatalog {
    private final List<DiaryWeatherOption> options;
    private final Set<Integer> codes;

    public DiaryWeatherCatalog(ObjectMapper objectMapper) throws IOException {
        try (InputStream input = getClass().getResourceAsStream("/weather/weather-options.json")) {
            if (input == null) throw new IllegalStateException("缺少天气配置 resources/weather/weather-options.json");
            options = List.copyOf(objectMapper.readValue(input, new TypeReference<>() {}));
        }
        codes = options.stream().map(DiaryWeatherOption::code).collect(Collectors.toUnmodifiableSet());
    }

    public List<DiaryWeatherOption> options() {
        return options;
    }

    public boolean containsCode(int code) {
        return codes.contains(code);
    }

    public Set<Integer> iconIds() {
        return options.stream().map(DiaryWeatherOption::icon).collect(Collectors.toUnmodifiableSet());
    }
}
