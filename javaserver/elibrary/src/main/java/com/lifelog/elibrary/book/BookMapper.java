package com.lifelog.elibrary.book;

import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.core.RowCallbackHandler;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;
import java.util.*;

@Repository
public class BookMapper {
    private final NamedParameterJdbcTemplate jdbc;
    public BookMapper(NamedParameterJdbcTemplate jdbc) { this.jdbc = jdbc; }

    public List<Map<String,Object>> list(String keyword, String category, String status, String tag, String resourceType, int limit, int offset) {
        var p = new MapSqlParameterSource().addValue("limit",limit).addValue("offset",offset);
        StringBuilder where = new StringBuilder(" WHERE 1=1 ");
        if (keyword != null && !keyword.isBlank()) { where.append(" AND (b.title ILIKE :kw OR COALESCE(b.author,'') ILIKE :kw OR COALESCE(b.alias,'') ILIKE :kw OR COALESCE(b.isbn,'') ILIKE :kw)"); p.addValue("kw","%"+keyword.trim()+"%"); }
        if (category != null && !category.isBlank()) { where.append(" AND b.category=:category"); p.addValue("category",category); }
        if (status != null && !status.isBlank()) { where.append(" AND b.read_status=:status"); p.addValue("status",status); }
        if (tag != null && !tag.isBlank()) { where.append(" AND EXISTS (SELECT 1 FROM book_tags bt JOIN tags t USING(tag_id) WHERE bt.book_id=b.id AND t.name=:tag)"); p.addValue("tag",tag); }
        if (resourceType != null && !resourceType.isBlank()) { where.append(" AND b.resource_type=:resourceType"); p.addValue("resourceType",resourceType); }
        String sql = "SELECT " + columns("b") + " FROM books b" + where + " ORDER BY b.created_at DESC LIMIT :limit OFFSET :offset";
        List<Map<String,Object>> rows=jdbc.queryForList(sql,p);
        Map<UUID,List<String>> bookTags=findTags(rows.stream().map(row->(UUID)row.get("id")).toList());
        rows.forEach(row->row.put("tags",bookTags.getOrDefault((UUID)row.get("id"),List.of())));
        return rows;
    }
    public long count(String keyword,String category,String status,String tag,String resourceType) {
        var p=new MapSqlParameterSource(); StringBuilder where=new StringBuilder(" WHERE 1=1 ");
        if(keyword!=null&&!keyword.isBlank()){where.append(" AND (b.title ILIKE :kw OR COALESCE(b.author,'') ILIKE :kw OR COALESCE(b.alias,'') ILIKE :kw OR COALESCE(b.isbn,'') ILIKE :kw)");p.addValue("kw","%"+keyword.trim()+"%");}
        if(category!=null&&!category.isBlank()){where.append(" AND b.category=:category");p.addValue("category",category);}
        if(status!=null&&!status.isBlank()){where.append(" AND b.read_status=:status");p.addValue("status",status);}
        if(tag!=null&&!tag.isBlank()){where.append(" AND EXISTS (SELECT 1 FROM book_tags bt JOIN tags t USING(tag_id) WHERE bt.book_id=b.id AND t.name=:tag)");p.addValue("tag",tag);}
        if(resourceType!=null&&!resourceType.isBlank()){where.append(" AND b.resource_type=:resourceType");p.addValue("resourceType",resourceType);}
        Long count=jdbc.queryForObject("SELECT count(*) FROM books b"+where,p,Long.class); return count==null?0:count;
    }
    public Map<String,Object> get(UUID id) { var rows=jdbc.queryForList("SELECT " + columns("b") + " FROM books b WHERE b.id=:id",Map.of("id",id)); if(rows.isEmpty())return null;var book=rows.getFirst();book.put("tags",findTags(List.of(id)).getOrDefault(id,List.of()));return book; }
    @Transactional public UUID save(UUID id, BookRequest r) {
        var p=params(r).addValue("id",id);
        if(id==null) id=jdbc.queryForObject("INSERT INTO books(title,description,author,translator,language,alias,resource_type,category,publisher,edition,published_year,isbn,format,storage_key,cover_key,size_bytes,sha256,read_status,progress_page,progress_percent) VALUES(:title,:description,:author,:translator,:language,:alias,:resourceType,:category,:publisher,:edition,:publishedYear,:isbn,:format,:storageKey,:coverKey,:sizeBytes,:sha256,:readStatus,:progressPage,:progressPercent) ON CONFLICT (storage_key) DO UPDATE SET title=EXCLUDED.title,description=EXCLUDED.description,author=EXCLUDED.author,translator=EXCLUDED.translator,language=EXCLUDED.language,alias=EXCLUDED.alias,resource_type=EXCLUDED.resource_type,category=EXCLUDED.category,publisher=EXCLUDED.publisher,edition=EXCLUDED.edition,published_year=EXCLUDED.published_year,isbn=EXCLUDED.isbn,format=EXCLUDED.format,cover_key=EXCLUDED.cover_key,size_bytes=EXCLUDED.size_bytes,sha256=EXCLUDED.sha256,read_status=EXCLUDED.read_status,progress_page=EXCLUDED.progress_page,progress_percent=EXCLUDED.progress_percent,updated_at=CURRENT_TIMESTAMP RETURNING id",p,UUID.class);
        else jdbc.update("UPDATE books SET title=:title,description=:description,author=:author,translator=:translator,language=:language,alias=:alias,resource_type=:resourceType,category=:category,publisher=:publisher,edition=:edition,published_year=:publishedYear,isbn=:isbn,format=:format,storage_key=:storageKey,cover_key=:coverKey,size_bytes=:sizeBytes,sha256=:sha256,read_status=:readStatus,progress_page=:progressPage,progress_percent=:progressPercent,updated_at=CURRENT_TIMESTAMP WHERE id=:id",p);
        jdbc.update("DELETE FROM book_tags WHERE book_id=:id",Map.of("id",id));
        for(String name:r.tags()==null?List.<String>of():r.tags().stream().filter(Objects::nonNull).map(String::trim).filter(s->!s.isEmpty()).distinct().toList()) { jdbc.update("INSERT INTO tags(name) VALUES(:name) ON CONFLICT(name) DO NOTHING",Map.of("name",name)); jdbc.update("INSERT INTO book_tags(book_id,tag_id) SELECT :id,id FROM tags WHERE name=:name ON CONFLICT DO NOTHING",Map.of("id",id,"name",name)); }
        return id;
    }
    @Transactional public boolean delete(UUID id){return jdbc.update("DELETE FROM books WHERE id=:id",Map.of("id",id))>0;}
    public List<Map<String,Object>> tags(){return jdbc.queryForList("SELECT t.id,t.name,count(bt.book_id) AS book_count FROM tags t LEFT JOIN book_tags bt ON bt.tag_id=t.id GROUP BY t.id ORDER BY t.name",Map.of());}
    public List<String> categories(){return jdbc.queryForList("SELECT DISTINCT category FROM books WHERE category IS NOT NULL AND category<>'' ORDER BY category",Map.of(),String.class);}
    private Map<UUID,List<String>> findTags(List<UUID> ids){if(ids.isEmpty())return Map.of();Map<UUID,List<String>> result=new HashMap<>();jdbc.query("SELECT bt.book_id,t.name FROM book_tags bt JOIN tags t ON t.id=bt.tag_id WHERE bt.book_id IN (:ids) ORDER BY t.name",Map.of("ids",ids),(RowCallbackHandler)rs->result.computeIfAbsent((UUID)rs.getObject("book_id"),key->new ArrayList<>()).add(rs.getString("name")));return result;}
    private static String columns(String a){return a+".id,"+a+".title,"+a+".description,"+a+".author,"+a+".translator,"+a+".language,"+a+".alias,"+a+".resource_type AS \"resourceType\","+a+".category,"+a+".publisher,"+a+".edition,"+a+".published_year AS \"publishedYear\","+a+".isbn,"+a+".format,"+a+".storage_key AS \"storageKey\","+a+".cover_key AS \"coverKey\","+a+".size_bytes AS \"sizeBytes\","+a+".sha256,"+a+".read_status AS \"readStatus\","+a+".progress_page AS \"progressPage\","+a+".progress_percent AS \"progressPercent\","+a+".created_at AS \"createdAt\","+a+".updated_at AS \"updatedAt\"";}
    private static MapSqlParameterSource params(BookRequest r){return new MapSqlParameterSource().addValue("title",r.title().trim()).addValue("description",r.description()).addValue("author",r.author()).addValue("translator",r.translator()).addValue("language",r.language()).addValue("alias",r.alias()).addValue("resourceType",r.resourceType()).addValue("category",r.category()).addValue("publisher",r.publisher()).addValue("edition",r.edition()).addValue("publishedYear",r.publishedYear()).addValue("isbn",r.isbn()).addValue("format",r.format()).addValue("storageKey",r.storageKey()).addValue("coverKey",r.coverKey()).addValue("sizeBytes",r.sizeBytes()).addValue("sha256",r.sha256()).addValue("readStatus",r.readStatus()).addValue("progressPage",r.progressPage()).addValue("progressPercent",r.progressPercent());}
}
