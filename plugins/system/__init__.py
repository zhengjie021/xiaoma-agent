"""
系统工具插件 — 磁盘/内存/CPU/进程
"""
from xiaoma.plugin_base import PluginBase, ToolDef
import os
import shutil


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
        with open("/proc/meminfo") as f:
            lines = f.readlines()
        total = int([l for l in lines if l.startswith("MemTotal:")][0].split()[1]) // 1024
        avail = int([l for l in lines if l.startswith("MemAvailable:")][0].split()[1]) // 1024
        used = total - avail
        return f"🧠 内存: {used}M/{total}M ({used/total*100:.0f}%)"

    def _cpu_load(self):
        load = os.popen("cat /proc/loadavg").read().strip().split()[:3]
        cores = os.cpu_count() or 1
        return f"⚡ CPU负载: {load[0]}/{cores}核 (1min)"

    def _process_count(self):
        count = len(os.listdir("/proc")) - 2
        return f"📋 进程数: {count}"

    def _uptime(self):
        up = float(open("/proc/uptime").read().split()[0])
        days = int(up // 86400)
        hours = int((up % 86400) // 3600)
        return f"⏱ 运行: {days}天{hours}小时"
