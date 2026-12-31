"""Checks for the Claude plugin in claude-plugin/. Needs Python 3.8+ and Node 16+.

    python3 -m unittest discover -s mcpb -v

They hold the rules of Anthropic's plugin pre-submission checklist that can be
checked from the files alone. The developer portal's Validate button is the
real check.
"""

from __future__ import annotations

import json
import re
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_mcpb import NODE, REPO, clean_env, request

PLUGIN = REPO / "claude-plugin"
MANIFEST = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
SERVERS = json.loads((PLUGIN / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]


class PluginFilesTest(unittest.TestCase):
    def test_holds_only_readable_files_and_one_picture(self):
        names = sorted(p.relative_to(PLUGIN).as_posix() for p in PLUGIN.rglob("*") if p.is_file())
        self.assertEqual(
            names,
            [".claude-plugin/plugin.json", ".mcp.json", "LICENSE", "README.md", "icon.png",
             "server/index.js", "server/launcher.js"],
        )
        self.assertFalse([p for p in PLUGIN.rglob("*") if p.is_symlink()])

    def test_the_launcher_is_the_same_one_the_bundle_ships(self):
        def text(path):
            return path.read_bytes().replace(b"\r\n", b"\n")

        self.assertEqual(text(PLUGIN / "server" / "launcher.js"), text(REPO / "mcpb" / "server" / "launcher.js"))

    def test_the_server_command_names_one_file_in_the_plugin(self):
        self.assertEqual(SERVERS, {"heapfile": {"command": "node", "args": ["${CLAUDE_PLUGIN_ROOT}/server/index.js"]}})

    def test_manifest_has_what_the_listing_reads(self):
        self.assertRegex(MANIFEST["name"], r"^[a-z0-9][a-z0-9-]{0,62}[a-z0-9]$")
        for key in ("version", "description", "author", "license"):
            self.assertTrue(MANIFEST[key], key)
        for key in ("documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"):
            self.assertTrue(MANIFEST[key].startswith("https://"), key)
        self.assertEqual(MANIFEST["icon"], "./icon.png")

    def test_readme_is_long_enough_and_states_privacy(self):
        readme = (PLUGIN / "README.md").read_text(encoding="utf-8")
        words = re.sub(r"```.*?```", "", readme, flags=re.S).split()
        self.assertGreaterEqual(len(words), 40)
        self.assertIn("## Privacy Policy", readme)

    def test_icon_is_square_and_large(self):
        head = (PLUGIN / "icon.png").read_bytes()[:24]
        self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", head[16:24])
        self.assertEqual(width, height)
        self.assertGreaterEqual(width, 512)


@unittest.skipUnless(NODE, "node is not installed")
class PluginStartTest(unittest.TestCase):
    def test_starts_from_a_copy_of_the_plugin_folder_alone(self):
        # People who install it get only this folder.
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / "plugin"
            shutil.copytree(PLUGIN, copy)
            result = subprocess.run(
                [NODE, str(copy / "server" / "index.js")],
                input=request(1, "initialize", {"protocolVersion": "2025-06-18"}) + "\n",
                env=clean_env(HEAPFILE_MCP_PATH=str(Path(temp) / "no-app")),
                capture_output=True, encoding="utf-8", timeout=30,
            )
        info = json.loads(result.stdout.splitlines()[0])["result"]["serverInfo"]
        self.assertEqual((info["name"], info["version"]), ("heapfile", MANIFEST["version"]))


if __name__ == "__main__":
    unittest.main()
