# 认证服务

认证服务独立处理用户注册、登录、验证码和 JWT 签发。用户凭据只存放在 PostgreSQL `auth` 的 `app_user` 表中；账单、旅行等业务表不需要保存 `user_id`。

## 运行

- 默认端口：`8081`
- 启动类：`com.lifelog.auth.AuthServiceApplication`
- 数据库：PostgreSQL `auth`
- 主要配置：`src/main/resources/application.yml`

常用环境变量：`AUTH_DB_URL`、`AUTH_DB_USERNAME`、`AUTH_DB_PASSWORD`、`JWT_SECRET`、`AUTH_INTERNAL_SECRET`、`AUTH_SESSION_URL`。生产环境必须设置足够强且稳定的 `JWT_SECRET`，并让认证、账单、旅行和日记服务使用相同值；更换密钥会使既有令牌失效。`AUTH_INTERNAL_SECRET` 用于业务服务向认证服务检查会话，也必须在这些 Java 服务间保持一致。`AUTH_SESSION_URL` 配置在账单、旅行和日记服务中，默认指向本机认证服务。

## 接口与职责

注册仅用于首次初始化，系统已有账号后会关闭注册入口。管理员可在账户中心创建、停用成员并调整角色；家庭成员共享旅行、日记和账单数据，业务表无需增加用户 ID。角色分为管理员、成员和游客：管理员可管理成员，成员可读写共享数据，游客只读。

访问令牌不设置过期时间，认证数据库中的 `auth_session` 用于支持主动注销和停用成员。修改密码会撤销该账号的其他设备会话，当前设备继续保持登录。认证服务每次启动都会清空活动会话，因此重启认证服务后所有设备都需要重新登录。业务服务每个受保护请求都会向认证服务检查会话；认证服务不可用时业务接口会失败关闭并返回 503。

数据库脚本 `database/init.sql` 仅在数据库不存在时创建数据库，不会删除或重置已有数据；表结构由服务启动时通过 Spring SQL 初始化加载。首次初始化和数据保留注意事项见[开发指南](../../docs/开发文档.md)。
