# Component View：组件视图

## 1. Device Gateway Service 组件图

```mermaid
flowchart LR
    API[REST Controller]
    Auth[Device Auth Validator]
    Validator[Telemetry/RFID Schema Validator]
    Repo[Timescale Repository]
    Publisher[MQTT Publisher]
    Outbox[JSONL Outbox]
    Flusher[Outbox Flusher]

    API --> Auth
    Auth --> Validator
    Validator --> Repo
    Validator --> Publisher
    Publisher -->|失败| Outbox
    Flusher --> Outbox
    Flusher --> Publisher
```

| 组件 | 职责 | 接口/依赖 |
|---|---|---|
| REST Controller | 暴露 `/v1/telemetry`、`/v1/rfid-scans` | FastAPI |
| Device Auth Validator | 校验 `X-Device-Id` 和 `X-Device-Signature` | `libs/common/security.py` |
| Schema Validator | 使用 Pydantic 校验遥测/RFID 数据 | Pydantic model |
| Timescale Repository | 写入 `telemetry_readings` | `libs/common/db.py` |
| MQTT Publisher | 发布标准化事件 | `libs/common/mqtt_bus.py` |
| JSONL Outbox | Broker 不可用时本地缓存 | `libs/common/outbox.py` |
| Outbox Flusher | 定时补发积压事件 | 后台任务 |

## 2. Inventory Shadow Service 组件图

```mermaid
flowchart LR
    Sub[MQTT Subscriber]
    Projector[Inventory Projector]
    Shadow[Device Shadow Manager]
    Desired[Desired State Controller]
    Ota[OTA Command Publisher]
    Query[REST Query Controller]

    Sub --> Projector
    Sub --> Shadow
    Query --> Projector
    Query --> Shadow
    Desired --> Shadow
    Desired --> Ota
```

| 组件 | 职责 | 接口/依赖 |
|---|---|---|
| MQTT Subscriber | 订阅 `telemetry-normalized`、`rfid-scan` | MQTT QoS 1 |
| Inventory Projector | 根据 RFID 事件维护库存投影 | 内存表/生产数据库 |
| Device Shadow Manager | 维护 `reported`、`desired`、`version` | REST + MQTT |
| Desired State Controller | 接收运维 desired state 修改 | `PATCH /v1/devices/{id}/desired` |
| OTA Command Publisher | 固件版本变化时发布 OTA 指令 | `events.ota.command.v1` |
| REST Query Controller | 查询库存和设备影子 | FastAPI |

## 3. Alert Service 组件图

```mermaid
flowchart LR
    Sub[MQTT Subscriber]
    Idem[Idempotency Guard]
    Rules[Rule Engine]
    Latency[Latency Recorder]
    AlertRepo[Alert Repository]
    AlertPub[Alert Publisher]
    Replenish[Replenishment Trigger]
    API[REST API]

    Sub --> Idem
    Idem --> Rules
    Rules --> Latency
    Latency --> AlertRepo
    Latency --> AlertPub
    Rules --> Replenish
    API --> AlertRepo
```

| 组件 | 职责 | 接口/依赖 |
|---|---|---|
| MQTT Subscriber | 订阅遥测事件 | `events.telemetry.normalized.v1` |
| Idempotency Guard | 基于 `(deviceId, sequence)` 去重 | 内存集合，生产用 Redis/DB |
| Rule Engine | 判断超温、超湿、低重量 | 可运行时调整阈值 |
| Latency Recorder | 计算 `alertedAt - sensedAt` | `latencyMs` |
| Alert Repository | 存储告警 | TimescaleDB/内存 |
| Alert Publisher | 发布 `alert-triggered` | MQTT |
| Replenishment Trigger | 重量过低时发布补货请求 | MQTT |

## 4. 组件与 ADR 追溯

| 组件 | 相关 ADR | 相关质量场景 |
|---|---|---|
| MQTT Publisher/Subscriber | ADR-001、ADR-005 | QAS-001、QAS-002、QAS-005 |
| JSONL Outbox/Flusher | ADR-002 | QAS-003、QAS-004 |
| Timescale Repository | ADR-003 | QAS-002 |
| Device Shadow Manager | ADR-004 | QAS-007、QAS-008 |
| Rule Engine/Latency Recorder | ADR-005 | QAS-005 |
| Device Auth Validator | ADR-006 | QAS-006 |
| OTA Command Publisher | ADR-007 | QAS-007 |
