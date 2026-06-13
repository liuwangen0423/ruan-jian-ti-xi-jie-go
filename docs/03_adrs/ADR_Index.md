# ADR Index：架构决策记录索引

| ADR 编号 | 标题 | 状态 | 关联 QAS | 关联容器/组件 | 最后更新 |
|---|---|---|---|---|---|
| ADR-001 | IoT 接入协议与 Broker 部署策略 | Accepted | QAS-001, QAS-002, QAS-003 | Device Gateway, MQTT Broker | 2026-06-08 |
| ADR-002 | Edge 与云端职责划分 | Accepted | QAS-003, QAS-004 | Device Gateway, JSONL Outbox | 2026-06-08 |
| ADR-003 | 时序数据存储选型 | Accepted | QAS-002 | TimescaleDB, telemetry_readings | 2026-06-08 |
| ADR-004 | Device Shadow 实现策略 | Accepted | QAS-007, QAS-008 | Inventory Shadow Service | 2026-06-08 |
| ADR-005 | 事件驱动告警流水线 | Accepted | QAS-002, QAS-005 | Alert Service, MQTT Broker | 2026-06-08 |
| ADR-006 | 设备安全接入与双向认证 | Accepted | QAS-006 | Device Auth Validator, Broker ACL | 2026-06-08 |
| ADR-007 | OTA 批量升级策略 | Accepted | QAS-007 | Desired State Controller, OTA Command Publisher | 2026-06-08 |

## 覆盖关系

课程题目二要求的 5 个必须覆盖决策点均已覆盖：

1. IoT 接入协议选型与 Broker 部署策略：ADR-001。
2. Edge 与云端职责划分：ADR-002。
3. 时序数据存储选型：ADR-003。
4. Device Shadow 模式实现策略：ADR-004。
5. 事件驱动告警流水线设计：ADR-005。

另外补充安全与 OTA：ADR-006、ADR-007，以覆盖题目核心质量挑战中的安全性和可维护性。
