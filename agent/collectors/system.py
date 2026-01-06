"""System metrics collector - CPU, RAM, disk."""

import psutil
import socket
from typing import Dict, Any


def get_local_ip() -> str:
    """Get the local IP address of this machine."""
    try:
        # Connect to a public IP to get our local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "unknown"


def collect_system_metrics() -> Dict[str, Any]:
    """Collect system metrics: CPU, memory, disk, uptime."""

    # CPU
    cpu_percent = psutil.cpu_percent(interval=0.1)

    # Memory
    memory = psutil.virtual_memory()
    memory_used_gb = round(memory.used / (1024**3), 2)
    memory_total_gb = round(memory.total / (1024**3), 2)

    # Disk (root partition)
    disk = psutil.disk_usage("/")
    disk_used_gb = round(disk.used / (1024**3), 2)
    disk_total_gb = round(disk.total / (1024**3), 2)

    # Uptime
    boot_time = psutil.boot_time()
    import time
    uptime_seconds = int(time.time() - boot_time)

    # Hostname and IP
    hostname = socket.gethostname()
    ip = get_local_ip()

    return {
        "hostname": hostname,
        "ip": ip,
        "cpu_percent": cpu_percent,
        "memory_used_gb": memory_used_gb,
        "memory_total_gb": memory_total_gb,
        "memory_percent": round(memory.percent, 1),
        "disk_used_gb": disk_used_gb,
        "disk_total_gb": disk_total_gb,
        "disk_percent": round(disk.percent, 1),
        "uptime_seconds": uptime_seconds,
    }
