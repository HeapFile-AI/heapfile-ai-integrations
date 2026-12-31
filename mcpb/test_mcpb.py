"""Checks for the MCPB bundle. Needs Python 3.8+ and Node 16+.

    python3 -m unittest discover -s mcpb -v
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(ROOT))

import build  # noqa: E402

def real_node():
    # Windows version managers put a node.cmd shim on PATH, which cuts multi-line
    # arguments short. Ask it where the real program is.
    found = shutil.which("node")
    if not found:
        return None
    return subprocess.run(
        [found, "-p", "process.execPath"], capture_output=True, encoding="utf-8", timeout=30, check=True,
    ).stdout.strip()


NODE = real_node()
MANIFEST = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
SERVER = json.loads((REPO / "server.json").read_text(encoding="utf-8"))
DOWNLOAD_URL = "https://heapfile.com/download.html"

# Stands in for HeapFileMCP: reports the environment it was given, echoes each
# line, and exits with code 7 once its input closes.
FAKE_SERVER = """
const keys = ["HEAPFILE_PROFILE", "HEAPFILE_DATA_DIR", "HEAPFILE_MCP_BACKGROUND_RUNTIME",
  "HEAPFILE_MCP_TOOL_SURFACE", "PYTHONUTF8"];
process.stdout.write(JSON.stringify({ env: Object.fromEntries(keys.map((k) => [k, process.env[k] || null])) }) + "\\n");
process.stdin.on("data", (chunk) => process.stdout.write(chunk));
process.stdin.on("end", () => { process.stderr.write("fake server done\\n"); process.exitCode = 7; });
"""


def request(ident, method, params=None):
    return json.dumps({"jsonrpc": "2.0", "id": ident, "method": method, "params": params or {}})


def clean_env(**extra):
    env = {key: value for key, value in os.environ.items() if not key.startswith("HEAPFILE_")}
    env.update(extra)
    return env


class BundleTest(unittest.TestCase):
    def test_bundle_is_reproducible_and_holds_only_the_launcher(self):
        first, second = build.bundle_bytes(), build.bundle_bytes()
        self.assertEqual(first, second)
        with zipfile.ZipFile(io.BytesIO(first)) as archive:
            self.assertEqual(
                sorted(archive.namelist()),
                ["LICENSE", "icon.png", "manifest.json", "server/index.js", "server/launcher.js"],
            )
            for name in archive.namelist():
                if not name.endswith(".png"):
                    self.assertNotIn(b"\r\n", archive.read(name), name)

    def test_manifest_points_at_files_in_the_bundle(self):
        for key in ("manifest_version", "name", "version", "description", "author", "server"):
            self.assertIn(key, MANIFEST)
        self.assertEqual(MANIFEST["server"]["type"], "node")
        self.assertIn(MANIFEST["server"]["entry_point"], build.ENTRIES)
        self.assertEqual(MANIFEST["server"]["mcp_config"]["args"], ["${__dirname}/server/index.js"])
        self.assertIn(MANIFEST["icon"], build.ENTRIES)

    def test_registry_entry_matches_the_built_file(self):
        (package,) = SERVER["packages"]
        self.assertEqual(package["registryType"], "mcpb")
        self.assertEqual(package["transport"], {"type": "stdio"})
        self.assertNotIn("registryBaseUrl", package)
        self.assertEqual(SERVER["version"], MANIFEST["version"])
        self.assertEqual(
            package["identifier"],
            "https://github.com/HeapFile-AI/heapfile-ai-integrations/releases/download/"
            f"mcpb-v{MANIFEST['version']}/{build.BUNDLE_NAME}",
        )
        self.assertIn("mcp", package["identifier"])
        self.assertLessEqual(len(SERVER["description"]), 100)
        self.assertEqual(
            package["fileSha256"],
            hashlib.sha256(build.bundle_bytes()).hexdigest(),
            "server.json fileSha256 is stale: run python3 mcpb/build.py and copy the new value",
        )

    def test_release_files_do_not_break_gemini_installs(self):
        # Gemini CLI takes a release's only asset, or one named for the platform,
        # as the extension archive and cannot unpack an .mcpb.
        with tempfile.TemporaryDirectory() as out:
            digest = build.build(Path(out))
            names = sorted(path.name for path in Path(out).iterdir())
            self.assertEqual(names, ["heapfile.mcpb", "heapfile.mcpb.sha256"])
            self.assertFalse([n for n in names if re.match(r"(darwin|linux|win32)\.", n)])
            self.assertTrue((Path(out) / "heapfile.mcpb.sha256").read_text().startswith(digest))


@unittest.skipUnless(NODE, "node is not installed")
class LauncherTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        with zipfile.ZipFile(io.BytesIO(build.bundle_bytes())) as archive:
            archive.extractall(self.temp / "extension")
        self.server_dir = self.temp / "extension" / "server"

    def node(self, args, stdin="", **env):
        return subprocess.run(
            [NODE, *args], input=stdin, env=clean_env(**env), capture_output=True,
            encoding="utf-8", timeout=30,
        )

    def script(self, source):
        launcher = json.dumps(str(self.server_dir / "launcher.js"))
        return f"const launcher = require({launcher});\n{source}"

    def replies(self, result):
        return {m.get("id"): m for m in map(json.loads, result.stdout.splitlines())}

    def test_missing_app_says_where_to_download_it(self):
        lines = [
            request(1, "initialize", {"protocolVersion": "2025-06-18"}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            request(2, "tools/list"),
            request(3, "tools/call", {"name": "heapfile_install_help", "arguments": {}}),
            request(4, "resources/list"),
            "not json",
            request(5, "tools/call", {"name": "remember"}),
        ]
        result = self.node(
            [str(self.server_dir / "index.js")], "\n".join(lines) + "\n",
            HEAPFILE_MCP_PATH=str(self.temp / "nothing-here"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        replies = self.replies(result)
        self.assertEqual(replies[1]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(replies[1]["result"]["serverInfo"]["version"], MANIFEST["version"])
        self.assertIn(DOWNLOAD_URL, replies[1]["result"]["instructions"])
        self.assertEqual([t["name"] for t in replies[2]["result"]["tools"]], ["heapfile_install_help"])
        self.assertIn(DOWNLOAD_URL, replies[3]["result"]["content"][0]["text"])
        self.assertEqual(replies[4]["error"]["code"], -32601)
        self.assertEqual(replies[None]["error"]["code"], -32700)
        self.assertEqual(replies[5]["error"]["code"], -32602)
        self.assertEqual(len(replies), 6, "a notification must not be answered")
        self.assertIn(DOWNLOAD_URL, result.stderr)

    def test_relay_passes_messages_settings_and_exit_code(self):
        fake = self.temp / "fake.js"
        fake.write_text(FAKE_SERVER, encoding="utf-8")
        source = self.script(
            f"launcher.relay(process.execPath, [{json.dumps(str(fake))}], "
            f"launcher.serverEnv(process.env, {json.dumps(str(self.temp))}), () => process.exit(99));"
        )
        sent = request(1, "tools/call", {"text": "caf\u00e9 " + "x" * 200_000})
        result = self.node(["-e", source], sent + "\n")
        self.assertEqual(result.returncode, 7, result.stderr)
        first, echoed = result.stdout.splitlines()
        self.assertEqual(echoed, sent)
        self.assertEqual(
            json.loads(first)["env"],
            {
                "HEAPFILE_PROFILE": "personal",
                "HEAPFILE_DATA_DIR": str(self.temp / ".heapfile" / "profiles" / "personal"),
                "HEAPFILE_MCP_BACKGROUND_RUNTIME": "0",
                "HEAPFILE_MCP_TOOL_SURFACE": "core",
                "PYTHONUTF8": "1",
            },
        )
        self.assertIn("fake server done", result.stderr)

    def test_settings_already_chosen_are_kept(self):
        source = self.script(
            "const env = launcher.serverEnv({ HEAPFILE_PROFILE: 'full', HEAPFILE_MCP_TOOL_SURFACE: 'full' }, 'h');\n"
            "console.log(JSON.stringify(env));"
        )
        env = json.loads(self.node(["-e", source]).stdout)
        self.assertEqual(env["HEAPFILE_MCP_TOOL_SURFACE"], "full")
        self.assertNotIn("HEAPFILE_DATA_DIR", env)

    def test_server_that_cannot_start_is_explained(self):
        source = self.script(
            "launcher.relay(process.argv[1], [], process.env, "
            "(code) => launcher.serveHelp(launcher.couldNotStart(code), { version: '1' }));"
        )
        result = self.node(
            ["-e", source, str(self.temp / "gone")], request(1, "initialize") + "\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        instructions = self.replies(result)[1]["result"]["instructions"]
        self.assertIn("could not start (ENOENT)", instructions)
        self.assertIn(DOWNLOAD_URL, instructions)

    def test_closing_the_client_stops_a_server_that_ignores_it(self):
        fake = self.temp / "stubborn.js"
        fake.write_text("setInterval(() => {}, 1000);", encoding="utf-8")
        source = self.script(
            f"launcher.relay(process.execPath, [{json.dumps(str(fake))}], process.env, () => process.exit(99));"
        )
        proc = subprocess.Popen([NODE, "-e", source], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, env=clean_env())
        timer = threading.Timer(25, proc.kill)
        timer.start()
        self.addCleanup(timer.cancel)
        threading.Event().wait(1)
        proc.stdin.close()
        self.assertEqual(proc.wait(timeout=30), 1)
        self.assertTrue(timer.is_alive(), "the launcher did not stop on its own")

    def test_where_the_installed_app_is_looked_for(self):
        source = self.script(
            """
