package com.lifelog.elibrary.storage;

import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;
import software.amazon.awssdk.auth.credentials.AwsBasicCredentials;
import software.amazon.awssdk.auth.credentials.StaticCredentialsProvider;
import software.amazon.awssdk.core.exception.SdkException;
import software.amazon.awssdk.core.sync.RequestBody;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.S3Configuration;
import software.amazon.awssdk.services.s3.model.CreateBucketRequest;
import software.amazon.awssdk.services.s3.model.DeleteObjectRequest;
import software.amazon.awssdk.services.s3.model.GetObjectRequest;
import software.amazon.awssdk.services.s3.model.HeadBucketRequest;
import software.amazon.awssdk.services.s3.model.PutObjectRequest;
import software.amazon.awssdk.services.s3.model.S3Exception;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Duration;
import java.time.YearMonth;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.HexFormat;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

@Service
public class ElibraryStorageService {
    private static final Set<String> ALLOWED=Set.of("pdf","epub","mobi","azw","azw3","djvu","djv","fb2","txt","doc","docx","odt","ppt","pptx");
    private static final Map<String,String> IMAGE_TYPES=Map.of("jpg","image/jpeg","jpeg","image/jpeg","png","image/png","webp","image/webp","gif","image/gif");
    private static final DateTimeFormatter MONTH=DateTimeFormatter.ofPattern("yyyy/MM");
    private final ElibraryStorageProperties properties;
    private final S3Client s3;
    private volatile boolean bucketPrepared;
    public ElibraryStorageService(ElibraryStorageProperties properties){this.properties=properties;this.s3=S3Client.builder().endpointOverride(java.net.URI.create(properties.getEndpoint())).region(Region.of(properties.getRegion())).credentialsProvider(StaticCredentialsProvider.create(AwsBasicCredentials.create(properties.getAccessKey(),properties.getSecretKey()))).forcePathStyle(true).serviceConfiguration(S3Configuration.builder().chunkedEncodingEnabled(false).build()).build();}

    public void prepareBucket(){ensureBucket();}

