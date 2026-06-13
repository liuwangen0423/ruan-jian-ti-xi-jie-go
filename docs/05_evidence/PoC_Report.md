# PoC Report：关键风险概念验证报告

> 本报告记录课程原型在本机 Docker Compose 环境中的关键 PoC 验证结果。运行结果已归档到 `docs/05_evidence/run-results/smoke-test-result.json`。

## PoC-001：事件驱动异常告警链路是否满足 ≤5s

### 验证的架构假设

- 对应 ADR：ADR-005 事件驱动告警流水线。
- 假设：Device Gateway 发布标准化遥测事件后，Alert Service 可异步订阅并在 5 秒内生成告警。
- 对应 QAS：QAS-005。

### 实验设计

- 环境：Docker Compose 本地环境。
- 方法：通过 `scripts/data-gen/smoke_test.py` 发送一条异常遥测，等待 Alert Service 生成告警。
- 验证标准：告警结果中 `latencyMs <= 5000`。
- 延迟口径：`latencyMs = alertedAt - platformReceivedAt`，即平台接收到遥测后到生成告警的处理延迟；同时记录 `sensorToAlertLatencyMs` 作为端到端观测值。

### 实验过程

```powershell
docker compose up
python scripts/data-gen/smoke_test.py
```

关键代码：

- `apps/service-a/main.py`：接收遥测并发布 `events.telemetry.normalized.v1`。
- `apps/service-c/main.py`：订阅遥测事件，执行阈值规则，生成 `latencyMs`。
- `contracts/events/alert-triggered.v1.json`：定义告警事件契约。

### 结果数据

| 告警类型 | severity | latencyMs | sensorToAlertLatencyMs | 目标 |
|---|---|---:|---:|---:|
| temperature_high | critical | 0.70 ms | 2.46 ms | ≤ 5000 ms |
| humidity_high | warning | 0.76 ms | 2.52 ms | ≤ 5000 ms |
| weight_low | warning | 0.77 ms | 2.53 ms | ≤ 5000 ms |

其他结果：

| 指标 | 结果 | 目标 |
|---|---|---|
| telemetryAccepted | true | true |
| alertsGenerated | true | true |
| alertLatencyPass | true | true |
| traceId | `276cda0b-0aed-4181-b52a-ef3b6d577b45` | 可追踪 |

### 结论

- 结论：**Pass**。
- 说明：系统成功生成 `temperature_high`、`humidity_high`、`weight_low` 三类告警，平台告警处理延迟 `latencyMs` 为 0.70~0.77ms，远低于 5s 目标。
- 对架构决策的影响：ADR-005 的事件驱动告警流水线在本地原型中得到验证；遥测入口先发布 MQTT 事件、数据库写入后置，有助于降低告警热路径延迟。

## PoC-002：Device Shadow 与 OTA desired state 控制面

### 验证的架构假设

- 对应 ADR：ADR-004 Device Shadow 实现策略、ADR-007 OTA 批量升级策略。
- 假设：运维人员修改 desired state 后，系统能保存 desired/version，并发布 shadow desired 与 OTA command 事件。
- 对应 QAS：QAS-007。

### 实验设计

- 环境：Docker Compose 本地环境。
- 方法：通过 `scripts/data-gen/smoke_test.py` 调用 Device Shadow desired API，再查询 shadow。
- 验证标准：shadow 中 desired 包含目标固件版本，version 增加。

### 实验过程

```powershell
python scripts/data-gen/smoke_test.py
```

也可以单独执行：

```powershell
python scripts/data-gen/update_shadow.py
```

关键代码：

- `apps/service-b/main.py`：`patch_desired` 更新 desired state 并发布 `events.shadow.desired.v1`、`events.ota.command.v1`。
- `contracts/events/shadow-desired.v1.json`：定义 desired state 事件契约。
- `contracts/events/ota-command.v1.json`：定义 OTA command 事件契约。

### 结果数据

| 指标 | 实测结果 | 目标 |
|---|---|---|
| shadowDesiredUpdated | true | true |
| desired.firmwareVersion | `1.2.0` | `1.2.0` |
| desired.reportIntervalSeconds | 10 | 10 |
| shadow.version | 8 | 大于 0 |

### 结论

- 结论：**Pass**。
- 说明：Device Shadow 的 `desired` 状态成功更新，固件版本和上报间隔均写入 shadow；该结果证明 OTA 控制面可以通过 desired state 驱动。
- 后续行动：生产阶段补充真实固件签名、分片下载、校验和回滚。

## PoC-003：Broker 故障下 outbox 缓存与恢复补发

### 验证的架构假设

- 对应 ADR：ADR-002 Edge 与云端职责划分。
- 假设：Broker 不可用时 Device Gateway 仍接收遥测并写入 outbox，Broker 恢复后自动补发。
- 对应 QAS：QAS-003、QAS-004。

### 实验设计

- 环境：Docker Compose 本地环境。
- 方法：停止 `mqtt-broker`，继续发送遥测，查看 `outboxPending`；恢复 Broker 后检查积压下降。
- 验证标准：故障期间 API 返回 202 且 `queuedInOutbox=true`；恢复后 `outboxPending` 减少。

### 实验过程

```powershell
docker compose stop mqtt-broker
python scripts/data-gen/generate_telemetry.py --count 3 --rate 1
curl.exe http://127.0.0.1:8001/health
docker compose start mqtt-broker
Start-Sleep -Seconds 5
curl.exe http://127.0.0.1:8001/health
```

关键代码：

- `libs/common/outbox.py`：JSONL 文件 outbox。
- `apps/service-a/main.py`：`publish_or_spool` 和 `flush_outbox_loop`。

### 结果数据

故障注入结果已归档到 `docs/05_evidence/run-results/fault-injection-result.json`，本轮运行时间为 `2026-06-08T15:08:01.961754Z`；重复事件幂等性在基础设施恢复后通过独立确认补充写入同一结果文件。

| 指标 | 当前验证结果 | 目标 |
|---|---|---|
| outbox 代码 | Pass：JSONL outbox 可追加、统计、批量 drain 与失败回队 | 可缓存 |
| 恢复补发代码 | Pass：失败项及未发送项整体回队，恢复后后台补发 | 不丢未发送事件 |
| 故障期间 API | Pass：Broker 停止后 3 次 `POST /v1/telemetry` 均返回 `202`，且 `queuedInOutbox=true` | 202 |
| outboxPending 变化 | Pass：`outboxPending` 从 `0 -> 3 -> 0`，Broker 恢复后积压清空 | 故障时增加，恢复后减少 |
| Broker 恢复耗时 | Pass：恢复并清空 outbox 用时约 `9.11s` | 可恢复且可观测 |
| 恢复后业务效果 | Pass：3 条故障期间遥测恢复后生成 9 条告警（每条遥测触发 3 类告警） | 补发后消费者可处理 |

### 结论

- 结论：**Pass**。
- 说明：Broker 停止期间，Device Gateway 健康接口显示 `mqttConnected=false`，但遥测入口仍可返回 `202` 并将事件写入 outbox；Broker 恢复后 `mqttConnected=true`、`outboxPending=0`，说明积压事件已被后台补发。
- 对架构决策的影响：ADR-002 的 Edge/outbox 缓存策略和 ADR-005 的消费者幂等处理在本地 Docker Compose 原型中得到验证；该证据支撑 QAS-003 和 QAS-004。
- 注意：故障期间告警的 `latencyMs` 包含 Broker 停止与恢复等待时间，因此不用于 QAS-005 的正常链路 ≤5s 判断；QAS-005 仍以 PoC-001 的正常运行链路为准。
