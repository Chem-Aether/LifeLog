package com.lifelog.elibrary.book;

import com.lifelog.common.api.Result;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;
import java.util.*;
import com.lifelog.elibrary.storage.ElibraryStorageService;

@Service
public class BookService {
    private static final Set<String> TYPES=Set.of("book","exercise","lecture");
    private static final Set<String> STATUSES=Set.of("unread","reading","completed","paused");
    private final BookMapper mapper;
    private final ElibraryStorageService storage;
    public BookService(BookMapper mapper,ElibraryStorageService storage){this.mapper=mapper;this.storage=storage;}
    public Map<String,Object> list(String keyword,String category,String status,String tag,String resourceType,int page,int size){if(page<1||page>100_000||size<1||size>100)throw bad("分页参数无效");return Map.of("items",mapper.list(keyword,category,status,tag,resourceType,size,(page-1)*size),"total",mapper.count(keyword,category,status,tag,resourceType),"page",page,"size",size);}
    public Map<String,Object> get(UUID id){var book=mapper.get(id);if(book==null)throw new ResponseStatusException(HttpStatus.NOT_FOUND,"图书不存在");return book;}
    public Map<String,Object> save(UUID id,BookRequest r){validate(r);Map<String,Object> previous=id==null?null:mapper.get(id);if(id!=null&&previous==null)throw new ResponseStatusException(HttpStatus.NOT_FOUND,"图书不存在");String oldKey=previous==null?null:(String)previous.get("storageKey");String oldCover=previous==null?null:(String)previous.get("coverKey");UUID saved=mapper.save(id,r);if(oldKey!=null&&!oldKey.equals(r.storageKey()))storage.delete(oldKey);if(oldCover!=null&&!oldCover.equals(r.coverKey()))storage.delete(oldCover);return get(saved);}
    public void delete(UUID id){Map<String,Object> book=mapper.get(id);if(book==null)throw new ResponseStatusException(HttpStatus.NOT_FOUND,"图书不存在");mapper.delete(id);storage.delete((String)book.get("storageKey"));storage.delete((String)book.get("coverKey"));}
    public List<Map<String,Object>> tags(){return mapper.tags();}
    public List<String> categories(){return mapper.categories();}
    private static void validate(BookRequest r){if(r==null||r.title()==null||r.title().isBlank())throw bad("书名不能为空");if(r.storageKey()==null||r.storageKey().isBlank())throw bad("文件存储标识不能为空");if(r.resourceType()==null||!TYPES.contains(r.resourceType()))throw bad("资料类型无效");if(r.readStatus()==null||!STATUSES.contains(r.readStatus()))throw bad("阅读状态无效");if(r.sizeBytes()==null||r.sizeBytes()<0)throw bad("文件大小无效");if(r.progressPage()!=null&&r.progressPage()<0)throw bad("阅读页码不能小于零");if(r.progressPercent()!=null&&(r.progressPercent().signum()<0||r.progressPercent().doubleValue()>100))throw bad("阅读百分比必须在 0 到 100 之间");}
    private static ResponseStatusException bad(String message){return new ResponseStatusException(HttpStatus.BAD_REQUEST,message);}
}
