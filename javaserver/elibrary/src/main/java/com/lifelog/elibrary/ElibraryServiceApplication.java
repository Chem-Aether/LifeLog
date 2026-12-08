package com.lifelog.elibrary;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication(scanBasePackages = {"com.lifelog.elibrary", "com.lifelog.common"})
public class ElibraryServiceApplication {
    public static void main(String[] args) { SpringApplication.run(ElibraryServiceApplication.class, args); }
}
