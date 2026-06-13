# Actual Run Results：实际运行结果

## 1. 运行环境

| 项目 | 内容 |
|---|---|
| 运行日期 | 2026-06-08 |
| 运行目录 | `C:\Users\13536\Desktop\软件架构` |
| 启动方式 | Docker Compose |
| 启动命令 | `docker compose up` / `docker compose up --build` |
| 核心服务 | service-a、service-b、service-c、mqtt-broker、timescaledb |
| 测试脚本 | `scripts/data-gen/smoke_test.py`、`scripts/load-test/run_rest_load.py`、`scripts/load-test/run_mqtt_load.py`、`scripts/fault-injection/run_fault_injection_evidence.py` |

## 2. Docker Compose 启动结果

系统已成功通过 Docker Compose 启动。运行日志显示以下容器均已创建并运行：

| 容器 | 运行情况 |
|---|---|
| `warehouse-mqtt-broker` | Mosquitto 正常启动，监听 1883 端口 |
| `warehouse-timescaledb` | TimescaleDB 正常启动，数据库可接受连接 |
| `warehouse-service-a` | Uvicorn 正常运行在 `0.0.0.0:8001` |
| `warehouse-service-b` | Uvicorn 正常运行在 `0.0.0.0:8002` |
| `warehouse-service-c` | Uvicorn 正常运行在 `0.0.0.0:8003` |

关键日志摘录：

```text
warehouse-mqtt-broker | mosquitto version 2.1.2 running
warehouse-timescaledb | database system is ready to accept connections
warehouse-service-a   | Uvicorn running on http://0.0.0.0:8001
warehouse-service-b   | Uvicorn running on http://0.0.0.0:8002
warehouse-service-c   | Uvicorn running on http://0.0.0.0:8003
```

MQTT 订阅关系也已建立：

```text
service-b-inventory-shadow subscribed events.telemetry.normalized.v1
service-b-inventory-shadow subscribed events.rfid.scan.v1
service-c-alerts subscribed events.telemetry.normalized.v1
```

结论：**Docker Compose 启动成功，三个核心服务、MQTT Broker 和 TimescaleDB 均正常运行。**

## 3. 健康检查结果

测试命令：

```powershell
python scripts/data-gen/smoke_test.py
```

健康检查结果：

```json
{
  "serviceA": {
    "service": "service-a-device-gateway",
    "status": "ok",
    "mqttConnected": true,
    "outboxPending": 0,
    "time": "2026-06-08T12:32:35.829549Z"
  },
  "serviceB": {
    "service": "service-b-inventory-shadow",
    "status": "ok",
    "mqttConnected": true,
    "time": "2026-06-08T12:32:35.832547Z"
  },
  "serviceC": {
    "service": "service-c-alerts",
    "status": "ok",
    "mqttConnected": true,
    "rules": {
      "temperatureHigh": 35.0,
      "humidityHigh": 80.0,
      "weightLow": 5.0
    },
    "time": "2026-06-08T12:32:35.854339Z"
  }
}
```

结论：**三个服务均返回 `status=ok`，且 MQTT 连接均为 `true`。**

## 4. 异常告警链路运行结果

测试目标：验证异常遥测能否触发告警，并检查告警处理延迟是否满足 `≤ 5s`。

测试脚本：

```powershell
python scripts/data-gen/smoke_test.py
```

遥测接入结果：

```json
{
  "accepted": true,
  "traceId": "276cda0b-0aed-4181-b52a-ef3b6d577b45",
  "queuedInOutbox": false,
  "topic": "events.telemetry.normalized.v1"
}
```

告警结果：

| 告警类型 | 严重级别 | latencyMs | sensorToAlertLatencyMs | 说明 |
|---|---|---:|---:|---|
| `temperature_high` | critical | 0.70 ms | 2.46 ms | 货架温度超过安全阈值 |
| `humidity_high` | warning | 0.76 ms | 2.52 ms | 货架湿度超过阈值 |
| `weight_low` | warning | 0.77 ms | 2.53 ms | 货架重量低于补货阈值 |

关键字段说明：

- `latencyMs`：平台接收到遥测后到生成告警的处理延迟。
- `sensorToAlertLatencyMs`：从测试脚本生成遥测时间到生成告警的端到端观测值。
- `latencyBasis`：本次主要统计口径为 `platformReceivedAt`。

结论：**异常遥测成功触发 3 类告警，平台告警处理延迟为 0.70~0.77ms，满足 `≤5s` 的实时性目标。**

## 5. Device Shadow / OTA desired state 运行结果

测试目标：验证设备影子 desired state 是否能更新，并体现 OTA 控制面。

测试脚本：

```powershell
python scripts/data-gen/smoke_test.py
```

运行结果：

```json
{
  "deviceId": "shelf-sensor-001",
  "reported": {
    "online": true,
    "warehouseId": "wh-001",
    "lastTemperature": 45.0,
    "lastHumidity": 85.0,
    "lastWeight": 3.0,
    "lastSeenAt": "2026-06-08T12:32:35.858573Z",
    "lastSequence": 1780921955856
  },
  "desired": {
    "firmwareVersion": "1.2.0",
    "reportIntervalSeconds": 10
  },
  "version": 8,
  "updatedAt": "2026-06-08T12:32:35.900401Z"
}
```

验证点：

| 指标 | 结果 |
|---|---|
| `desired.firmwareVersion` | `1.2.0` |
| `desired.reportIntervalSeconds` | `10` |
| `version` | `8` |
| `shadowDesiredUpdated` | `true` |

结论：**Device Shadow desired state 成功更新，OTA 控制面验证通过。**

