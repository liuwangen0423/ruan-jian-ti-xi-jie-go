# ADR-001：IoT 接入协议与 Broker 部署策略

## 状态

Accepted

## 背景

系统需要接入 10,000+ 货架传感器、RFID 和 AGV 设备，并在峰值场景下支撑 50,000 msg/s 的事件吞吐。设备网络可能不稳定，协议需要轻量、支持长连接、支持服务端订阅和 QoS。候选方案包括 MQTT、CoAP 和 AMQP。

## 决策驱动因素

- QAS-001：大规模设备接入。
- QAS-002：峰值消息吞吐。
- QAS-003：边缘离线缓存。
- 约束：课程原型需可用 Docker Compose 本地启动。

## 可选方案

### 方案 A：MQTT

- 描述：使用 MQTT topic 组织设备遥测、告警、影子和 OTA 事件。
- 优点：轻量、适合设备长连接、支持 QoS、IoT 生态成熟、原型易落地。
- 缺点：QoS 1 可能重复投递，需要消费者幂等；生产 Broker 集群需要规划 topic 和 ACL。
- 对质量属性影响：提升可伸缩性和可靠性，但引入幂等处理复杂度。

### 方案 B：CoAP

- 描述：使用 CoAP over UDP 做设备接入。
- 优点：轻量，适合低功耗设备。
- 缺点：仓储场景中服务端事件分发和订阅生态弱于 MQTT；课程原型集成成本高。
- 对质量属性影响：低功耗有利，但可维护性和生态弱。

### 方案 C：AMQP

- 描述：设备直接接入 AMQP Broker。
- 优点：消息语义强，路由能力丰富。
- 缺点：协议较重，不适合大量受限设备直接接入。
- 对质量属性影响：可靠性强，但设备端复杂度高。

## 决策结果

选择 **MQTT**。本地原型使用 Mosquitto 单节点；生产目标架构建议使用 EMQX/HiveMQ 集群，启用 mTLS、ACL、QoS 1、topic 分区和监控告警。

## 后果

### 正面影响

- 设备端实现简单，适合大规模连接。
- 支持异步事件流，能解耦接入、库存和告警服务。
- 课程原型可用 Mosquitto 快速验证。

### 负面影响/权衡

- QoS 1 可能重复消息，消费者必须按 `deviceId + sequence` 幂等。
- Broker 成为关键基础设施，需要高可用和容量规划。

### 引入的技术债务

- 本地原型使用匿名 Mosquitto，未实现生产 Broker 集群和 ACL。

## 验证方式

- `docker-compose.yml` 启动 `mqtt-broker`。
- `apps/service-a` 发布 `events.telemetry.normalized.v1`。
- `apps/service-b`、`apps/service-c` 订阅并处理事件。
- 负载验证见 `docs/05_evidence/LoadTest_Report.md`。