const find = (platform, present, env = {}, chosen = null) =>
  launcher.findServer({ platform, env, home: platform === "win32" ? "C:\\\\Users\\\\a" : "/Users/a",
    exists: (p) => present.includes(p), installDir: () => chosen });
const usual = "C:\\\\Users\\\\a\\\\AppData\\\\Local\\\\Programs\\\\HeapFile\\\\MCP\\\\HeapFileMCP.exe";
const moved = "D:\\\\Apps\\\\HeapFile\\\\MCP\\\\HeapFileMCP.exe";
const inApp = "/HeapFile.app/Contents/Resources/HeapFileMCP/HeapFileMCP";
console.log(JSON.stringify([
  find("win32", [usual]) === usual,
  find("win32", [moved], {}, "D:\\\\Apps\\\\HeapFile\\\\") === moved,
  find("win32", []),
  find("darwin", ["/Applications" + inApp]) === "/Applications" + inApp,
  find("darwin", ["/Users/a/Applications" + inApp]) === "/Users/a/Applications" + inApp,
  find("darwin", []),
  find("linux", [usual]),
  find("win32", [usual], { HEAPFILE_MCP_PATH: "X:\\\\gone.exe" }),
]));
"""
        )
        result = self.node(["-e", source])
        self.assertEqual(
            json.loads(result.stdout or "null"),
            [True, True, None, True, True, None, None, None],
            result.stderr,
        )


if __name__ == "__main__":
    unittest.main()
