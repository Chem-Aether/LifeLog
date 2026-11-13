package com.lifelog.travel.icon;

import com.lifelog.common.api.Result;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Arrays;

/** Provides the generated footprint icon sprite and its index. */
@RestController
@RequestMapping("/travel/icons")
@Tag(name = "足迹图标接口")
public class FootprintIconController {
    private final FootprintIconSpriteCache spriteCache;
    private final FootprintCategoryCatalog categoryCatalog;

    public FootprintIconController(FootprintIconSpriteCache spriteCache, FootprintCategoryCatalog categoryCatalog) {
        this.spriteCache = spriteCache;
        this.categoryCatalog = categoryCatalog;
    }

    @GetMapping(produces = MediaType.APPLICATION_JSON_VALUE)
    @Operation(summary = "获取足迹地点类型与图标配置")
    public Result categories() {
        return Result.success(categoryCatalog.categories());
    }

    @GetMapping(value = "/sprite.json", produces = MediaType.APPLICATION_JSON_VALUE)
    @Operation(summary = "获取足迹图标精灵图索引")
    public ResponseEntity<byte[]> spriteIndex(@RequestHeader(value = "If-None-Match", required = false) String ifNoneMatch) {
        return response(spriteCache.json(), spriteCache.jsonEtag(), MediaType.APPLICATION_JSON, ifNoneMatch);
    }

    @GetMapping(value = "/sprite.png", produces = MediaType.IMAGE_PNG_VALUE)
    @Operation(summary = "获取足迹图标精灵图")
    public ResponseEntity<byte[]> spriteImage(@RequestHeader(value = "If-None-Match", required = false) String ifNoneMatch) {
        return response(spriteCache.png(), spriteCache.pngEtag(), MediaType.IMAGE_PNG, ifNoneMatch);
    }

    private ResponseEntity<byte[]> response(byte[] content, String etag, MediaType mediaType, String ifNoneMatch) {
        if (ifNoneMatch != null && Arrays.stream(ifNoneMatch.split(","))
                .map(String::trim).anyMatch(etag::equals)) {
            return ResponseEntity.status(HttpStatus.NOT_MODIFIED).eTag(etag).cacheControl(CacheControl.noCache()).build();
        }
        return ResponseEntity.ok().contentType(mediaType).eTag(etag)
                .cacheControl(CacheControl.noCache()).body(content);
    }
}
