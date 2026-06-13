# ATAM Record：轻量 ATAM 架构评估记录

## 1. 评估范围与目标

本评估覆盖物联网智能仓储管理系统的核心架构原型，包括 Device Gateway、Inventory Shadow、Alert Service、MQTT Broker、TimescaleDB、事件合约和离线 outbox。评估目标是验证架构能否响应选题二的关键质量挑战：大规模设备接入、离线可靠性、≤5s 告警、安全接入和 OTA 可维护性。

## 2. 业务驱动因素回顾

- 支持货架传感器、RFID、AGV 等多类设备统一接入。
- 支持库存实时可视化和异常预警。
- 支持设备离线缓存和恢复补发。
- 支持自动补货触发和 OTA 批量升级。
- 架构文档、ADR、视图和证据必须可追溯。

## 3. 架构描述

- 系统上下文见 `docs/02_views/Context_View.md`。
- 容器视图见 `docs/02_views/Container_View.md`。
- 组件视图见 `docs/02_views/Component_View.md`。
- 动态视图见 `docs/02_views/Dynamic_Views.md`。
- 部署视图见 `docs/02_views/Deployment_View.md`。

架构采用事件驱动微服务原型：Device Gateway 负责接入和标准化，MQTT Broker 负责异步解耦，Inventory Shadow 负责库存和设备影子投影，Alert Service 负责低延迟告警。

## 4. 质量属性效用树 Utility Tree

| 质量属性 | 子属性 | QAS 编号 | 优先级 | 实现难度 |
|---|---|---|---|---|
| 可伸缩性 | 设备连接规模 | QAS-001 | H | H |
| 可伸缩性 | 消息吞吐 | QAS-002 | H | H |
| 可靠性 | 离线缓存 | QAS-003 | H | M |
| 可靠性 | 断点续传/幂等 | QAS-004 | H | M |
| 实时性 | 告警延迟 | QAS-005 | H | M |
| 安全性 | 设备认证 | QAS-006 | H | H |
| 可维护性 | OTA 灰度升级 | QAS-007 | M | M |
| 可修改性 | 事件契约演进 | QAS-008 | M | M |

## 5. 架构方法分析

| 架构方法 | 响应场景 | 分析 |
|---|---|---|
| MQTT + Broker | QAS-001, QAS-002 | 适合大规模设备接入和异步解耦；生产需 Broker 集群。 |
| Edge outbox | QAS-003, QAS-004 | 保证 Broker 不可用时入口仍可接收数据；需要容量和幂等控制。 |
| TimescaleDB | QAS-002 | 适合时序数据查询；高吞吐需批量写入和分区策略。 |
| Device Shadow | QAS-007, QAS-008 | 支持离线 desired state 和设备状态查询；需要版本控制。 |
| 事件驱动告警 | QAS-005 | 避免同步链路过长，支撑 ≤5s 告警目标。 |
| mTLS + ACL | QAS-006 | 满足设备双向认证；证书运维复杂。 |

## 6. 敏感点清单

| ID | 描述 | 影响的质量属性 | 涉及组件 |
|---|---|---|---|
| SP-001 | MQTT QoS 级别 | 可靠性、性能 | MQTT Broker、消费者 |
| SP-002 | outbox 容量和刷盘策略 | 可靠性 | Device Gateway |
| SP-003 | 批量写入大小 | 性能、实时性 | Device Gateway、TimescaleDB |
| SP-004 | 告警规则复杂度 | 实时性 | Alert Service |
| SP-005 | 证书校验和 ACL 粒度 | 安全性、可维护性 | Broker、证书系统 |

## 7. 权衡点清单

| ID | 描述 | 正向影响 | 负向影响 |
|---|---|---|---|
| TP-001 | MQTT QoS 1 | 降低消息丢失 | 可能重复投递，需幂等 |
| TP-002 | 边缘缓存 | 提升离线可靠性 | 增加状态和容量管理 |
| TP-003 | TimescaleDB | SQL 生态成熟 | 极高吞吐需额外调优 |
| TP-004 | 异步告警 | 降低入口延迟 | 需要事件追踪和最终一致性 |
| TP-005 | OTA 灰度 | 降低升级风险 | 升级周期变长 |

## 8. 风险与非风险

### 风险

- R-001：本地原型不能真实证明 50,000 msg/s 单机能力。
- R-002：单节点 Broker 不是生产高可用方案。
- R-003：HMAC 模拟不能替代真实 mTLS。
- R-004：内存库存/影子在服务重启后丢失。

### 非风险

- NR-001：事件名称、OpenAPI、JSON Schema 已统一纳入追溯矩阵。
- NR-002：离线缓存和恢复补发已有可运行代码体现。
- NR-003：告警链路通过事件驱动解耦，原型可观测 `latencyMs`。
