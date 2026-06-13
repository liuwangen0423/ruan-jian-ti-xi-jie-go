# LoadTest Report：负载测试报告

## 1. 测试目标

验证本地原型的 REST 遥测接入链路、基础吞吐和延迟趋势，并说明与目标架构 50,000 msg/s 的关系。

> 注意：课程本地原型不伪称单机达到 50,000 msg/s。该指标作为目标生产架构容量，通过 Broker 集群、消费者水平扩展、批量写入和数据库分区实现。

## 2. 测试工具与脚本路径

| 脚本 | 用途 | 状态 |
|---|---|---|
| `scripts/load-test/run_rest_load.py` | 通过 service-a REST 入口发送遥测，统计吞吐和延迟 | 已执行 |
| `scripts/load-test/run_mqtt_load.py` | 直接向 MQTT topic 发布标准化遥测事件，验证 Broker 与消费者链路 | 已执行 |
| `scripts/data-gen/smoke_test.py` | 端到端功能冒烟测试 | 已执行 |

## 3. 测试环境

| 项目 | 值 |
|---|---|
| 部署方式 | Docker Compose 本地单机 |
| Broker | 单节点 Mosquitto |
| 数据库 | 单节点 TimescaleDB |
| 服务实例 | service-a/service-b/service-c 各 1 个 |
| 测试日期 | 2026-06-08、2026-06-09 |
| 运行结果归档 | `docs/05_evidence/run-results/load-rest-result.json`、`docs/05_evidence/run-results/load-mqtt-result.json`、`docs/05_evidence/run-results/smoke-test-result.json` |

## 4. 测试场景

| 场景 | 命令 | 目标 |
|---|---|---|
| REST 正常负载 | `python scripts/load-test/run_rest_load.py --count 50 --rate 10` | 验证 REST 接入稳定、失败数为 0 |
| MQTT 正常负载 | `python scripts/load-test/run_mqtt_load.py --count 100 --rate 20` | 验证 Broker 发布链路稳定、接近目标发送速率 |
| 冒烟测试 | `python scripts/data-gen/smoke_test.py` | 验证健康检查、告警、Shadow、RFID、库存链路 |

## 5. 性能指标结果

| 场景 | count | 目标 rate | 实际吞吐 msg/s | 失败数 | 平均延迟 ms | P95 ms | P99 ms | 结论 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| REST 正常负载 | 50 | 10 | 7.72 | 0 | 29.08 | 43.57 | 44.13 | Pass：无失败，延迟稳定 |
| MQTT 正常负载 | 100 | 20 | 19.70 | 0 | - | - | - | Pass：Broker 发布链路接近目标速率 |
| 冒烟测试-告警 | 1 | - | - | 0 | 0.70~0.77 | - | - | Pass：告警延迟远低于 5s |

## 6. 与质量属性目标对比

| QAS | 目标 | 本地验证方式 | 当前结论 |
|---|---|---|---|
| QAS-001 | 10,000+ 设备接入 | 使用脚本生成唯一 sequence 的设备遥测，验证接入和事件链路 | Partial：本地证明接入模式，生产需 Broker 集群 |
| QAS-002 | 50,000 msg/s | 本地 REST/MQTT 压测验证低并发趋势，生产目标依赖集群扩展 | Partial：不作为单机达成结论 |
| QAS-005 | 告警 ≤5s | 冒烟测试中查询 `latencyMs` | Pass：实测 0.70~0.77ms |

## 7. 瓶颈定位与优化建议

| 可能瓶颈 | 现象 | 优化建议 |
|---|---|---|
| REST 单实例 | 吞吐低于目标 rate | 增加 service-a 实例，使用 API Gateway/LB |
| Broker 单节点 | 高并发时可能积压 | 使用 EMQX/HiveMQ 集群和 topic 分区 |
| 数据库单条写入 | 高并发写入变慢 | 批量写入、连接池、hypertable 分区、压缩 |
| 告警消费者单实例 | 告警延迟上升 | 增加 Alert Service 消费者实例，按 topic/key 分区 |
| outbox 补发过快 | 恢复后冲击 Broker | 设置补发速率限制和优先级 |

## 8. 结论

本地原型在 50 条、目标 10 msg/s 的 REST 压测下无失败，平均延迟 29.08ms，P95 为 43.57ms，P99 为 44.13ms；在 100 条、目标 20 msg/s 的 MQTT 发布测试下，实际吞吐为 19.70 msg/s，说明 Broker 发布链路稳定。该结果证明原型链路稳定可运行，但不代表生产 50,000 msg/s 目标已经在单机环境达成。生产目标需通过 Broker 集群、消费者水平扩展、数据库批量写入和分区策略实现。
