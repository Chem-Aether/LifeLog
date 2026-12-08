package com.lifelog.elibrary.book;

import com.lifelog.common.api.Result;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.servlet.mvc.method.annotation.StreamingResponseBody;
import com.lifelog.elibrary.storage.ElibraryStorageService;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

@RestController
@RequestMapping("/elibrary")
public class BookController {
    private final BookService service;
    private final ElibraryStorageService storage;
    public BookController(BookService service,ElibraryStorageService storage){this.service=service;this.storage=storage;}
    @PostMapping(value="/files",consumes=MediaType.MULTIPART_FORM_DATA_VALUE) public Result upload(@RequestParam("file") MultipartFile file){return Result.success("图书文件已上传",storage.upload(file));}
    @PostMapping(value="/covers",consumes=MediaType.MULTIPART_FORM_DATA_VALUE) public Result uploadCover(@RequestParam("file") MultipartFile file){return Result.success("封面图片已上传",storage.uploadCover(file));}
    @GetMapping("/books") public Result list(@RequestParam(required=false)String keyword,@RequestParam(required=false)String category,@RequestParam(required=false)String status,@RequestParam(required=false)String tag,@RequestParam(required=false)String resourceType,@RequestParam(defaultValue="1")int page,@RequestParam(defaultValue="12")int size){return Result.success(service.list(keyword,category,status,tag,resourceType,page,size));}
    @GetMapping("/books/{id}") public Result get(@PathVariable UUID id){return Result.success(service.get(id));}
    @GetMapping("/books/{id}/file") public ResponseEntity<StreamingResponseBody> download(@PathVariable UUID id){var book=service.get(id);String key=String.valueOf(book.get("storageKey"));var input=storage.download(key);String format=String.valueOf(book.get("format"));String filename=String.valueOf(book.get("title"));if(!filename.toLowerCase(java.util.Locale.ROOT).endsWith("."+format.toLowerCase(java.util.Locale.ROOT)))filename+="."+format;MediaType contentType="pdf".equalsIgnoreCase(format)?MediaType.APPLICATION_PDF:MediaType.APPLICATION_OCTET_STREAM;StreamingResponseBody body=output->{try(input){input.transferTo(output);}};return ResponseEntity.ok().contentType(contentType).header(HttpHeaders.CONTENT_DISPOSITION,org.springframework.http.ContentDisposition.attachment().filename(filename,StandardCharsets.UTF_8).build().toString()).body(body);}
    @GetMapping("/books/{id}/cover") public ResponseEntity<StreamingResponseBody> cover(@PathVariable UUID id){var book=service.get(id);Object value=book.get("coverKey");if(value==null||String.valueOf(value).isBlank())return ResponseEntity.notFound().build();String key=String.valueOf(value);var input=storage.download(key);StreamingResponseBody body=output->{try(input){input.transferTo(output);}};return ResponseEntity.ok().contentType(MediaType.parseMediaType(ElibraryStorageService.imageContentType(key))).header(HttpHeaders.CACHE_CONTROL,"private, max-age=300").body(body);}
    @PostMapping("/books") public Result create(@RequestBody BookRequest request){return Result.success("图书已创建",service.save(null,request));}
    @PutMapping("/books/{id}") public Result update(@PathVariable UUID id,@RequestBody BookRequest request){return Result.success("图书已更新",service.save(id,request));}
    @DeleteMapping("/books/{id}") public Result delete(@PathVariable UUID id){service.delete(id);return Result.success("图书已删除");}
    @GetMapping("/tags") public Result tags(){return Result.success(service.tags());}
    @GetMapping("/categories") public Result categories(){return Result.success(service.categories());}
}
