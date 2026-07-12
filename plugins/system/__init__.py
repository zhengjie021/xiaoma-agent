"""
系统工具插件 — 磁盘/内存/CPU/进程
"""
from xiaoma.plugin_base import PluginBase, ToolDef
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path


class SystemToolsPlugin(PluginBase):
    name = "system"
    description = "系统工具：查看磁盘、内存、CPU、进程信息"
    version = "1.0"

    def get_tools(self):
        return [
            ToolDef(name="disk_usage", description="查看磁盘使用情况", parameters={}),
            ToolDef(name="memory_usage", description="查看内存使用情况", parameters={}),
            ToolDef(name="cpu_load", description="查看CPU负载", parameters={}),
            ToolDef(name="process_count", description="查看进程数", parameters={}),
            ToolDef(name="uptime", description="查看系统运行时间", parameters={}),
        ]

    def execute(self, name, params=None):
        return getattr(self, f"_{name}")()

    def _disk_usage(self):
        du = shutil.disk_usage("/")
        pct = du.used / du.total * 100
        return f"💾 磁盘: {du.used//1e9:.0f}G/{du.total//1e9:.0f}G ({pct:.0f}%)"

    def _memory_usage(self):
        meminfo = Path("/proc/meminfo")
        if meminfo.exists():
            lines = meminfo.read_text().splitlines()
            total = int([l for l in lines if l.startswith("MemTotal:")][0].split()[1]) // 1024
            avail = int([l for l in lines if l.startswith("MemAvailable:")][0].split()[1]) // 1024
        elif platform.system() == "Windows":
            try:
                result = subprocess.run(
                    ["powershell", "-NoProfile", "-Command",
                     "$os=Get-CimInstance Win32_OperatingSystem; "
                     "'{0},{1}' -f $os.TotalVisibleMemorySize,$os.FreePhysicalMemory"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                total_kb, free_kb = [int(v) for v in result.stdout.strip().split(",", 1)]
                total = total_kb // 1024
                avail = free_kb // 1024
            except Exception:
                return "内存: 当前系统读取失败"
        else:
            return "内存: 当前系统不支持"
        used = total - avail
        return f"🧠 内存: {used}M/{total}M ({used/total*100:.0f}%)"

    def _cpu_load(self):
        cores = os.cpu_count() or 1
        if hasattr(os, "getloadavg"):
            load = os.getloadavg()
            return f"⚡ CPU负载: {load[0]:.2f}/{cores}核 (1min)"
        if platform.system() == "Windows":
            try:
                result = subprocess.run(
                    ["wmic", "cpu", "get", "loadpercentage", "/value"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                for line in result.stdout.splitlines():
                    if line.startswith("LoadPercentage="):
                        return f"⚡ CPU负载: {line.split('=', 1)[1]}%/{cores}核"
            except Exception:
                pass
        return f"⚡ CPU核心: {cores}核 (当前系统不支持负载读取)"

    def _process_count(self):
        proc = Path("/proc")
        if proc.exists():
            count = sum(1 for item in proc.iterdir() if item.name.isdigit())
        elif platform.system() == "Windows":
            try:
                result = subprocess.run(
                    ["tasklist", "/fo", "csv", "/nh"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                count = len([line for line in result.stdout.splitlines() if line.strip()])
            except Exception:
                return "进程数: 当前系统读取失败"
        else:
            return "进程数: 当前系统不支持"
        return f"📋 进程数: {count}"

    def _uptime(self):
        uptime = Path("/proc/uptime")
        if uptime.exists():
            up = float(uptime.read_text().split()[0])
        elif platform.system() == "Windows":
            try:
                result = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToFileTimeUtc()"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                boot_filetime = int(result.stdout.strip())
                boot_unix = (boot_filetime / 10_000_000) - 11644473600
                up = time.time() - boot_unix
            except Exception:
                return "运行时间: 当前系统读取失败"
        else:
            return "运行时间: 当前系统不支持"
        days = int(up // 86400)
        hours = int((up % 86400) // 3600)
        return f"⏱ 运行: {days}天{hours}小时"
