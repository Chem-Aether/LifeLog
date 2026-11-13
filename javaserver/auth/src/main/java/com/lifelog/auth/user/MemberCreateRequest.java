package com.lifelog.auth.user;

import lombok.Data;

@Data
public class MemberCreateRequest {
    private String account;
    private String userName;
    private String password;
    private String role;
}
