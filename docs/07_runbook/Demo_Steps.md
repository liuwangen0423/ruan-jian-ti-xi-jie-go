# Demo Steps：课堂演示步骤手册

## 1. 启动系统

```bash
docker compose up --build
```

## 2. 查看服务健康状态

```bash
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
```

讲解点：系统包含 3 个服务、1 个 MQTT Broker、1 个 TimescaleDB，满足课程可运行原型要求。

## 3. 演示正常遥测上报

```bash
python scripts/data-gen/generate_telemetry.py --count 3 --rate 1
```

讲解点：Device Gateway 通过 REST 接收设备数据，发布 MQTT 标准化事件，体现同步 + 异步通信。

## 4. 演示异常告警

```bash
python scripts/data-gen/generate_telemetry.py --count 3 --rate 1 --abnormal
curl http://localhost:8003/v1/alerts
```

讲解点：Alert Service 异步订阅遥测事件，根据阈值生成告警和补货事件，告警中包含 `latencyMs`。

## 5. 演示 RFID 入库/出库和库存查询

```bash
python scripts/data-gen/generate_rfid.py --count 5 --direction in
curl http://localhost:8002/v1/inventory
```

讲解点：RFID 事件被 Inventory Shadow Service 消费并投影成库存视图。

## 6. 演示 Device Shadow 与 OTA desired state

```bash
curl -X PATCH http://localhost:8002/v1/devices/shelf-sensor-001/desired \
  -H "Content-Type: application/json" \
  -d '{"firmwareVersion":"1.2.0","reportIntervalSeconds":10}'

curl http://localhost:8002/v1/devices/shelf-sensor-001/shadow
```

讲解点：Device Shadow 使用 reported/desired/version 模型，修改固件版本会发布 OTA command 事件。

## 7. 演示 Broker 故障与恢复

```bash
bash scripts/fault-injection/broker_outage.sh
curl http://localhost:8001/health
```

讲解点：Broker 停止期间 Device Gateway 将事件写入 outbox；恢复后后台任务补发积压事件。

## 8. 答辩关联说明

- 容器图：`docs/02_views/Container_View.md`
- 关键 ADR：`docs/03_adrs/ADR-001-iot-access-protocol-and-broker.md`、`docs/03_adrs/ADR-005-event-driven-alert-pipeline.md`
- 质量追溯矩阵：`docs/05_evidence/QA_Traceability.md`
- PoC 与故障注入证据：`docs/05_evidence/PoC_Report.md`、`docs/05_evidence/FaultInjection.md`
