from pathlib import Path
import unittest

from xiaoma.config import Config
from xiaoma.plugin_loader import PluginLoader


class SmokeTests(unittest.TestCase):
    def test_default_config_resolves_values(self):
        config = Config()
        self.assertEqual(config.get("name"), "XiaoMa Agent")
        self.assertEqual(config.get("loop.max_turns"), 20)

    def test_builtin_plugins_load(self):
        loader = PluginLoader([Path("plugins")])
        loader.load_all()
        tool_names = {tool.name for tool in loader.all_tools}
        self.assertIn("disk_usage", tool_names)
        self.assertIn("read_file", tool_names)
        self.assertIn("http_get", tool_names)

    def test_system_tools_do_not_crash(self):
        loader = PluginLoader([Path("plugins")])
        loader.load_all()
        for tool in ["disk_usage", "memory_usage", "cpu_load", "process_count", "uptime"]:
            result = loader.execute(tool, {})
            self.assertIsInstance(result, str)
            self.assertTrue(result)


if __name__ == "__main__":
    unittest.main()
