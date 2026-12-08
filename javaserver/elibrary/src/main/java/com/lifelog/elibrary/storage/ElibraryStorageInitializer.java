package com.lifelog.elibrary.storage;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;

@Component
public class ElibraryStorageInitializer {
    private static final Logger log=LoggerFactory.getLogger(ElibraryStorageInitializer.class);
    private final ElibraryStorageService storage;
    public ElibraryStorageInitializer(ElibraryStorageService storage){this.storage=storage;}
    @EventListener(ApplicationReadyEvent.class)
    public void createBookBucket(){try{storage.prepareBucket();log.info("SeaweedFS 图书存储 bucket 已就绪");}catch(RuntimeException e){log.warn("SeaweedFS 图书存储尚未连接，首次上传时会再次尝试创建 bucket",e);}}
}