    public Map<String,Object> upload(MultipartFile file){
        if(file==null||file.isEmpty())throw bad(HttpStatus.BAD_REQUEST,"请选择一个图书文件");
        if(file.getSize()>properties.getMaxFileBytes())throw bad(HttpStatus.PAYLOAD_TOO_LARGE,"文件超过允许大小");
        String original=file.getOriginalFilename(); if(!StringUtils.hasText(original))throw bad(HttpStatus.BAD_REQUEST,"文件名无效");
        String safeName=original.replace('\\','/'); safeName=safeName.substring(safeName.lastIndexOf('/')+1);
        int dot=safeName.lastIndexOf('.'); if(dot<1||dot==safeName.length()-1)throw bad(HttpStatus.UNSUPPORTED_MEDIA_TYPE,"文件扩展名无效");
        String format=safeName.substring(dot+1).toLowerCase(Locale.ROOT); if(!ALLOWED.contains(format))throw bad(HttpStatus.UNSUPPORTED_MEDIA_TYPE,"暂不支持该文件格式");
        String key=YearMonth.now(ZoneOffset.UTC).format(MONTH)+"/"+UUID.randomUUID()+"."+format;
        String contentType=contentType(format); String checksum=sha256(file);
        try{ensureBucket();s3.putObject(PutObjectRequest.builder().bucket(properties.getBucket()).key(key).contentType(contentType).overrideConfiguration(c->c.apiCallTimeout(Duration.ofMinutes(30))).build(),RequestBody.fromContentProvider(()->{try{return file.getInputStream();}catch(IOException e){throw new UncheckedIOException(e);}},file.getSize(),contentType));}
        catch(UncheckedIOException|SdkException e){throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,"上传图书文件到 SeaweedFS 失败",e);}
        return Map.of("storageKey",key,"format",format,"sizeBytes",file.getSize(),"sha256",checksum);
    }
    public Map<String,Object> uploadCover(MultipartFile file){
        if(file==null||file.isEmpty())throw bad(HttpStatus.BAD_REQUEST,"请选择封面图片");
        if(file.getSize()>20L*1024*1024)throw bad(HttpStatus.PAYLOAD_TOO_LARGE,"封面图片不能超过 20 MB");
        String name=file.getOriginalFilename();if(!StringUtils.hasText(name))throw bad(HttpStatus.BAD_REQUEST,"封面文件名无效");
        int dot=name.lastIndexOf('.');if(dot<0||dot==name.length()-1)throw bad(HttpStatus.UNSUPPORTED_MEDIA_TYPE,"封面图片格式无效");
        String ext=name.substring(dot+1).toLowerCase(Locale.ROOT),type=IMAGE_TYPES.get(ext);if(type==null)throw bad(HttpStatus.UNSUPPORTED_MEDIA_TYPE,"封面仅支持 JPG、PNG、WEBP 或 GIF");
        try(var in=file.getInputStream()){byte[] signature=in.readNBytes(12);boolean valid=switch(type){case "image/jpeg"->signature.length>=3&&(signature[0]&255)==0xff&&(signature[1]&255)==0xd8&&(signature[2]&255)==0xff;case "image/png"->signature.length>=8&&signature[0]==(byte)0x89&&signature[1]==0x50&&signature[2]==0x4e&&signature[3]==0x47;case "image/gif"->signature.length>=6&&new String(signature,0,6,java.nio.charset.StandardCharsets.US_ASCII).startsWith("GIF8");case "image/webp"->signature.length>=12&&new String(signature,0,4,java.nio.charset.StandardCharsets.US_ASCII).equals("RIFF")&&new String(signature,8,4,java.nio.charset.StandardCharsets.US_ASCII).equals("WEBP");default->false;};if(!valid)throw bad(HttpStatus.UNSUPPORTED_MEDIA_TYPE,"文件内容不是有效的封面图片");}catch(IOException e){throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"读取封面图片失败",e);}
        String key="covers/"+YearMonth.now(ZoneOffset.UTC).format(MONTH)+"/"+UUID.randomUUID()+"."+ext;
        try{ensureBucket();s3.putObject(PutObjectRequest.builder().bucket(properties.getBucket()).key(key).contentType(type).build(),RequestBody.fromContentProvider(()->{try{return file.getInputStream();}catch(IOException e){throw new UncheckedIOException(e);}},file.getSize(),type));}catch(UncheckedIOException|SdkException e){throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,"上传封面到 SeaweedFS 失败",e);}
        return Map.of("coverKey",key);
    }
    public static String imageContentType(String key){int dot=key.lastIndexOf('.');return dot<0?"application/octet-stream":IMAGE_TYPES.getOrDefault(key.substring(dot+1).toLowerCase(Locale.ROOT),"application/octet-stream");}
    public software.amazon.awssdk.core.ResponseInputStream<software.amazon.awssdk.services.s3.model.GetObjectResponse> download(String key){validateKey(key);try{ensureBucket();return s3.getObject(GetObjectRequest.builder().bucket(properties.getBucket()).key(key).build());}catch(S3Exception e){if(e.statusCode()==404)throw new ResponseStatusException(HttpStatus.NOT_FOUND,"存储中的图书文件不存在");throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,"读取 SeaweedFS 图书文件失败",e);}}
    public void delete(String key){if(!StringUtils.hasText(key))return;validateKey(key);try{ensureBucket();s3.deleteObject(DeleteObjectRequest.builder().bucket(properties.getBucket()).key(key).build());}catch(S3Exception e){throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,"删除 SeaweedFS 图书文件失败",e);}}
    private synchronized void ensureBucket(){if(bucketPrepared)return;try{s3.headBucket(HeadBucketRequest.builder().bucket(properties.getBucket()).build());}catch(S3Exception e){if(e.statusCode()!=404&&e.statusCode()!=301)throw e;s3.createBucket(CreateBucketRequest.builder().bucket(properties.getBucket()).build());}bucketPrepared=true;}
    private static String sha256(MultipartFile file){try{MessageDigest digest=MessageDigest.getInstance("SHA-256");try(var in=file.getInputStream()){byte[] b=new byte[1024*128];int n;while((n=in.read(b))!=-1)digest.update(b,0,n);}return HexFormat.of().formatHex(digest.digest());}catch(IOException e){throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"读取图书文件失败",e);}catch(NoSuchAlgorithmException e){throw new IllegalStateException(e);}}
    private static String contentType(String ext){return switch(ext){case "pdf"->"application/pdf";case "epub"->"application/epub+zip";case "mobi","azw","azw3"->"application/octet-stream";case "djvu","djv"->"image/vnd.djvu";case "txt"->"text/plain; charset=UTF-8";case "doc"->"application/msword";case "docx"->"application/vnd.openxmlformats-officedocument.wordprocessingml.document";case "odt"->"application/vnd.oasis.opendocument.text";case "ppt"->"application/vnd.ms-powerpoint";case "pptx"->"application/vnd.openxmlformats-officedocument.presentationml.presentation";default->"application/octet-stream";};}
    private void validateKey(String key){if(!StringUtils.hasText(key)||key.startsWith("/")||key.contains("..")||key.contains("\\")||key.contains("://"))throw bad(HttpStatus.BAD_REQUEST,"图书文件标识无效");}
    private static ResponseStatusException bad(HttpStatus status,String message){return new ResponseStatusException(status,message);}
}
