# validation.py
from .constants import ALLOWED_CPU_MEMORY

def validate_ecs_task_config(app_config: dict):
    cpu = app_config.get("total_task_cpu")
    memory = app_config.get("total_task_memory")
    app_name = app_config.get("name", "Unknown")

    if (cpu, memory) not in ALLOWED_CPU_MEMORY:
        raise ValueError(
            f"App '{app_name}' has invalid CPU/Memory configuration: cpu={cpu}, memory={memory}"
        )
