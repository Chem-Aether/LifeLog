package com.lifelog.elibrary.book;

import java.math.BigDecimal;
import java.util.List;

public record BookRequest(String title, String description, String author, String translator,
        String language, String alias, String resourceType, String category, List<String> tags,
        String publisher, String edition, Short publishedYear, String isbn, String format, String storageKey, String coverKey,
        Long sizeBytes, String sha256, String readStatus, Integer progressPage,
        BigDecimal progressPercent) {}
