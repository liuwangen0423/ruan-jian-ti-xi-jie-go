# FaultInjection：故障注入演练报告

## 1. 演练目标

验证关键基础设施故障时系统是否保持可解释、可恢复，重点覆盖：Broker 故障、数据库故障、消费者重复事件。

本轮故障注入已在本机 Docker Compose 环境执行，自动采集脚本为 `scripts/fault-injection/run_fault_injection_evidence.py`，结果归档到 `docs/05_evidence/run-results/fault-injection-result.json`。

## 2. 运行环境

| 项目 | 内容 |
|---|---|
| 运行时间 | `2026-06-08T15:08:01.961754Z` |
| 运行目录 | `C:\Users\13536\Desktop\软件架构` |
| Compose 项目 | `iot-warehouse` |
| 核心服务 | service-a、service-b、service-c、mqtt-broker、timescaledb |
| 基线健康检查 | 三个服务均 `status=ok`，且 `mqttConnected=true` |

基线健康检查结果：

| 服务 | status | mqttConnected | outboxPending |
|---|---|---:|---:|
| service-a-device-gateway | ok | true | 0 |
| service-b-inventory-shadow | ok | true | - |
| service-c-alerts | ok | true | - |

## 3. 故障场景一：MQTT Broker 宕机

| 项目 | 内容 |
|---|---|
| 关联 QAS | QAS-003、QAS-004 |
| 关联 ADR | ADR-001、ADR-002、ADR-005 |
| 注入方式 | `docker compose stop mqtt-broker` |
| 观察对象 | service-a `/health`、`outboxPending`、遥测接口响应、恢复后告警数量 |
| 预期表现 | `POST /v1/telemetry` 返回 202，`queuedInOutbox=true`，outbox 积压增加；Broker 恢复后积压下降并补发 |
| 恢复方式 | `docker compose start mqtt-broker` |
| 当前结论 | **Pass** |

执行命令：

```bash
docker compose stop mqtt-broker
python scripts/fault-injection/run_fault_injection_evidence.py
```

关键实测结果：

| 指标 | 实测值 | 结论 |
|---|---:|---|
| Broker 停止命令返回码 | 0 | Pass |
| `brokerDownObserved` | true | Pass |
| 故障前 `outboxPending` | 0 | 基线 |
| 故障期间发送遥测 | 3 条 | Pass |
| 故障期间 HTTP 状态 | 3/3 为 202 | Pass |
| 故障期间 `queuedInOutbox` | 3/3 为 true | Pass |
| 故障后 `outboxPending` | 3 | Pass |
| Broker 恢复后 `mqttConnected` | true | Pass |
| Broker 恢复后 `outboxPending` | 0 | Pass |
| 恢复并清空 outbox 用时 | 约 9.11s | Pass |
| 恢复后告警数量 | 9 条 | Pass |

说明：3 条故障期间遥测均为异常遥测，每条可触发 temperature_high、humidity_high、weight_low 三类告警，因此恢复后共观察到 9 条告警。故障期间告警延迟包含 Broker 停止和恢复等待时间，不用于正常链路 ≤5s 判断。

## 4. 故障场景二：TimescaleDB 宕机

| 项目 | 内容 |
|---|---|
| 关联 QAS | QAS-002、QAS-005 |
| 关联 ADR | ADR-003、ADR-005 |
| 注入方式 | `docker compose stop timescaledb` |
| 观察对象 | service-a 和 service-c 健康接口、遥测接口响应、告警是否生成 |
| 预期表现 | 数据库写入失败被记录，服务不崩溃，MQTT 事件仍可发布和消费 |
| 恢复方式 | `docker compose start timescaledb` |
| 当前结论 | **Pass** |

关键实测结果：

| 指标 | 实测值 | 结论 |
|---|---:|---|
| TimescaleDB 停止命令返回码 | 0 | Pass |
| DB 故障期间 service-a | `status=ok`, `mqttConnected=true` | Pass |
| DB 故障期间 service-c | `status=ok`, `mqttConnected=true` | Pass |
| DB 故障期间遥测接入 | `accepted=true`, HTTP 202 | Pass |
| DB 故障期间 `queuedInOutbox` | false | Pass：Broker 可用，事件不进入 outbox |
| DB 故障期间告警数量 | 3 条 | Pass |
| DB 恢复后服务健康 | service-a/service-c 均 ok | Pass |

说明：该结果验证告警热路径以 MQTT 事件为交付源，不强依赖 TimescaleDB 同步写入。数据库故障会影响持久化能力，但服务可继续接收遥测并生成内存告警，符合原型中的降级策略。

## 5. 故障场景三：重复事件投递

| 项目 | 内容 |
|---|---|
| 关联 QAS | QAS-004 |
| 关联 ADR | ADR-005 |
| 注入方式 | 使用相同 `deviceId + sequence` 连续发送 3 次遥测 |
| 观察对象 | Alert Service 告警数量 |
| 预期表现 | 消费者基于 `(deviceId, sequence)` 去重，不重复生成告警 |
| 恢复方式 | 无需恢复 |
| 当前结论 | **Pass** |

关键实测结果：

| 指标 | 实测值 | 结论 |
|---|---:|---|
| 重复发送次数 | 3 次 | 测试输入 |
| HTTP 状态 | 3/3 为 202 | Pass |
| `accepted` | 3/3 为 true | Pass |
| `queuedInOutbox` | 3/3 为 false | Broker 可用 |
| 匹配告警数量 | 3 条 | Pass |
| 告警类型 | temperature_high、humidity_high、weight_low | Pass |

说明：3 次重复发送使用相同 `deviceId + sequence`，Alert Service 只生成一组 3 类告警，而不是 9 条告警，说明消费者幂等保护生效。该确认结果已写入 `fault-injection-result.json` 的 `duplicateEvent` 节点。

## 6. 结论

| 场景 | 是否满足目标 | 实际恢复时间 | 证据 |
|---|---|---:|---|
| Broker 宕机 | Pass：故障期遥测进入 outbox，恢复后补发 | 约 9.11s | `run-results/fault-injection-result.json` |
| DB 宕机 | Pass：MQTT 告警热路径继续工作，DB 恢复后服务健康 | 可恢复，服务未崩溃 | `run-results/fault-injection-result.json` |
| 重复事件 | Pass：相同 deviceId+sequence 仅生成一组告警 | 不适用 | `run-results/fault-injection-result.json` |

总体结论：本轮故障注入验证通过，`summary.allPass=true`。该结果支撑 QAS-003 的“故障时本地缓存”和 QAS-004 的“恢复后补发与消费者幂等”质量属性闭环。
