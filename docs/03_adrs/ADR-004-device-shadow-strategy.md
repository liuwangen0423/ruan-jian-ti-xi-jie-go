# ADR-004：Device Shadow 实现策略

## 状态

Accepted

## 背景

仓储设备可能处于在线、离线、弱网或升级中。平台需要保存设备最后上报状态，并允许运维人员在设备离线时提前设置期望配置。Device Shadow 可将设备状态抽象为云端可查询和可修改的状态文档。

## 决策驱动因素

- QAS-007：OTA 批量升级不中断在线设备。
- QAS-008：事件契约可演进。
- FR-004：运维修改设备 desired state。

## 可选方案

### 方案 A：仅保存设备最新遥测

- 优点：实现简单。
- 缺点：无法表达云端期望配置，离线设备无法预置升级或配置。
- 对质量属性影响：可维护性弱。

### 方案 B：reported/desired/version 影子模型

- 优点：清晰区分设备已上报状态和云端期望状态；支持离线 desired state；version 支持并发控制和审计。
- 缺点：需要处理状态合并、版本冲突和过期状态。
- 对质量属性影响：提升可维护性和可靠性。

### 方案 C：每个配置项独立命令队列

- 优点：命令语义明确。
- 缺点：查询设备整体状态困难，命令积压和状态一致性复杂。
- 对质量属性影响：运维复杂度高。

## 决策结果

选择 **方案 B**。Device Shadow 文档包含：`deviceId`、`reported`、`desired`、`version`、`updatedAt`。设备遥测更新 `reported`，运维 API 更新 `desired`，固件版本变化时发布 OTA command 事件。

## 后果

### 正面影响

- 离线设备也能接收期望状态，在线后再执行。
- 查询设备状态不必直接访问设备。
- OTA 与配置下发都可复用同一模型。

### 负面影响/权衡

- 需要处理 desired 和 reported 的差异收敛。
- 生产环境需要版本冲突检测和审计日志。

### 引入的技术债务

- 原型使用内存保存 shadow，生产应持久化到 PostgreSQL/文档库并加入版本条件更新。

## 验证方式

- 调用 `PATCH /v1/devices/{deviceId}/desired` 修改 desired state。
- 调用 `GET /v1/devices/{deviceId}/shadow` 查看版本和状态变化。
- 相关证据见 `docs/05_evidence/PoC_Report.md`。
