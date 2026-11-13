package com.lifelog.auth.user;

import lombok.Data;
import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import java.time.OffsetDateTime;

/** 映射系统用户表的实体。 */
@Data
@TableName("app_user")
public class User {
    /** 用户 ID。 */
@TableId(value = "user_id", type = IdType.AUTO)
    private Long userId;
    /** 登录账号。 */
    private String account;
    /** 用户姓名或昵称。 */
    private String userName;
    /** 用户密码，存储时使用 BCrypt 哈希。 */
    private String password;
    /** 家庭角色：ADMIN、MEMBER 或 VISITOR。 */
    private String role;
    private Boolean enabled;
    private OffsetDateTime createTime;
    private OffsetDateTime updateTime;
}
