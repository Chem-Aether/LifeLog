package com.lifelog.elibrary.storage;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

@Component
@ConfigurationProperties(prefix = "elibrary.storage")
public class ElibraryStorageProperties {
    private String endpoint;
    private String region;
    private String bucket;
    private String accessKey;
    private String secretKey;
    private long maxFileBytes;
    public String getEndpoint(){return endpoint;} public void setEndpoint(String v){endpoint=v;}
    public String getRegion(){return region;} public void setRegion(String v){region=v;}
    public String getBucket(){return bucket;} public void setBucket(String v){bucket=v;}
    public String getAccessKey(){return accessKey;} public void setAccessKey(String v){accessKey=v;}
    public String getSecretKey(){return secretKey;} public void setSecretKey(String v){secretKey=v;}
    public long getMaxFileBytes(){return maxFileBytes;} public void setMaxFileBytes(long v){maxFileBytes=v;}
}
