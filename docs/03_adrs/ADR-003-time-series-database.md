# ADR-003：时序数据存储选型

## 状态

Accepted

## 背景

系统需要持续写入温湿度、重量、设备状态等时间序列数据，并按仓库、设备和时间范围查询。候选方案包括 InfluxDB、TimescaleDB 和 TDengine。

## 决策驱动因素

- QAS-002：峰值消息吞吐。
- QAS-005：告警延迟度量需要保留 sensedAt、receivedAt、alertedAt。
- 课程约束：本地 Docker Compose 可运行，团队易理解。

## 可选方案

### 方案 A：InfluxDB

- 优点：时序场景成熟，写入性能好。
- 缺点：SQL 生态和关系数据联查不如 PostgreSQL 自然。
- 影响：性能强，但与库存/影子关系数据结合稍复杂。

### 方案 B：TimescaleDB

- 优点：基于 PostgreSQL，SQL 生态成熟，支持 hypertable、压缩、时间分区；课程原型易演示。
- 缺点：极端吞吐下需要批量写入、分区和集群规划。
- 影响：平衡性能、可维护性和可理解性。

### 方案 C：TDengine

- 优点：IoT 时序场景性能强，超级表模型适合设备数据。
- 缺点：团队熟悉度和课程环境可移植性不如 PostgreSQL。
- 影响：性能好，但学习和运维成本更高。

## 决策结果

选择 **TimescaleDB**。本地原型使用 `timescale/timescaledb:latest-pg16`，初始化 `telemetry_readings` hypertable；生产通过批量写入、时间分区、压缩、读写分离和保留策略扩展。

## 后果

### 正面影响

- SQL 查询和报表友好。
- 与告警、库存、影子等关系数据可以共用 PostgreSQL 生态。
- Docker Compose 易启动。

### 负面影响/权衡

- 单节点无法代表 50,000 msg/s 生产能力。
- 高吞吐写入需要批量缓冲和连接池。

### 引入的技术债务

- 原型直接写入数据库，没有实现批量写入器、压缩策略和数据保留策略。

## 验证方式

- `libs/db/migrations/001_init.sql` 创建 hypertable。
- `apps/service-a` 写入 telemetry。
- `docs/05_evidence/LoadTest_Report.md` 记录本地压测边界与生产扩展方案。
