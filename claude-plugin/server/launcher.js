"use strict";

// Starts the MCP server of the installed HeapFile app and passes MCP messages
// through to it. The bundle holds no HeapFile code. When the app is missing it
// answers MCP itself, so the person is told where to get it instead of only
// seeing "server disconnected".

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const readline = require("node:readline");
const { execFileSync, spawn } = require("node:child_process");

const DOWNLOAD_URL = "https://heapfile.com/download.html";
const UNINSTALL_KEY =
  "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{8F7A320F-E406-4B85-A588-C4B1B83D68EE}_is1";
const PROTOCOL_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
const STUB_TOOL = "heapfile_install_help";

const NOT_INSTALLED =
  "HeapFile is not installed on this computer, so its memory tools are not available yet. " +
  `Download it free from ${DOWNLOAD_URL}, install it, then quit and reopen this AI app.`;

function couldNotStart(code) {
  return (
    `HeapFile is installed, but its local server could not start (${code}). ` +
    `Update or reinstall it from ${DOWNLOAD_URL}, then quit and reopen this AI app.`
  );
}

function isFile(candidate) {
  try {
    return fs.statSync(candidate).isFile();
  } catch {
    return false;
  }
}

// The folder the Windows installer recorded, for people who changed it.
function registeredInstallDir(env) {
  try {
    const reg = path.win32.join(env.SystemRoot || "C:\\Windows", "System32", "reg.exe");
    const output = execFileSync(reg, ["query", UNINSTALL_KEY, "/v", "InstallLocation"], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
      timeout: 5000,
      windowsHide: true
    });
    const match = output.match(/InstallLocation\s+REG_SZ\s+(.+?)\s*$/m);
    return match ? match[1] : null;
  } catch {
    return null;
  }
}

// Where the installed app keeps its MCP server. HEAPFILE_MCP_PATH, when set,
// is the only place looked at.
function findServer({
  platform = process.platform,
  env = process.env,
  home = os.homedir(),
  exists = isFile,
  installDir = registeredInstallDir
} = {}) {
  if (env.HEAPFILE_MCP_PATH) {
    return exists(env.HEAPFILE_MCP_PATH) ? env.HEAPFILE_MCP_PATH : null;
  }
  if (platform === "win32") {
    const local = env.LOCALAPPDATA || path.win32.join(home, "AppData", "Local");
    const usual = path.win32.join(local, "Programs", "HeapFile", "MCP", "HeapFileMCP.exe");
    if (exists(usual)) return usual;
    const chosen = installDir(env);
    if (!chosen) return null;
    const registered = path.win32.join(chosen, "MCP", "HeapFileMCP.exe");
    return exists(registered) ? registered : null;
  }
  if (platform === "darwin") {
    const inApp = ["HeapFile.app", "Contents", "Resources", "HeapFileMCP", "HeapFileMCP"];
    const candidates = [
      path.posix.join("/Applications", ...inApp),
      path.posix.join(home, "Applications", ...inApp)
    ];
    return candidates.find(exists) || null;
  }
  return null;
}

// The same settings HeapFile's own setup writes into an AI app's config, so this
// server shares one memory with the desktop app. Values already set win.
function serverEnv(base = process.env, home = os.homedir()) {
  const env = { ...base };
  const fill = (key, value) => {
    if (!env[key]) env[key] = value;
  };
  fill("HEAPFILE_PROFILE", "personal");
  fill("HEAPFILE_MCP_BACKGROUND_RUNTIME", "0");
  fill("HEAPFILE_MCP_TOOL_SURFACE", "core");
  fill("PYTHONUTF8", "1");
  if (env.HEAPFILE_PROFILE === "personal") {
    fill("HEAPFILE_DATA_DIR", path.join(home, ".heapfile", "profiles", "personal"));
  }
  return env;
}

