"""AI service health checker."""

import os
import time
import asyncio
from typing import Dict, Any, List, Optional
import logging

import httpx

from ..config import SERVICES, SERVICES_DIR, HEALTH_CHECK_TIMEOUT

logger = logging.getLogger(__name__)


def is_service_installed(service_name: str) -> bool:
    """Check if a service is installed by looking for its directory."""
    service_config = SERVICES.get(service_name)
    if not service_config:
        return False

    service_dir = os.path.join(SERVICES_DIR, service_config["dir_name"])
    return os.path.isdir(service_dir)


async def check_service_health(service_name: str) -> Dict[str, Any]:
    """Check health of a single service.

    Returns:
        Dict with status, response_time_ms, and any additional details
    """
    service_config = SERVICES.get(service_name)
    if not service_config:
        return {"status": "unknown", "error": "Unknown service"}

    installed = is_service_installed(service_name)

    port = service_config["port"]
    health_endpoint = service_config["health_endpoint"]
    url = f"http://localhost:{port}{health_endpoint}"

    result = {
        "name": service_name,
        "port": port,
        "installed": installed,
    }

    if not installed:
        result["status"] = "not_installed"
        return result

    try:
        start_time = time.time()

        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=HEALTH_CHECK_TIMEOUT)

        response_time_ms = int((time.time() - start_time) * 1000)

        if response.status_code == 200:
            result["status"] = "healthy"
            result["response_time_ms"] = response_time_ms

            # Try to parse response for additional details
            try:
                data = response.json()
                result["details"] = _extract_service_details(service_name, data)
            except Exception:
                pass
        else:
            result["status"] = "unhealthy"
            result["response_time_ms"] = response_time_ms
            result["http_status"] = response.status_code

    except httpx.ConnectError:
        result["status"] = "stopped"
        result["error"] = "Connection refused"
    except httpx.TimeoutException:
        result["status"] = "unhealthy"
        result["error"] = "Timeout"
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)

    return result


def _extract_service_details(service_name: str, data: Dict) -> Dict[str, Any]:
    """Extract relevant details from service health response."""
    details = {}

    if service_name == "ollama":
        # Ollama returns list of models at /api/tags
        if "models" in data:
            details["models_loaded"] = [m.get("name") for m in data.get("models", [])]

    elif service_name == "vllm":
        # vLLM /health response
        if "model" in data:
            details["model"] = data["model"]

    elif service_name == "chatterbox":
        # Chatterbox /health response
        details["model_loaded"] = data.get("model_loaded", False)
        details["cuda_available"] = data.get("cuda_available", False)

    elif service_name == "comfyui":
        # ComfyUI /system_stats response
        if "vram" in data:
            details["vram_used_gb"] = round(data["vram"].get("used", 0) / (1024**3), 2)

    elif service_name == "video":
        # Video server /health response
        details["model_loaded"] = data.get("model_loaded", False)
        if "vram_used_gb" in data:
            details["vram_used_gb"] = data["vram_used_gb"]

    return details


async def collect_service_health() -> List[Dict[str, Any]]:
    """Check health of all known services.

    Returns:
        List of service status dicts
    """
    tasks = [check_service_health(name) for name in SERVICES.keys()]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    services = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            service_name = list(SERVICES.keys())[i]
            services.append({
                "name": service_name,
                "status": "error",
                "error": str(result),
            })
        else:
            services.append(result)

    return services


def collect_service_health_sync() -> List[Dict[str, Any]]:
    """Synchronous wrapper for collect_service_health."""
    return asyncio.run(collect_service_health())
