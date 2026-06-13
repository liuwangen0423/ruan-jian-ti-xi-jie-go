# Container View：容器视图

## 1. C4 Level 2：容器图

```mermaid
flowchart TB
    subgraph Devices[仓库设备/边缘]
        Sensor[货架传感器]
        RFID[RFID 扫码设备]
        AGV[AGV 机器人]
    end

    subgraph System[物联网智能仓储管理系统]
        A[Device Gateway Service\nFastAPI + paho-mqtt\nREST:8001]
        B[Inventory Shadow Service\nFastAPI + MQTT Subscriber\nREST:8002]
        C[Alert Service\nFastAPI + MQTT Subscriber\nREST:8003]
        Broker[(MQTT Broker\nMosquitto/生产 EMQX 集群)]
        TS[(TimescaleDB\n时序遥测/告警)]
        Outbox[(Edge JSONL Outbox)]
    end

    subgraph External[外部系统]
        WMS[WMS/ERP]
        Notify[通知系统]
        CA[证书系统]
    end

    Sensor -->|REST/MQTT JSON| A
    RFID -->|REST/MQTT JSON| A
    AGV -.->|MQTT JSON 扩展| Broker
    A -->|发布 telemetry/rfid 事件| Broker
    A -->|写入遥测| TS
    A -->|Broker 不可用时写入| Outbox
    Outbox -->|恢复后补发| A
    Broker -->|订阅 telemetry/rfid| B
    Broker -->|订阅 telemetry| C
    B -->|查询/更新 shadow| TS
    C -->|写入 alerts| TS
    B -->|发布 shadow/ota 事件| Broker
    C -->|发布 alert/replenishment 事件| Broker
    C -.->|告警推送| Notify
    C -.->|补货事件| WMS
    CA -.->|证书/ACL| Broker
```

## 2. 容器职责

| 容器 | 技术选型 | 职责 | 对外接口 |
|---|---|---|---|
| Device Gateway Service | Python FastAPI, paho-mqtt | 接收设备数据、校验签名、写入遥测、发布标准事件、维护离线 outbox | REST `GET /health`、`POST /v1/telemetry`、`POST /v1/rfid-scans`；MQTT publish |
| Inventory Shadow Service | Python FastAPI, paho-mqtt | 订阅遥测/RFID，维护库存投影和 Device Shadow，发布 desired/OTA 事件 | REST `GET /v1/inventory`、`GET /v1/devices/{deviceId}/shadow`、`PATCH /v1/devices/{deviceId}/desired`；MQTT subscribe/publish |
| Alert Service | Python FastAPI, paho-mqtt | 订阅遥测，执行阈值规则，生成告警和补货事件，记录 latencyMs | REST `GET /v1/alerts`、`POST /v1/rules`；MQTT subscribe/publish |
| MQTT Broker | 原型 Mosquitto，生产 EMQX/HiveMQ 集群 | 解耦设备接入和业务消费者，支持 QoS、topic 隔离、水平扩展 | MQTT 1883/8883 |
| TimescaleDB | TimescaleDB/PostgreSQL | 存储时序遥测、告警、库存和影子数据 | PostgreSQL 协议 |
| JSONL Outbox | 本地文件队列 | 边缘离线缓存，Broker 恢复后补发 | 服务内部 |

## 3. 通信关系

| 源 | 目标 | 协议 | 同步性 | 数据格式 | 相关质量属性 |
|---|---|---|---|---|---|
| 设备 | Device Gateway | REST/MQTT | 同步/异步 | JSON | 安全性、可靠性 |
| Device Gateway | MQTT Broker | MQTT QoS 1 | 异步 | JSON Event Envelope | 可伸缩性、可靠性 |
| Device Gateway | TimescaleDB | PostgreSQL | 同步 | SQL row | 可观测性、可追溯 |
| MQTT Broker | Inventory Shadow | MQTT QoS 1 | 异步 | telemetry/rfid event | 可伸缩性、可维护性 |
| MQTT Broker | Alert Service | MQTT QoS 1 | 异步 | telemetry event | 实时性 |
| Inventory Shadow | API 调用方 | REST | 同步 | JSON | 可修改性 |
| Alert Service | API 调用方 | REST | 同步 | JSON | 实时性验证 |

## 4. 本地原型与生产差异

| 项目 | 本地原型 | 生产目标架构 |
|---|---|---|
| Broker | 单节点 Mosquitto | EMQX/HiveMQ 集群，多 AZ，ACL，mTLS |
| 时序库 | 单节点 TimescaleDB | TimescaleDB 分区/压缩/读写分离或集群 |
| 安全 | HMAC header 演示 | 设备证书 mTLS + Broker topic ACL |
| 离线缓存 | JSONL outbox | 边缘网关持久化队列 + 重放检查点 |
| 扩展性 | 证明链路 | Broker 分区、消费者水平扩展、批量写入 |
