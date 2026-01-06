"""Configuration for P16 Agent."""

import os

# Agent settings
AGENT_PORT = int(os.getenv("AGENT_PORT", "9100"))
SERVICES_DIR = os.getenv("SERVICES_DIR", "/opt/gpu-services")

# Service definitions with their health endpoints
SERVICES = {
    "ollama": {
        "port": 11434,
        "health_endpoint": "/api/tags",
        "container_name": "ollama",
        "dir_name": "local-ollama-server",
    },
    "vllm": {
        "port": 8000,
        "health_endpoint": "/health",
        "container_name": "vllm",
        "dir_name": "local-vllm-server",
    },
    "chatterbox": {
        "port": 8100,
        "health_endpoint": "/health",
        "container_name": "chatterbox",
        "dir_name": "local-chatterbox-server",
    },
    "comfyui": {
        "port": 8188,
        "health_endpoint": "/system_stats",
        "container_name": "comfyui",
        "dir_name": "local-comfyui-server",
        "api_port": 8189,  # API wrapper port
    },
    "video": {
        "port": 8200,
        "health_endpoint": "/health",
        "container_name": "video",
        "dir_name": "local-video-server",
    },
}

# Health check timeout in seconds
HEALTH_CHECK_TIMEOUT = 5
