"""
System tools: read-only status checks + dangerous power actions.
Power actions (shutdown/restart) are marked dangerous=True and will be
gated behind explicit user confirmation by the registry/orchestrator.
"""
import os
import platform
import subprocess
import psutil

from app.tools.registry import registry


@registry.register(
    "get_system_status",
    "Get current CPU usage, RAM usage, disk usage, and battery status.",
    {"type": "object", "properties": {}, "additionalProperties": False},
)
async def get_system_status():
    battery = psutil.sensors_battery()
    return {
        "platform": platform.platform(),
        "cpu_percent": psutil.cpu_percent(interval=0.3),
        "memory": dict(psutil.virtual_memory()._asdict()),
        "disk": dict(psutil.disk_usage("/")._asdict()),
        "battery_percent": battery.percent if battery else None,
        "battery_plugged": battery.power_plugged if battery else None,
    }


@registry.register(
    "list_processes",
    "List the top running processes by memory usage.",
    {
        "type": "object",
        "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10}},
        "additionalProperties": False,
    },
)
async def list_processes(limit: int = 10):
    procs = []
    for p in psutil.process_iter(["pid", "name", "memory_percent"]):
        try:
            procs.append(p.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda x: x.get("memory_percent") or 0, reverse=True)
    return procs[:limit]


@registry.register(
    "open_application",
    "Open a desktop application by name (e.g. 'calculator', 'notepad', 'firefox').",
    {
        "type": "object",
        "properties": {"app_name": {"type": "string"}},
        "required": ["app_name"],
        "additionalProperties": False,
    },
)
async def open_application(app_name: str):
    system = platform.system()
    try:
        if system == "Windows":
            os.startfile(app_name)  # type: ignore[attr-defined]
        elif system == "Darwin":
            subprocess.Popen(["open", "-a", app_name])
        else:
            subprocess.Popen([app_name])
        return {"opened": app_name}
    except Exception as e:
        raise RuntimeError(f"Could not open '{app_name}': {e}")


@registry.register(
    "shutdown_system",
    "Shut down the computer. DANGEROUS: requires user confirmation.",
    {"type": "object", "properties": {}, "additionalProperties": False},
    dangerous=True,
)
async def shutdown_system():
    system = platform.system()
    if system == "Windows":
        subprocess.Popen(["shutdown", "/s", "/t", "5"])
    elif system == "Darwin":
        subprocess.Popen(["osascript", "-e", 'tell app "System Events" to shut down'])
    else:
        subprocess.Popen(["shutdown", "-h", "+0"])
    return {"status": "shutdown_initiated"}


@registry.register(
    "restart_system",
    "Restart the computer. DANGEROUS: requires user confirmation.",
    {"type": "object", "properties": {}, "additionalProperties": False},
    dangerous=True,
)
async def restart_system():
    system = platform.system()
    if system == "Windows":
        subprocess.Popen(["shutdown", "/r", "/t", "5"])
    elif system == "Darwin":
        subprocess.Popen(["osascript", "-e", 'tell app "System Events" to restart'])
    else:
        subprocess.Popen(["shutdown", "-r", "+0"])
    return {"status": "restart_initiated"}


@registry.register(
    "run_shell_command",
    "Execute an arbitrary shell command. DANGEROUS: requires user confirmation. "
    "Use only for simple, explainable commands; never for destructive one-liners.",
    {
        "type": "object",
        "properties": {"command": {"type": "string"}},
        "required": ["command"],
        "additionalProperties": False,
    },
    dangerous=True,
)
async def run_shell_command(command: str):
    result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
    return {"stdout": result.stdout[-4000:], "stderr": result.stderr[-2000:], "returncode": result.returncode}
