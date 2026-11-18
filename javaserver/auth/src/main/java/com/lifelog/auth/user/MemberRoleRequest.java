package com.lifelog.auth.user;

import lombok.Data;

/** 管理员调整家庭成员角色的请求参数。 */
@Data
public class MemberRoleRequest {
    private String role;
}
