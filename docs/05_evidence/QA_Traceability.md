# QA Traceability：质量属性追溯矩阵

> 本矩阵是答辩核心文档，用于展示从质量需求到架构决策、视图、合约和验证证据的闭环。当前已完成 Docker Compose 本地冒烟测试、REST/MQTT 负载测试和故障注入测试，运行结果归档在 `docs/05_evidence/run-results/`。

| QAS 编号 | 质量场景 | 相关 ADR | 相关视图 | 相关合约 | 验证证据 | 验证结论 |
|---|---|---|---|---|---|---|
| QAS-001 | 大规模设备接入 10,000+ | ADR-001, ADR-002, ADR-006 | Context_View, Container_View, Deployment_View | service-a OpenAPI, telemetry schema | LoadTest_Report | Partial：本地原型验证接入模式，生产需 Broker 集群支撑 10,000+ 设备 |
| QAS-002 | 50,000 msg/s 峰值吞吐 | ADR-001, ADR-003, ADR-005 | Container_View, Deployment_View | telemetry schema, rfid schema | LoadTest_Report, load-rest-result.json, load-mqtt-result.json | Partial：REST/MQTT 本地压测无失败，生产吞吐目标需集群扩展，不伪称单机达成 |
| QAS-003 | Broker/网络故障时本地缓存 | ADR-001, ADR-002 | Dynamic_Views, Component_View | telemetry schema | FaultInjection, PoC_Report, run-results/fault-injection-result.json | Pass：Broker 停止期间 3 次遥测均返回 202 且 queuedInOutbox=true，outboxPending 0->3 |
| QAS-004 | 网络恢复后断点续传 | ADR-002, ADR-005 | Dynamic_Views, Component_View | telemetry schema | FaultInjection, run-results/fault-injection-result.json | Pass：Broker 恢复后 outboxPending 3->0，生成 9 条补发告警；相同 deviceId+sequence 重复投递仅生成一组告警 |
| QAS-005 | 异常告警感知到推送 ≤5s | ADR-005 | Dynamic_Views, Component_View | alert-triggered schema, service-c OpenAPI | PoC_Report, LoadTest_Report, run-results/smoke-test-result.json | Pass：告警生成成功，平台告警处理 latencyMs 为 0.70~0.77ms |
| QAS-006 | 设备双向认证/防伪造接入 | ADR-006 | Context_View, Deployment_View | service-a OpenAPI securitySchemes | PoC_Report | Partial：原型 HMAC/demo-signature 可验证接入边界，生产为 mTLS + Broker ACL |
| QAS-007 | OTA 批量升级不中断在线设备 | ADR-004, ADR-007 | Dynamic_Views, Component_View | shadow-desired schema, ota-command schema, service-b OpenAPI | PoC_Report, run-results/smoke-test-result.json | Pass：desired.firmwareVersion 更新为 1.2.0，reportIntervalSeconds 更新为 10 |
| QAS-008 | 事件契约可演进 | ADR-004, ADR-005 | View_Consistency_Check | 所有 v1 JSON Schema | Breaking_Change_Log | Pass：版本策略和 v1 合约已定义 |

## 需求到代码追溯

| ASR | 代码/配置位置 | 说明 |
|---|---|---|
| ASR-001 MQTT 接入 | `libs/common/mqtt_bus.py`, `docker-compose.yml` | Mosquitto + paho-mqtt 发布/订阅 |
| ASR-002 边缘缓存 | `libs/common/outbox.py`, `apps/service-a/main.py` | JSONL outbox 和后台补发 |
| ASR-003 时序存储 | `libs/db/migrations/001_init.sql`, `libs/common/db.py` | TimescaleDB hypertable |
| ASR-004 Device Shadow | `apps/service-b/main.py` | reported/desired/version 模型，并发布 shadow reported/desired 事件 |
| ASR-005 告警流水线 | `apps/service-c/main.py` | MQTT 订阅 + 阈值规则 + latencyMs |
| ASR-006 设备认证 | `libs/common/security.py`, `apps/service-a/main.py` | HMAC/demo-signature 模拟 |
| ASR-007 OTA 策略 | `apps/service-b/main.py`, `contracts/events/ota-command.v1.json` | desired firmwareVersion 触发 OTA command |

## 本轮实测摘要

| 验证项 | 实测结果 | 结论 |
|---|---|---|
| 三服务健康检查 | service-a/service-b/service-c 均 `status=ok` 且 `mqttConnected=true` | Pass |
| 异常告警 | 生成 temperature_high、humidity_high、weight_low 三类告警 | Pass |
| 告警延迟 | `latencyMs` 0.70~0.77ms | Pass |
| Device Shadow | `desired.firmwareVersion=1.2.0`，`reportIntervalSeconds=10` | Pass |
| RFID 入库 | 5 条 RFID 事件 accepted，库存 SKU 数量增加 | Pass |
| REST 负载 | 50 条请求，失败数 0，平均延迟 29.08ms | Pass |
| MQTT 负载 | 100 条发布，失败数 0，实际吞吐 19.70 msg/s | Pass |
| Broker 故障注入 | 3 条故障期间遥测均 accepted，`outboxPending` 0->3->0，恢复约 9.11s，补发后生成 9 条告警 | Pass |
| DB 故障注入 | TimescaleDB 停止期间遥测仍返回 202，MQTT 告警热路径生成 3 条告警，DB 恢复后健康检查正常 | Pass |
| 重复事件投递 | 相同 `deviceId + sequence` 重复发送 3 次，仅生成一组 temperature/humidity/weight 告警 | Pass |
