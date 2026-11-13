package com.lifelog.travel.icon;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.apache.batik.transcoder.TranscoderInput;
import org.apache.batik.transcoder.TranscoderOutput;
import org.apache.batik.transcoder.image.PNGTranscoder;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.io.Resource;
import org.springframework.core.io.support.PathMatchingResourcePatternResolver;
import org.springframework.stereotype.Component;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.awt.Graphics2D;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;

/** Loads individual SVG assets and refreshes the MapLibre sprite once at service startup. */
@Component
public class FootprintIconSpriteCache implements ApplicationRunner {
    private static final int ICON_SIZE = 96;
    private static final int ICON_PADDING = 4;
    private static final int CELL_SIZE = ICON_SIZE + ICON_PADDING * 2;
    private static final int COLUMN_COUNT = 8;

    private final ObjectMapper objectMapper;
    private final FootprintCategoryCatalog categoryCatalog;
    private volatile byte[] json;
    private volatile byte[] png;
    private volatile String jsonEtag;
    private volatile String pngEtag;

    public FootprintIconSpriteCache(ObjectMapper objectMapper, FootprintCategoryCatalog categoryCatalog) {
        this.objectMapper = objectMapper;
        this.categoryCatalog = categoryCatalog;
    }

    @Override
    public void run(ApplicationArguments args) throws Exception {
        refresh();
    }

    public byte[] json() {
        return json;
    }

    public byte[] png() {
        return png;
    }

    public String jsonEtag() {
        return jsonEtag;
    }

    public String pngEtag() {
        return pngEtag;
    }

    private void refresh() throws IOException, JsonProcessingException {
        Resource[] resources = new PathMatchingResourcePatternResolver().getResources("classpath*:icons/*.svg");
        Map<String, Resource> resourcesByKey = new LinkedHashMap<>();
        for (Resource resource : resources) {
            String filename = resource.getFilename();
            resourcesByKey.put(filename.substring(0, filename.lastIndexOf('.')), resource);
        }
        Map<String, Resource> configuredIcons = new LinkedHashMap<>();
        for (FootprintCategory category : categoryCatalog.categories()) {
            Resource icon = resourcesByKey.get(category.icon());
            if (icon == null) throw new IllegalStateException("Missing SVG for footprint category icon: " + category.icon());
            configuredIcons.putIfAbsent(category.icon(), icon);
        }

        int rows = (configuredIcons.size() + COLUMN_COUNT - 1) / COLUMN_COUNT;
        BufferedImage sprite = new BufferedImage(COLUMN_COUNT * CELL_SIZE, rows * CELL_SIZE, BufferedImage.TYPE_INT_ARGB);
        Graphics2D graphics = sprite.createGraphics();
        Map<String, Object> metadata = new LinkedHashMap<>();

        try {
            int index = 0;
            for (Map.Entry<String, Resource> entry : configuredIcons.entrySet()) {
                String key = entry.getKey();
                int x = (index % COLUMN_COUNT) * CELL_SIZE + ICON_PADDING;
                int y = (index / COLUMN_COUNT) * CELL_SIZE + ICON_PADDING;
                BufferedImage icon = rasterize(entry.getValue());
                graphics.drawImage(icon, x, y, ICON_SIZE, ICON_SIZE, null);
                metadata.put(key, Map.of("x", x, "y", y, "width", ICON_SIZE, "height", ICON_SIZE, "pixelRatio", 2));
                index++;
            }
        } finally {
            graphics.dispose();
        }

        ByteArrayOutputStream pngOutput = new ByteArrayOutputStream();
        ImageIO.write(sprite, "png", pngOutput);
        byte[] nextPng = pngOutput.toByteArray();
        byte[] nextJson = objectMapper.writeValueAsBytes(metadata);
        this.png = nextPng;
        this.json = nextJson;
        this.pngEtag = etag(nextPng);
        this.jsonEtag = etag(nextJson);
    }

    private BufferedImage rasterize(Resource resource) throws IOException {
        try (var input = resource.getInputStream(); var output = new ByteArrayOutputStream()) {
            PNGTranscoder transcoder = new PNGTranscoder();
            transcoder.addTranscodingHint(PNGTranscoder.KEY_WIDTH, (float) ICON_SIZE);
            transcoder.addTranscodingHint(PNGTranscoder.KEY_HEIGHT, (float) ICON_SIZE);
            transcoder.transcode(new TranscoderInput(input), new TranscoderOutput(output));
            BufferedImage image = ImageIO.read(new ByteArrayInputStream(output.toByteArray()));
            if (image == null) throw new IOException("Unable to rasterize icon: " + resource.getFilename());
            return image;
        } catch (org.apache.batik.transcoder.TranscoderException exception) {
            throw new IOException("Unable to rasterize icon: " + resource.getFilename(), exception);
        }
    }

    private String etag(byte[] content) {
        try {
            byte[] digest = java.security.MessageDigest.getInstance("SHA-256").digest(content);
            return "\"" + java.util.HexFormat.of().formatHex(digest) + "\"";
        } catch (java.security.NoSuchAlgorithmException exception) {
            throw new IllegalStateException(exception);
        }
    }
}
