# View Consistency Check：视图一致性检查报告

| 检查项 | 视图 A | 视图 B/合约/代码 | 是否一致 | 说明 |
|---|---|---|---|---|
| Device Gateway 是否出现 | Container_View | Deployment_View、apps/service-a | 是 | 容器、部署和代码目录均存在 |
| Inventory Shadow 是否出现 | Container_View | Deployment_View、apps/service-b | 是 | 负责库存投影和 Device Shadow |
| Alert Service 是否出现 | Container_View | Deployment_View、apps/service-c | 是 | 负责告警和补货事件 |
| MQTT Broker 是否出现 | Context/Container | Deployment、docker-compose | 是 | 本地 Mosquitto，生产 Broker 集群 |
| TimescaleDB 是否出现 | Container | Deployment、docker-compose、ADR-003 | 是 | 本地单节点，生产分区/集群演进 |
| 遥测上报流程 | Dynamic_Views | OpenAPI service-a、telemetry schema | 是 | `POST /v1/telemetry` 对应 `telemetry-normalized.v1` |
| RFID 流程 | Dynamic_Views | OpenAPI service-a、rfid schema | 是 | `POST /v1/rfid-scans` 对应 `rfid-scan.v1` |
| 告警流程 | Dynamic_Views | service-c OpenAPI、alert schema | 是 | `GET /v1/alerts` 与 `alert-triggered.v1` 对齐 |
| Device Shadow 流程 | Dynamic_Views | service-b OpenAPI、shadow schemas | 是 | desired 更新后发布 shadow/OTA 事件 |
| 离线缓存流程 | Dynamic_Views | ADR-002、service-a outbox | 是 | Broker 不可用时写 JSONL outbox |
| OTA 决策 | Component_View | ADR-007、ota-command schema | 是 | 通过 desired state 触发 OTA command |
| 安全决策 | Context/Deployment | ADR-006、OpenAPI securitySchemes | 是 | 原型 HMAC，生产 mTLS + ACL |
| 质量追溯 | All Views | QA_Traceability | 是 | 每个 QAS 均映射 ADR、视图、证据 |

## 结论

当前视图之间的服务名称、接口名称、事件名称和 ADR 编号保持一致。需要注意的是，本地原型未真实实现生产级 Broker 集群、mTLS 和真实 OTA 固件烧录，这些差异已在部署视图、风险清单和技术债务中说明。
