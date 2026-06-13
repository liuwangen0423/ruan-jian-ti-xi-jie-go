# Breaking Change Log：破坏性变更日志

## 1. 版本策略

| 对象 | 当前版本 | 策略 |
|---|---|---|
| REST API | OpenAPI 3.0.3 | 非破坏性字段可直接增加；删除字段、改类型、改语义必须升版本 |
| MQTT Topic | `*.v1` | 破坏性变更使用 `*.v2` topic，与 v1 并行运行迁移窗口 |
| JSON Schema | Draft 2020-12 | v1 只新增 optional 字段；required 字段变化必须升版本 |
| Device Shadow | `reported/desired/version` | 新状态键可选；删除或改语义必须记录迁移 |

## 2. 变更分级

| 等级 | 定义 | 示例 | 处理方式 |
|---|---|---|---|
| Non-breaking | 不影响旧消费者 | 新增 optional 字段 `batteryLevel` | 直接发布，更新 Schema |
| Potentially breaking | 可能影响部分消费者 | 枚举新增值 | 提前通知，消费者默认忽略未知值 |
| Breaking | 旧消费者无法解析或语义变化 | 删除 `sequence`、修改 `weight` 单位 | 新建 v2 topic/API，保留迁移窗口 |

## 3. 当前破坏性变更记录

| 日期 | 变更 ID | 对象 | 变更内容 | 影响 | 迁移策略 | 状态 |
|---|---|---|---|---|---|---|
| 2026-06-08 | BC-000 | 初始版本 | 创建 v1 API 和事件契约 | 无 | 无 | Accepted |

## 4. 未来可能的变更

| 变更 | 是否破坏性 | 建议处理 |
|---|---|---|
| 遥测事件新增 `batteryLevel` | 否 | 加 optional 字段 |
| 遥测事件新增 `vibration` | 否 | 加 optional 字段，并更新规则服务 |
| `weight` 单位从 kg 改为 g | 是 | 新建 telemetry-normalized.v2 |
| `deviceId` 格式改为 URN | 是 | v1/v2 并行，提供映射表 |
| Alert severity 新增 `info` | 潜在 | 消费者默认忽略未知枚举 |

## 5. 迁移原则

- 任何破坏性变更必须先有 ADR 或变更记录。
- v1 和 v2 至少并行一个迁移窗口。
- 生产消费者必须支持未知 optional 字段。
- 下游系统迁移完成前不得删除旧 topic。
- 变更必须更新 `QA_Traceability.md` 和 `View_Consistency_Check.md`。
