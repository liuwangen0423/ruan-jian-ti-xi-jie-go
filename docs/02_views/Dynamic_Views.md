# Dynamic Views：关键动态视图

## 1. 遥测上报主流程

```mermaid
sequenceDiagram
    participant D as 货架传感器
    participant A as Device Gateway
    participant DB as TimescaleDB
    participant M as MQTT Broker
    participant B as Inventory Shadow

    D->>A: POST /v1/telemetry + signature
    A->>A: 校验 deviceId/signature/schema
    A->>DB: 写入 telemetry_readings
    A->>M: publish telemetry-normalized.v1
    M-->>B: deliver telemetry event
    B->>B: 更新 reported shadow
    A-->>D: 202 Accepted
```

质量响应：同步入口快速返回 202，后续处理通过 MQTT 解耦，支撑 `QAS-001`、`QAS-002`。

## 2. 异常告警流程

```mermaid
sequenceDiagram
    participant D as 货架传感器
    participant A as Device Gateway
    participant M as MQTT Broker
    participant C as Alert Service
    participant N as 通知/WMS

    D->>A: 上报 temperature=45
    A->>M: telemetry-normalized.v1
    M-->>C: 投递遥测事件
    C->>C: 幂等检查 + 阈值规则
    C->>C: 计算 latencyMs
    C->>M: alert-triggered.v1
    C->>M: replenishment-requested.v1(低重量时)
    M-->>N: 告警/补货集成
```

质量响应：告警服务不查询库存或同步调用 WMS，减少端到端延迟。目标 `QAS-005`：`latencyMs <= 5000`。

## 3. Broker 故障下离线缓存与恢复补发

```mermaid
sequenceDiagram
    participant D as 设备
    participant A as Device Gateway
    participant O as JSONL Outbox
    participant M as MQTT Broker
    participant C as Alert Service

    M--xA: Broker 不可用
    D->>A: POST /v1/telemetry
    A->>O: append(topic,event)
    A-->>D: 202 Accepted queuedInOutbox=true
    M-->>A: Broker 恢复连接
    loop every 3 seconds
        A->>O: drain events
        A->>M: publish queued events
        M-->>C: deliver telemetry
        C->>C: 按 deviceId+sequence 去重
    end
```

质量响应：入口在 Broker 故障时仍可用，outbox 保证不丢失；消费者去重降低 QoS 1 重复消息影响。对应 `QAS-003`、`QAS-004`。

## 4. Device Shadow 与 OTA desired state 下发

```mermaid
sequenceDiagram
    participant Ops as 运维工程师
    participant B as Inventory Shadow
    participant M as MQTT Broker
    participant Edge as 边缘/设备代理
    participant Device as 设备

    Ops->>B: PATCH /v1/devices/{id}/desired
    B->>B: 更新 desired + version
    B->>M: shadow-desired.v1
    alt firmwareVersion changed
        B->>M: ota-command.v1
    end
    M-->>Edge: 投递 desired/OTA 指令
    Edge->>Device: 灰度升级或缓存到设备在线后执行
    Device-->>Edge: reported firmwareVersion
    Edge-->>M: shadow-reported.v1
```

质量响应：离线设备只更新 desired，不阻塞业务；生产按批次和灰度控制升级影响面。对应 `QAS-007`。

## 5. RFID 入库/出库流程

```mermaid
sequenceDiagram
    participant R as RFID 设备
    participant A as Device Gateway
    participant M as MQTT Broker
    participant B as Inventory Shadow
    participant Admin as 仓库管理员

    R->>A: POST /v1/rfid-scans direction=in/out
    A->>M: rfid-scan.v1
    M-->>B: 投递 RFID 事件
    B->>B: 更新库存投影
    Admin->>B: GET /v1/inventory
    B-->>Admin: 当前库存视图
```

质量响应：库存投影异步更新，避免 RFID 接入路径被查询负载阻塞。生产需补充与 WMS/ERP 的对账机制。
