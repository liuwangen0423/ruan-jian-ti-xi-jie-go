# Quality Scenarios：质量属性场景清单

## QAS-001：大规模设备接入

| 要素 | 描述 |
|---|---|
| 刺激源 | 新仓库上线和已有仓库设备扩容 |
| 刺激 | 10,000+ 货架传感器、RFID、AGV 网关同时连接平台 |
| 环境 | 生产环境，Broker 集群正常运行，云端服务可水平扩展 |
| 制品 | MQTT Broker、Device Gateway、设备认证模块 |
| 响应 | 系统维持连接，按 topic 和仓库分区接收遥测，不阻塞告警链路 |
| 响应度量 | 10,000+ 设备保持连接；连接建立失败率 < 1%；单设备心跳丢失可观测 |

**关联 ADR**：ADR-001、ADR-002、ADR-006  
**优先级**：Must Have

## QAS-002：峰值消息吞吐

| 要素 | 描述 |
|---|---|
| 刺激源 | 开仓盘点、批量上架、设备重连补发 |
| 刺激 | 遥测与 RFID 事件峰值达到 50,000 msg/s |
| 环境 | 生产高峰期，消息量短时间升高 |
| 制品 | MQTT Broker、事件消费者、TimescaleDB 写入层 |
| 响应 | Broker 分区转发，消费者水平扩展，数据库批量写入并按时间分区 |
| 响应度量 | 目标架构 50,000 msg/s；本地原型记录 100/500/1000 msg/s 趋势，错误率 < 1% |

**关联 ADR**：ADR-001、ADR-003、ADR-005  
**优先级**：Must Have

## QAS-003：边缘离线缓存

| 要素 | 描述 |
|---|---|
| 刺激源 | 仓库网络中断或 Broker 不可用 |
| 刺激 | 设备继续产生遥测，边缘节点无法连接云端 Broker |
| 环境 | 网络异常，设备和边缘节点仍可本地通信 |
| 制品 | Device Gateway、JSONL outbox、事件 envelope |
| 响应 | Device Gateway 将事件写入本地 outbox，健康接口显示积压数量 |
| 响应度量 | Broker 不可用时 API 仍返回 202；事件不丢失；outbox 积压可查询 |

**关联 ADR**：ADR-001、ADR-002  
**优先级**：Must Have

## QAS-004：网络恢复后断点续传

| 要素 | 描述 |
|---|---|
| 刺激源 | 网络恢复或 Broker 重新启动 |
| 刺激 | Device Gateway 重新连接 Broker |
| 环境 | outbox 中已有未发送事件 |
| 制品 | Device Gateway、MQTT Broker、消费者幂等处理 |
| 响应 | 系统按 sequence 补发 outbox 事件，消费者忽略重复 sequence |
| 响应度量 | 恢复后 outbox 逐步清空；事件 sequence 连续；重复事件不产生重复告警 |

**关联 ADR**：ADR-002、ADR-005  
**优先级**：Must Have

## QAS-005：异常告警端到端 ≤ 5s

| 要素 | 描述 |
|---|---|
| 刺激源 | 货架温度、湿度或重量传感器 |
| 刺激 | 温度超过阈值、湿度超过阈值或重量低于补货阈值 |
| 环境 | 正常运行或轻度高峰，Broker 和告警服务可用 |
| 制品 | MQTT 事件、Alert Service、告警仓储 |
| 响应 | Alert Service 异步消费遥测、执行规则、发布告警和补货事件 |
| 响应度量 | alert.latencyMs ≤ 5000；P95 告警延迟 ≤ 5s |

**关联 ADR**：ADR-005  
**优先级**：Must Have

## QAS-006：设备安全接入

| 要素 | 描述 |
|---|---|
| 刺激源 | 未注册设备或攻击者 |
| 刺激 | 伪造 deviceId 发送遥测或 RFID 事件 |
| 环境 | 生产接入边界，Broker 暴露给仓库网络 |
| 制品 | 设备认证模块、Broker ACL、证书管理 |
| 响应 | 拒绝无效证书或签名的设备请求，并记录审计日志 |
| 响应度量 | 无效签名请求返回 401；生产 mTLS 校验证书链和 ACL topic 权限 |

**关联 ADR**：ADR-006  
**优先级**：Must Have

## QAS-007：OTA 批量升级不中断在线设备

| 要素 | 描述 |
|---|---|
| 刺激源 | 运维工程师 |
| 刺激 | 将一批设备 desired firmwareVersion 修改为新版本 |
| 环境 | 设备部分在线，部分离线，仓库业务运行中 |
| 制品 | Inventory Shadow Service、Device Shadow、OTA command 事件 |
| 响应 | 系统按批次发布升级命令，离线设备只记录 desired state，在线设备灰度升级 |
| 响应度量 | 单批次不超过 10%；失败设备可回滚；在线业务 API 不受影响 |

**关联 ADR**：ADR-004、ADR-007  
**优先级**：Should Have

## QAS-008：事件契约可演进

| 要素 | 描述 |
|---|---|
| 刺激源 | 新增传感器类型或业务字段 |
| 刺激 | 遥测事件需要增加 CO2、震动、门磁等字段 |
| 环境 | 多服务订阅同一类事件，旧消费者仍在运行 |
| 制品 | JSON Schema、事件 topic、消费者反序列化逻辑 |
| 响应 | 新字段以可选字段加入 v1；破坏性变更使用 v2 topic 和 Schema |
| 响应度量 | 旧消费者不报错；Schema 校验通过；Breaking Change Log 记录迁移策略 |

**关联 ADR**：ADR-005、ADR-004  
**优先级**：Should Have
