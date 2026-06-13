# 物联网智能仓储管理系统架构原型

本项目对应《软件体系结构》课程期末大作业 **选题二：物联网智能仓储管理系统**。目标不是实现完整仓储业务系统，而是用一个可运行原型证明关键架构决策：IoT 设备接入、事件驱动告警、设备影子、边缘离线缓存、时序数据存储和 OTA 控制面。

## 1. 项目概览

业务场景：某物流公司需要统一接入仓库货架传感器、AGV 机器人、RFID 扫码设备，实现库存实时可视化、异常预警、自动补货触发和出入库流程自动化。

核心质量目标：

| 质量属性 | 目标 |
|---|---|
| 可伸缩性 | 目标架构支持 10,000+ 设备接入、50,000 msg/s 峰值吞吐 |
| 可靠性 | 设备或边缘节点离线时本地缓存，网络恢复后断点续传 |
| 实时性 | 异常从感知到告警推送 ≤ 5s |
| 安全性 | 设备双向认证，防止伪造设备接入 |
| 可维护性 | 支持 OTA 批量升级，不影响在线设备 |

## 2. 目录结构

```text
project-root/
├── docs/                  # 架构文档体系，按课程 Phase 1~5 组织
├── contracts/             # OpenAPI 与事件 JSON Schema
├── scripts/               # 数据生成、负载测试、故障注入脚本
├── apps/                  # 3 个可运行服务
├── libs/                  # 公共代码与基础设施配置
├── docker-compose.yml     # 一键启动本地原型
├── Makefile               # 常用命令快捷方式
└── README.md
```

## 3. 可运行服务

| 服务 | 端口 | 职责 | 体现的架构要求 |
|---|---:|---|---|
| Device Gateway Service (`apps/service-a`) | 8001 | 接收遥测和 RFID，校验设备身份，发布 MQTT 事件，离线 outbox 缓存 | MQTT 接入、边缘缓存、断点续传、安全校验 |
| Inventory Shadow Service (`apps/service-b`) | 8002 | 订阅遥测/RFID，维护库存投影和 Device Shadow，下发 OTA desired state | Device Shadow、库存可视化、OTA 控制面 |
| Alert Service (`apps/service-c`) | 8003 | 订阅遥测事件，生成异常告警和补货事件，记录告警延迟 | 事件驱动告警、≤5s 实时性验证 |

基础设施：

- MQTT Broker：Eclipse Mosquitto
- 时序数据库：TimescaleDB

## 4. 快速启动

前置条件：安装 Docker Desktop。

```bash
docker compose up --build
```

健康检查：

```bash
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
```

如果没有 `make`，可以直接使用 `docker compose` 命令；如果有 `make`，可使用：

```bash
make up
make health
make demo-telemetry
make demo-alert
```

## 5. 演示链路

### 5.1 正常遥测上报

```bash
curl -X POST http://localhost:8001/v1/telemetry \
  -H "Content-Type: application/json" \
  -H "X-Device-Id: shelf-sensor-001" \
  -H "X-Device-Signature: demo-signature" \
  -d '{"deviceId":"shelf-sensor-001","warehouseId":"wh-001","temperature":22.5,"humidity":45.1,"weight":80.0,"sensedAt":"2026-06-08T10:00:00Z","sequence":1}'
```

### 5.2 异常告警链路

```bash
curl -X POST http://localhost:8001/v1/telemetry \
  -H "Content-Type: application/json" \
  -H "X-Device-Id: shelf-sensor-001" \
  -H "X-Device-Signature: demo-signature" \
  -d '{"deviceId":"shelf-sensor-001","warehouseId":"wh-001","temperature":45.0,"humidity":45.1,"weight":80.0,"sensedAt":"2026-06-08T10:00:00Z","sequence":2}'

curl http://localhost:8003/v1/alerts
```

### 5.3 Device Shadow 与 OTA desired state

```bash
curl -X PATCH http://localhost:8002/v1/devices/shelf-sensor-001/desired \
  -H "Content-Type: application/json" \
  -d '{"firmwareVersion":"1.2.0","reportIntervalSeconds":10}'

curl http://localhost:8002/v1/devices/shelf-sensor-001/shadow
```

## 6. 交付物索引

- Phase 1：架构驱动因素：[docs/01_adf/](docs/01_adf/)
- Phase 2：架构视图与 ADR：[docs/02_views/](docs/02_views/)、[docs/03_adrs/](docs/03_adrs/)
- Phase 3：架构评估：[docs/04_evaluation/](docs/04_evaluation/)
- Phase 4：验证证据：[docs/05_evidence/](docs/05_evidence/)
- Phase 5：架构演进：[docs/06_evolution/](docs/06_evolution/)
- 运行手册：[docs/07_runbook/](docs/07_runbook/)
- OpenAPI 合约：[contracts/openapi/](contracts/openapi/)
- 事件合约：[contracts/events/](contracts/events/)

## 7. 原型边界

本原型用于课程架构验证，不包含完整前端大屏、真实 AGV 路径规划、真实 RFID 设备驱动、真实固件烧录、生产级 Kubernetes 部署或完整 WMS/ERP 对接。这些内容在 [docs/06_evolution/Evolution_Roadmap.md](docs/06_evolution/Evolution_Roadmap.md) 中作为后续演进项说明。
