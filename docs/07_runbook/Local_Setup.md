# Local Setup：本地环境启动指南

## 1. 前置条件

- Docker Desktop
- Bash 或 PowerShell 终端
- 可选：Python 3.10+，用于直接运行脚本
- 可选：make，Windows 没有 make 时可直接执行等价命令

## 2. 一键启动

在项目根目录执行：

```bash
docker compose up --build
```

如果 Windows 环境中出现 Docker BuildKit session header 相关错误，可改用：

```bash
DOCKER_BUILDKIT=0 docker compose up --build -d
```

启动后应看到 5 个容器：

- `warehouse-mqtt-broker`
- `warehouse-timescaledb`
- `warehouse-service-a`
- `warehouse-service-b`
- `warehouse-service-c`

## 3. 健康检查

```bash
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
```

预期：三个接口都返回 `status: ok`。如果 `mqttConnected` 短暂为 false，可等待 3~5 秒后重试。

## 4. 停止系统

```bash
docker compose down
```

如需清空数据库卷：

```bash
docker compose down -v
```

## 5. 常见问题

| 问题 | 处理方式 |
|---|---|
| 端口 1883/5432/8001/8002/8003 被占用 | 修改 `docker-compose.yml` 的宿主机端口映射 |
| TimescaleDB 初始化较慢 | 等待数据库启动完成，服务会在连接失败时降级运行 |
| `make` 不可用 | 直接执行 README 中的 `docker compose` 和 `curl` 命令 |
| MQTT 暂时未连接 | 等待 Broker 启动，或查看 `docker compose logs mqtt-broker` |
| 告警未出现 | 发送 `temperature > 35`、`humidity > 80` 或 `weight < 5` 的异常遥测 |
| BuildKit session header 报错 | 使用 `DOCKER_BUILDKIT=0 docker compose up --build -d` |
| 本机运行 MQTT 负载脚本缺少 `paho` | 先执行 `python -m pip install -r requirements.txt` |
