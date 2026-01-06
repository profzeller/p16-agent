"""Docker container status collector."""

from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

# Try to import docker, gracefully handle if not available
try:
    import docker
    DOCKER_AVAILABLE = True
except ImportError:
    DOCKER_AVAILABLE = False
    logger.warning("docker library not available")


def get_docker_client() -> Optional[Any]:
    """Get Docker client, returns None if unavailable."""
    if not DOCKER_AVAILABLE:
        return None

    try:
        return docker.from_env()
    except Exception as e:
        logger.error(f"Failed to connect to Docker: {e}")
        return None


def collect_docker_status(container_names: List[str]) -> Dict[str, Dict[str, Any]]:
    """Collect status of specified Docker containers.

    Args:
        container_names: List of container names to check

    Returns:
        Dict mapping container name to status info
    """
    client = get_docker_client()
    if client is None:
        return {name: {"status": "unknown", "error": "Docker unavailable"} for name in container_names}

    results = {}

    try:
        # Get all containers (running and stopped)
        all_containers = client.containers.list(all=True)
        container_map = {c.name: c for c in all_containers}

        for name in container_names:
            if name in container_map:
                container = container_map[name]
                status = container.status  # running, exited, paused, etc.

                result = {
                    "status": status,
                    "running": status == "running",
                }

                # Get additional info for running containers
                if status == "running":
                    try:
                        # Get container stats (non-streaming)
                        stats = container.stats(stream=False)

                        # Calculate CPU percentage
                        cpu_delta = stats["cpu_stats"]["cpu_usage"]["total_usage"] - \
                                   stats["precpu_stats"]["cpu_usage"]["total_usage"]
                        system_delta = stats["cpu_stats"]["system_cpu_usage"] - \
                                      stats["precpu_stats"]["system_cpu_usage"]

                        if system_delta > 0:
                            cpu_percent = (cpu_delta / system_delta) * 100.0
                        else:
                            cpu_percent = 0.0

                        # Memory usage
                        memory_usage = stats["memory_stats"].get("usage", 0)
                        memory_limit = stats["memory_stats"].get("limit", 1)

                        result["cpu_percent"] = round(cpu_percent, 2)
                        result["memory_used_mb"] = round(memory_usage / (1024**2), 2)
                        result["memory_limit_mb"] = round(memory_limit / (1024**2), 2)

                        # Uptime
                        import dateutil.parser
                        from datetime import datetime, timezone
                        started_at = container.attrs["State"]["StartedAt"]
                        start_time = dateutil.parser.parse(started_at)
                        uptime = datetime.now(timezone.utc) - start_time
                        result["uptime_seconds"] = int(uptime.total_seconds())

                    except Exception as e:
                        logger.debug(f"Could not get stats for {name}: {e}")

                # Get restart count
                result["restart_count"] = container.attrs["RestartCount"]

                results[name] = result
            else:
                results[name] = {"status": "not_found", "running": False}

    except Exception as e:
        logger.error(f"Error collecting Docker status: {e}")
        return {name: {"status": "error", "error": str(e)} for name in container_names}

    return results


def get_container_logs(container_name: str, tail: int = 100) -> Optional[str]:
    """Get recent logs from a container.

    Args:
        container_name: Name of the container
        tail: Number of lines to retrieve

    Returns:
        Log output as string, or None if unavailable
    """
    client = get_docker_client()
    if client is None:
        return None

    try:
        container = client.containers.get(container_name)
        logs = container.logs(tail=tail, timestamps=True)
        return logs.decode("utf-8")
    except Exception as e:
        logger.error(f"Error getting logs for {container_name}: {e}")
        return None
