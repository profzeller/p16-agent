"""GPU metrics collector using pynvml (NVIDIA Management Library)."""

from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

# Try to import pynvml, gracefully handle if not available
try:
    import pynvml
    NVML_AVAILABLE = True
except ImportError:
    NVML_AVAILABLE = False
    logger.warning("pynvml not available, GPU metrics will be limited")


def collect_gpu_metrics() -> Optional[Dict[str, Any]]:
    """Collect GPU metrics using NVIDIA Management Library.

    Returns None if no GPU is available or NVML fails.
    """
    if not NVML_AVAILABLE:
        return _fallback_nvidia_smi()

    try:
        pynvml.nvmlInit()

        # Get first GPU (P16 has one GPU)
        handle = pynvml.nvmlDeviceGetHandleByIndex(0)

        # GPU name
        name = pynvml.nvmlDeviceGetName(handle)
        if isinstance(name, bytes):
            name = name.decode("utf-8")

        # Driver version
        driver_version = pynvml.nvmlSystemGetDriverVersion()
        if isinstance(driver_version, bytes):
            driver_version = driver_version.decode("utf-8")

        # CUDA version
        cuda_version = pynvml.nvmlSystemGetCudaDriverVersion_v2()
        cuda_version_str = f"{cuda_version // 1000}.{(cuda_version % 1000) // 10}"

        # Temperature
        temperature = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)

        # Utilization
        utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
        gpu_utilization = utilization.gpu

        # Memory
        memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
        memory_used_gb = round(memory_info.used / (1024**3), 2)
        memory_total_gb = round(memory_info.total / (1024**3), 2)

        # Power
        try:
            power_draw = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000  # Convert mW to W
            power_limit = pynvml.nvmlDeviceGetPowerManagementLimit(handle) / 1000
        except pynvml.NVMLError:
            power_draw = None
            power_limit = None

        # Fan speed (may not be available on all GPUs)
        try:
            fan_speed = pynvml.nvmlDeviceGetFanSpeed(handle)
        except pynvml.NVMLError:
            fan_speed = None

        pynvml.nvmlShutdown()

        result = {
            "name": name,
            "driver_version": driver_version,
            "cuda_version": cuda_version_str,
            "temperature_c": temperature,
            "utilization_percent": gpu_utilization,
            "memory_used_gb": memory_used_gb,
            "memory_total_gb": memory_total_gb,
            "memory_percent": round((memory_info.used / memory_info.total) * 100, 1),
        }

        if power_draw is not None:
            result["power_draw_w"] = round(power_draw, 1)
            result["power_limit_w"] = round(power_limit, 1)

        if fan_speed is not None:
            result["fan_speed_percent"] = fan_speed

        return result

    except Exception as e:
        logger.error(f"Error collecting GPU metrics via NVML: {e}")
        return _fallback_nvidia_smi()


def _fallback_nvidia_smi() -> Optional[Dict[str, Any]]:
    """Fallback to nvidia-smi command if pynvml fails."""
    import subprocess

    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,driver_version,temperature.gpu,utilization.gpu,memory.used,memory.total,power.draw,power.limit",
                "--format=csv,noheader,nounits"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            return None

        parts = result.stdout.strip().split(", ")
        if len(parts) < 6:
            return None

        return {
            "name": parts[0].strip(),
            "driver_version": parts[1].strip(),
            "temperature_c": int(parts[2].strip()),
            "utilization_percent": int(parts[3].strip()),
            "memory_used_gb": round(float(parts[4].strip()) / 1024, 2),
            "memory_total_gb": round(float(parts[5].strip()) / 1024, 2),
            "power_draw_w": round(float(parts[6].strip()), 1) if len(parts) > 6 else None,
            "power_limit_w": round(float(parts[7].strip()), 1) if len(parts) > 7 else None,
        }

    except Exception as e:
        logger.error(f"Error collecting GPU metrics via nvidia-smi: {e}")
        return None
