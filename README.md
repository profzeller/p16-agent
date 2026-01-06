# P16 Agent

> Part of the [P16 GPU Server](https://github.com/profzeller/p16-server-setup) ecosystem

Lightweight metrics collection agent for P16 GPU servers. Collects system, GPU, and service health metrics and exposes them via HTTP API.

## Features

- System metrics (CPU, RAM, disk)
- GPU metrics via nvidia-smi (temp, VRAM, utilization, power)
- Docker container status
- AI service health checks (Ollama, vLLM, Chatterbox, ComfyUI, Video)
- REST API for easy integration with monitoring dashboards

## Quick Start

```bash
git clone https://github.com/profzeller/p16-agent.git
cd p16-agent
docker compose up -d
```

Or install via server-setup menu (option 8 → Monitoring Agent).

## API Endpoints

### GET /health
Basic agent health check.

```bash
curl http://localhost:9100/health
```

```json
{
  "status": "healthy",
  "hostname": "gpu-server-01",
  "agent_version": "1.0.0",
  "uptime_seconds": 3600
}
```

### GET /metrics
Full system and service metrics.

```bash
curl http://localhost:9100/metrics
```

```json
{
  "timestamp": "2026-01-06T12:34:56Z",
  "hostname": "gpu-server-01",
  "ip": "192.168.1.100",
  "system": {
    "cpu_percent": 25.5,
    "memory_used_gb": 12.4,
    "memory_total_gb": 64.0,
    "disk_used_gb": 450,
    "disk_total_gb": 1000,
    "uptime_seconds": 86400
  },
  "gpu": {
    "name": "NVIDIA RTX 4090 Laptop GPU",
    "driver_version": "550.54.14",
    "temperature_c": 65,
    "utilization_percent": 75,
    "memory_used_gb": 12.5,
    "memory_total_gb": 16.0,
    "power_draw_w": 150,
    "power_limit_w": 200
  },
  "services": [
    {
      "name": "ollama",
      "port": 11434,
      "status": "healthy",
      "container_status": "running",
      "response_time_ms": 45
    }
  ]
}
```

### GET /services
List detected services with status.

```bash
curl http://localhost:9100/services
```

```json
{
  "services": [
    {"name": "ollama", "port": 11434, "status": "healthy", "installed": true},
    {"name": "vllm", "port": 8000, "status": "stopped", "installed": true},
    {"name": "chatterbox", "port": 8100, "status": "not_installed", "installed": false}
  ]
}
```

## Configuration

Environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `AGENT_PORT` | 9100 | Port to listen on |
| `SERVICES_DIR` | /opt/gpu-services | Where to look for installed services |

## Port

- `9100` - Metrics API

## Requirements

- Docker with NVIDIA Container Toolkit
- NVIDIA GPU with driver 525+

## License

MIT
