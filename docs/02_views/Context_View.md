# Context View：系统上下文图

## 1. 视图目标

本视图描述「物联网智能仓储管理系统」与外部用户、设备和系统之间的关系。系统边界内负责 IoT 接入、库存投影、Device Shadow、告警和补货事件；边界外包括真实硬件、WMS/ERP、通知平台和证书系统。

## 2. C4 Level 1：系统上下文

```mermaid
flowchart LR
    Admin[仓库管理员]
    Ops[运维工程师]
    Manager[物流运营经理]
    Sensor[货架传感器\n温湿度/重量]
    RFID[RFID 扫码设备]
    AGV[AGV 机器人]
    WMS[外部 WMS/ERP]
    Notify[通知系统]
    CA[设备证书签发系统]

    System[物联网智能仓储管理系统]

    Admin -->|REST/HTTPS 查询库存、告警| System
    Ops -->|REST/HTTPS 管理设备影子、OTA| System
    Manager -->|REST/HTTPS 查看运营指标| System
    Sensor -->|MQTT 遥测事件| System
    RFID -->|MQTT/REST 扫描事件| System
    AGV -->|MQTT 状态与任务事件| System
    System -->|补货事件/API| WMS
    System -->|告警推送| Notify
    CA -->|证书签发/吊销信息| System
```

## 3. 外部关系说明

| 外部对象 | 交互 | 协议/格式 | 同步性 | 说明 |
|---|---|---|---|---|
| 货架传感器 | 遥测上报 | MQTT / JSON | 异步 | 上报温度、湿度、重量、sequence、sensedAt |
| RFID 设备 | 入库/出库扫描 | MQTT 或 REST / JSON | 异步/同步 | 原型支持 REST 接入并转换为 MQTT 事件 |
| AGV 机器人 | 状态和任务事件 | MQTT / JSON | 异步 | 本原型保留事件契约扩展位，不实现调度算法 |
| 仓库管理员 | 查询库存和告警 | HTTPS REST / JSON | 同步 | 通过 API 查询库存投影、设备影子和告警 |
| 运维工程师 | 修改 desired state、发起 OTA | HTTPS REST / JSON | 同步 + 异步 | 修改影子后异步发布 OTA command 事件 |
| WMS/ERP | 接收补货请求、库存同步 | REST/Event / JSON | 同步/异步 | 原型以补货事件模拟，生产需补充对账 |
| 通知系统 | 接收告警推送 | Webhook/Event / JSON | 异步 | 生产可接短信、企业微信、邮件 |
| 证书系统 | 设备证书生命周期 | mTLS/REST | 同步 | 原型用 HMAC 模拟，生产使用 mTLS 和 ACL |

## 4. 质量属性关联

- `QAS-001`、`QAS-002`：通过设备侧 MQTT 接入和 Broker 集群演进支持规模化。
- `QAS-003`、`QAS-004`：通过边缘 Device Gateway outbox 应对网络波动。
- `QAS-005`：告警链路为异步事件，不依赖长同步调用。
- `QAS-006`：生产使用 mTLS + Broker ACL，原型使用 HMAC header。
- `QAS-007`：运维人员通过 Device Shadow desired state 驱动 OTA。
