package com.lifelog.diary.weather;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.Resource;
import org.springframework.core.io.support.PathMatchingResourcePatternResolver;
import org.springframework.stereotype.Component;
import jakarta.annotation.PostConstruct;

import javax.imageio.ImageIO;
import java.awt.AlphaComposite;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.Arrays;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** 服务启动时将天气 PNG 合成为一张精灵图并缓存坐标。 */
@Component
public class DiaryWeatherSpriteCache {
    private static final Pattern ICON_FILE = Pattern.compile("(\\d+)@1x\\.png");
    private static final int COLUMNS = 8;
    private static final int PADDING = 2;

    private final DiaryWeatherCatalog catalog;
    private final ObjectMapper objectMapper;
    private volatile byte[] image;
    private volatile SpriteIndex index;

    public DiaryWeatherSpriteCache(DiaryWeatherCatalog catalog, ObjectMapper objectMapper) {
        this.catalog = catalog;
        this.objectMapper = objectMapper;
    }

    @PostConstruct
    public void refreshOnStartup() {
        try {
            refresh();
        } catch (IOException exception) {
            throw new IllegalStateException("生成天气精灵图失败", exception);
        }
    }

    public synchronized void refresh() throws IOException {
        Resource[] resources = new PathMatchingResourcePatternResolver()
                .getResources("classpath*:weather/icons/*@1x.png");
        var iconImages = Arrays.stream(resources)
                .map(this::readIcon)
                .sorted(Comparator.comparingInt(IconImage::id))
                .toList();
        if (iconImages.isEmpty()) throw new IllegalStateException("天气图标资源为空");
        var availableIds = iconImages.stream().map(IconImage::id).collect(java.util.stream.Collectors.toSet());
        if (!availableIds.containsAll(catalog.iconIds())) {
            var missing = catalog.iconIds().stream().filter(id -> !availableIds.contains(id)).toList();
            throw new IllegalStateException("天气配置引用了不存在的图标: " + missing);
        }

        int cellWidth = iconImages.stream().mapToInt(item -> item.image().getWidth()).max().orElseThrow() + PADDING;
        int cellHeight = iconImages.stream().mapToInt(item -> item.image().getHeight()).max().orElseThrow() + PADDING;
        int rows = (iconImages.size() + COLUMNS - 1) / COLUMNS;
        int width = COLUMNS * cellWidth;
        int height = rows * cellHeight;
        BufferedImage sprite = new BufferedImage(width, height, BufferedImage.TYPE_INT_ARGB);
        Graphics2D graphics = sprite.createGraphics();
        graphics.setComposite(AlphaComposite.Src);
        Map<String, SpriteRect> positions = new LinkedHashMap<>();
        for (int i = 0; i < iconImages.size(); i++) {
            IconImage item = iconImages.get(i);
            int x = (i % COLUMNS) * cellWidth + PADDING / 2;
            int y = (i / COLUMNS) * cellHeight + PADDING / 2;
            graphics.drawImage(item.image(), x, y, null);
            positions.put(String.valueOf(item.id()), new SpriteRect(
                    x, y, item.image().getWidth(), item.image().getHeight(), 1));
        }
        graphics.dispose();

        ByteArrayOutputStream output = new ByteArrayOutputStream();
        if (!ImageIO.write(sprite, "png", output)) throw new IllegalStateException("无法生成天气精灵图 PNG");
        SpriteIndex nextIndex = new SpriteIndex(width, height, positions);
        image = output.toByteArray();
        index = nextIndex;
    }

    public SpriteIndex index() {
        return index;
    }

    public byte[] image() {
        return image;
    }

    private IconImage readIcon(Resource resource) {
        Matcher matcher = ICON_FILE.matcher(resource.getFilename());
        if (!matcher.matches()) throw new IllegalStateException("天气图标文件名无效: " + resource.getFilename());
        try (var input = resource.getInputStream()) {
            BufferedImage icon = ImageIO.read(input);
            if (icon == null) throw new IllegalStateException("天气图标不是有效图片: " + resource.getFilename());
            return new IconImage(Integer.parseInt(matcher.group(1)), icon);
        } catch (IOException exception) {
            throw new IllegalStateException("读取天气图标失败: " + resource.getFilename(), exception);
        }
    }

    private record IconImage(int id, BufferedImage image) {}
    public record SpriteRect(int x, int y, int width, int height, int pixelRatio) {}
    public record SpriteIndex(int width, int height, Map<String, SpriteRect> icons) {}
}