## 6. RFID 入库与库存投影运行结果

测试目标：验证 RFID 入库事件是否能被接收，并通过异步事件更新库存投影。

测试脚本：

```powershell
python scripts/data-gen/smoke_test.py
```

RFID 事件接入结果：

```json
"rfidAcceptedCount": 5
```

库存查询结果：

```json
{
  "sku": "SKU-APPLE-001",
  "warehouseId": "wh-001",
  "location": "A-01-01",
  "quantity": 15,
  "updatedAt": "2026-06-08T12:32:38.343035Z"
}
```

说明：此前已执行过 RFID 入库测试，本轮 smoke test 再发送 5 条 RFID 入库事件，因此库存数量累计为 15。

结论：**RFID 事件接入成功，库存投影中 `SKU-APPLE-001` 的数量已更新，库存可视化链路验证通过。**

## 7. REST 负载测试结果

测试目标：验证 REST 遥测接入在本地环境下的稳定性和基础性能。

测试命令：

```powershell
python scripts/load-test/run_rest_load.py --count 50 --rate 10
```

测试结果：

```json
{
  "count": 50,
  "failures": 0,
  "throughputMsgPerSec": 7.72,
  "avgLatencyMs": 29.08,
  "p95LatencyMs": 43.57,
  "p99LatencyMs": 44.13
}
```

指标说明：

| 指标 | 结果 |
|---|---:|
| 请求总数 | 50 |
| 失败数 | 0 |
| 实际吞吐 | 7.72 msg/s |
| 平均延迟 | 29.08 ms |
| P95 延迟 | 43.57 ms |
| P99 延迟 | 44.13 ms |

结论：**50 条 REST 遥测请求全部成功，失败数为 0，平均延迟 29.08ms，说明本地原型接入链路稳定。**

## 8. MQTT 负载测试结果

测试目标：验证 MQTT Broker 发布链路在本地环境下的稳定性和基础吞吐。

测试命令：

```powershell
python scripts/load-test/run_mqtt_load.py --count 100 --rate 20
```

测试结果：

```json
{
  "count": 100,
  "failures": 0,
  "throughputMsgPerSec": 19.7
}
```

指标说明：

| 指标 | 结果 |
|---|---:|
| 发布总数 | 100 |
| 失败数 | 0 |
| 实际吞吐 | 19.70 msg/s |

结论：**100 条 MQTT 标准化遥测事件发布成功，实际吞吐为 19.70 msg/s，说明 Broker 发布链路稳定。**

注意：该结果仅代表本地单机 Docker Compose 原型的稳定性验证，不代表系统已经在单机环境达到题目要求的 `50,000 msg/s`。生产目标需通过 MQTT Broker 集群、消费者水平扩展、批量写入和数据库分区实现。

## 9. 汇总结果

| 验证项 | 实际结果 | 结论 |
|---|---|---|
| Docker Compose 启动 | 5 个核心容器正常运行 | Pass |
| service-a 健康检查 | `status=ok`, `mqttConnected=true`, `outboxPending=0` | Pass |
| service-b 健康检查 | `status=ok`, `mqttConnected=true` | Pass |
| service-c 健康检查 | `status=ok`, `mqttConnected=true` | Pass |
| 异常遥测接入 | `accepted=true`, `queuedInOutbox=false` | Pass |
| 异常告警生成 | 生成温度、湿度、重量 3 类告警 | Pass |
| 告警处理延迟 | 0.70~0.77ms | Pass |
| Device Shadow | desired state 成功更新 | Pass |
| RFID 入库 | 5 条 RFID 事件 accepted | Pass |
| 库存投影 | `SKU-APPLE-001` 库存数量更新为 15 | Pass |
| REST 负载测试 | 50 条请求，失败数 0，平均延迟 29.08ms | Pass |
| MQTT 负载测试 | 100 条发布，失败数 0，实际吞吐 19.70 msg/s | Pass |
| Broker 故障注入 | 3 条故障期遥测进入 outbox，`outboxPending` 0->3->0，恢复约 9.11s 后生成 9 条告警 | Pass |
| DB 故障注入 | DB 停止期间遥测仍返回 202，MQTT 告警热路径生成 3 条告警，DB 恢复后服务健康 | Pass |
| 重复事件投递 | 相同 `deviceId + sequence` 重复发送 3 次，仅生成一组 3 类告警 | Pass |

## 10. 总体结论

本次实际运行验证表明，物联网智能仓储管理系统原型可以通过 Docker Compose 正常启动，三个核心服务、MQTT Broker 和 TimescaleDB 均正常运行。系统已成功验证设备遥测接入、事件驱动告警、Device Shadow desired state、RFID 入库与库存投影、REST/MQTT 负载测试、Broker 故障 outbox 缓存与恢复补发、数据库故障降级以及重复事件幂等等关键链路。

其中，异常告警链路的正常运行实测平台处理延迟为 0.70~0.77ms，满足题目要求的 `≤5s` 实时性目标；REST 负载测试 50 条请求全部成功，平均延迟 29.08ms；MQTT 负载测试 100 条发布全部成功，实际吞吐 19.70 msg/s，说明原型在本地环境下运行稳定。

故障注入方面，Broker 停止期间 3 条遥测均返回 202 并进入 outbox，`outboxPending` 从 0 增加到 3，Broker 恢复后约 9.11s 内清空为 0，并补发生成 9 条告警；TimescaleDB 停止期间告警热路径仍可生成 3 条告警；相同 `deviceId + sequence` 重复投递仅生成一组告警。故障注入结果归档于 `docs/05_evidence/run-results/fault-injection-result.json`。
