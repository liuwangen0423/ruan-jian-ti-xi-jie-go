# Deployment View：部署视图

## 1. 本地原型部署拓扑

```mermaid
flowchart TB
    subgraph Laptop[本地 Docker Compose]
        A[service-a\nDevice Gateway\n:8001]
        B[service-b\nInventory Shadow\n:8002]
        C[service-c\nAlert Service\n:8003]
        M[(mqtt-broker\nMosquitto :1883)]
        DB[(timescaledb\nPostgreSQL :5432)]
        O[(service-a-runtime\nJSONL Outbox volume)]
    end

    User[开发/答辩终端] -->|curl/脚本| A
    User -->|curl| B
    User -->|curl| C
    A --> M
    B --> M
    C --> M
    A --> DB
    C --> DB
    A --> O
```

本地原型通过 `docker compose up --build` 启动，满足课程对 3 个可运行服务、REST API、异步事件和一键启动的要求。

## 2. 目标生产部署拓扑

```mermaid
flowchart TB
    subgraph Warehouse[仓库边缘网络]
        Devices[传感器/RFID/AGV]
        Edge[Edge Gateway\n协议接入/缓存/过滤/OTA 分发]
        LocalCache[(本地持久化队列)]
        Devices --> Edge
        Edge --> LocalCache
    end

    subgraph CloudRegion[云端 Region: cn-east-1]
        LB[API Gateway/LB\n跨 AZ 负载均衡]
        subgraph AZ1[可用区 AZ-1]
            Broker1[(MQTT Broker Node A\nACL/mTLS)]
            A1[Device Gateway Worker]
            B1[Inventory Shadow Pod]
            C1[Alert Service Pod]
            TS1[(TimescaleDB Primary\n时序存储层)]
        end
        subgraph AZ2[可用区 AZ-2]
            Broker2[(MQTT Broker Node B\nACL/mTLS)]
            A2[Device Gateway Worker]
            B2[Inventory Shadow Pod]
            C2[Alert Service Pod]
            TS2[(TimescaleDB Replica\n只读/故障切换)]
        end
        Obs[Metrics/Logs/Tracing\n运维观测区]
    end

    Edge -->|MQTT over TLS| Broker1
    Edge -->|MQTT over TLS| Broker2
    LB --> A1
    LB --> A2
    Broker1 <--> Broker2
    Broker1 --> B1
    Broker1 --> C1
    Broker2 --> B2
    Broker2 --> C2
    A1 --> TS1
    A2 --> TS1
    B1 --> TS1
    B2 --> TS1
    C1 --> TS1
    C2 --> TS1
    TS1 --> TS2
    A1 --> Obs
    B1 --> Obs
    C1 --> Obs
    A2 --> Obs
    B2 --> Obs
    C2 --> Obs
```

## 3. 高可用和扩展策略

| 层次 | 策略 | 关联质量属性 |
|---|---|---|
| 设备/边缘 | 本地缓存、断点续传、批量补发 | 可靠性 |
| Broker | 生产采用多节点集群、topic 分区、QoS 1、ACL | 可伸缩性、安全性 |
| 应用服务 | 无状态服务水平扩展，消费者组分摊 topic | 可伸缩性、可用性 |
| 时序库 | 时间分区、批量写入、压缩、读写分离 | 性能、可伸缩性 |
| 告警链路 | 异步事件驱动，规则服务可水平扩展 | 实时性 |
| OTA | 灰度批次、失败回滚、离线 desired state | 可维护性、可靠性 |

## 4. 网络分区

| 分区 | 内容 | 安全策略 |
|---|---|---|
| 设备网络 | 传感器、RFID、AGV | 设备证书、最小 topic 权限 |
| 边缘 DMZ | Edge Gateway | mTLS 出站连接、离线缓存加密 |
| 云服务区 | API、业务服务、Broker | 服务间认证、密钥托管 |
| 数据区 | TimescaleDB、备份 | 私网访问、字段加密、审计 |
| 运维区 | 监控、日志、追踪 | RBAC、审计日志 |

## 5. 原型限制

本地部署是单机单 Broker 单数据库，只验证架构链路；`QAS-002` 的 50,000 msg/s 是目标架构容量，需要生产部署中的 Broker 集群、消费者水平扩展和数据库写入优化共同实现。