// A very small MCP server with one tool that says how to get HeapFile.
function serveHelp(message, { version, input = process.stdin, output = process.stdout, find = findServer } = {}) {
  process.stderr.write(`[heapfile] ${message}\n`);
  const send = (body) => output.write(`${JSON.stringify({ jsonrpc: "2.0", ...body })}\n`);
  const lines = readline.createInterface({ input, crlfDelay: Infinity, terminal: false });

  lines.on("line", (line) => {
    if (!line.trim()) return;
    let request;
    try {
      request = JSON.parse(line);
    } catch {
      send({ id: null, error: { code: -32700, message: "Parse error" } });
      return;
    }
    if (!request || typeof request !== "object" || Array.isArray(request)) {
      send({ id: null, error: { code: -32600, message: "Invalid request" } });
      return;
    }
    const { id, method, params } = request;
    // Notifications and replies need no answer.
    if (id === undefined || typeof method !== "string") return;

    if (method === "initialize") {
      const asked = params && params.protocolVersion;
      send({
        id,
        result: {
          protocolVersion: PROTOCOL_VERSIONS.includes(asked) ? asked : "2025-06-18",
          capabilities: { tools: {} },
          serverInfo: { name: "heapfile", title: "HeapFile", version },
          instructions: message
        }
      });
    } else if (method === "ping") {
      send({ id, result: {} });
    } else if (method === "tools/list") {
      send({
        id,
        result: {
          tools: [
            {
              name: STUB_TOOL,
              title: "How to set up HeapFile",
              description: message,
              inputSchema: { type: "object", properties: {} },
              annotations: { readOnlyHint: true, openWorldHint: false }
            }
          ]
        }
      });
    } else if (method === "tools/call") {
      if (!params || params.name !== STUB_TOOL) {
        send({ id, error: { code: -32602, message: "Unknown tool" } });
        return;
      }
      const installedSince = message === NOT_INSTALLED && find();
      const text = installedSince
        ? "HeapFile is installed now. Quit and reopen this AI app to load its memory tools."
        : message;
      send({ id, result: { content: [{ type: "text", text }] } });
    } else {
      send({ id, error: { code: -32601, message: "Method not found" } });
    }
  });
}

// Claude Desktop may run this file in its own Node runtime, where stdin and
// stdout are not handles a child can inherit, so the bytes are piped through.
function relay(command, args, env, onStartFailure) {
  let child;
  let started = false;
  const failed = (error) => {
    if (!started) onStartFailure((error && error.code) || "unknown error");
  };
  try {
    child = spawn(command, args, { env, stdio: ["pipe", "pipe", "pipe"], windowsHide: true });
  } catch (error) {
    failed(error);
    return null;
  }

  child.on("error", failed);
  child.once("spawn", () => {
    started = true;
    // A closed pipe on either side ends the session; it is not a crash.
    child.stdin.on("error", () => {});
    process.stdout.on("error", () => child.kill());
    child.stdout.pipe(process.stdout, { end: false });
    child.stderr.pipe(process.stderr, { end: false });
    process.stdin.pipe(child.stdin);
    // The server should exit when its input closes. Do not leave it behind if not.
    process.stdin.once("end", () => setTimeout(() => child.kill(), 5000).unref());
    for (const signal of ["SIGINT", "SIGTERM"]) {
      process.once(signal, () => child.kill(signal));
    }
  });
  child.once("close", (code) => {
    if (!started) return;
    process.stdin.unpipe(child.stdin);
    process.stdin.destroy();
    process.exitCode = code === null ? 1 : code;
  });
  return child;
}

function main({ version = "0.0.0" } = {}) {
  const server = findServer();
  if (!server) {
    serveHelp(NOT_INSTALLED, { version });
    return;
  }
  relay(server, [], serverEnv(), (code) => serveHelp(couldNotStart(code), { version }));
}

module.exports = {
  DOWNLOAD_URL,
  NOT_INSTALLED,
  STUB_TOOL,
  couldNotStart,
  findServer,
  main,
  relay,
  serveHelp,
  serverEnv
};
