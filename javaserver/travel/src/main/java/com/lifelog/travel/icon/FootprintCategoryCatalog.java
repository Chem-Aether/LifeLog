package com.lifelog.travel.icon;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.util.List;

/** Loads the single backend-owned footprint category configuration. */
@Component
public class FootprintCategoryCatalog {
    private final List<FootprintCategory> categories;

    public FootprintCategoryCatalog(ObjectMapper objectMapper) throws IOException {
        try (var input = new ClassPathResource("icons/categories.json").getInputStream()) {
            categories = List.copyOf(objectMapper.readValue(input, new TypeReference<>() {}));
        }
        if (categories.isEmpty()) throw new IllegalStateException("No footprint categories configured");
    }

    public List<FootprintCategory> categories() {
        return categories;
    }
}
