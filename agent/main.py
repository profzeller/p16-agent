"""P16 Agent - FastAPI application for GPU server metrics."""

import time
from datetime import datetime, timezone
from typing import Dict, Any, List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import SERVICES
from .collectors.system import collect_system_metrics
from .collectors.gpu import collect_gpu_metrics
from .collectors.docker import collect_docker_status
from .collectors.services import collect_service_health

# Track agent start time for uptime calculation
START_TIME = time.time()

app = FastAPI(
    title="P16 Agent",
    description="Metrics collection agent for P16 GPU servers",
    version=__version__,
)

# Enable CORS for dashboard access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> Dict[str, Any]:
    """Basic health check endpoint."""
    system = collect_system_metrics()

    return {
        "status": "healthy",
        "hostname": system["hostname"],
        "agent_version": __version__,
        "uptime_seconds": int(time.time() - START_TIME),
    }


@app.get("/metrics")
async def metrics() -> Dict[str, Any]:
    """Full metrics endpoint - system, GPU, and services."""

    # Collect all metrics
    system = collect_system_metrics()
    gpu = collect_gpu_metrics()
    services = await collect_service_health()

    # Get Docker status for service containers
    container_names = [s["container_name"] for s in SERVICES.values()]
    docker_status = collect_docker_status(container_names)

    # Merge Docker status into service info
    for service in services:
        service_config = SERVICES.get(service["name"])
        if service_config:
            container_name = service_config["container_name"]
            container_info = docker_status.get(container_name, {})
            service["container_status"] = container_info.get("status", "unknown")
            if "uptime_seconds" in container_info:
                service["uptime_seconds"] = container_info["uptime_seconds"]

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "hostname": system["hostname"],
        "ip": system["ip"],
        "system": {
            "cpu_percent": system["cpu_percent"],
            "memory_used_gb": system["memory_used_gb"],
            "memory_total_gb": system["memory_total_gb"],
            "memory_percent": system["memory_percent"],
            "disk_used_gb": system["disk_used_gb"],
            "disk_total_gb": system["disk_total_gb"],
            "disk_percent": system["disk_percent"],
            "uptime_seconds": system["uptime_seconds"],
        },
        "gpu": gpu,
        "services": services,
    }


@app.get("/services")
async def services() -> Dict[str, List[Dict[str, Any]]]:
    """List all services with their status."""
    service_health = await collect_service_health()

    return {
        "services": [
            {
                "name": s["name"],
                "port": s["port"],
                "status": s["status"],
                "installed": s.get("installed", False),
            }
            for s in service_health
        ]
    }


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint with basic info."""
    return {
        "name": "P16 Agent",
        "version": __version__,
        "docs": "/docs",
        "endpoints": ["/health", "/metrics", "/services"],
    }
