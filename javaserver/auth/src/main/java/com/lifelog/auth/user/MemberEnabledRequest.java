package com.lifelog.auth.user;

import lombok.Data;

/** 管理员启用或停用家庭成员的请求参数。 */
@Data
public class MemberEnabledRequest {
    private Boolean enabled;
}
