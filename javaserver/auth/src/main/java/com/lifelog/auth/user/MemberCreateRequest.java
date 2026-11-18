package com.lifelog.auth.user;

import lombok.Data;

/** 管理员创建家庭成员账号的请求参数。 */
@Data
public class MemberCreateRequest {
    private String account;
    private String userName;
    private String password;
    private String role;
}
