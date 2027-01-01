# HeapFile

**Memory for the AI you already use. Free on your computer.**

You explain your project to an AI. The chat ends. Tomorrow you explain it all again.

HeapFile fixes that. It saves your decisions, notes and next steps on your own computer, not just in one chat. A new session asks for the part it needs and picks up from there.

**[Download HeapFile](https://heapfile.com/download.html?utm_source=github&utm_medium=readme)** for Windows or Mac, with no account needed. Linux needs a free account.

[![A finished conversation copied as a local handoff in HeapFile Workspaces. Real product screen with demo data.](assets/workspaces-handoff.png)](https://heapfile.com/features.html?utm_source=github&utm_medium=readme)

## What you get

- **Memory.** Save what you decided and why. Ask for it next month and see where it came from.
- **Workspaces.** Open a project, ask about it in plain words, and pick up the conversation later.
- **Works with the AI apps you have.** Claude Desktop, Claude Code, Codex, GitHub Copilot CLI, Gemini CLI and VS Code. You pick which ones.
- **Orbit.** Lets your AI work in your apps while you watch. You approve first. Sending, paying and signing in stay with you.
- **Meeting Assist.** Writes down decisions and who promised what. It is off until you turn it on.
- **Local AI.** For work you want to keep off the internet, HeapFile also works with AI that runs on your own computer.

## Free and paid

Everything that runs on your computer is free on every plan. Cloud functions and app connectors are the paid part. HeapFile does not include a subscription to Claude, ChatGPT or any other AI service.

## Where your data is

What HeapFile remembers is saved on your computer by default. When you use an online AI, the company behind it receives what goes into that chat, including anything HeapFile gives it.

## Get started

1. [Download HeapFile](https://heapfile.com/download.html?utm_source=github&utm_medium=readme) and run the installer. It installs for your user only.
2. Connect your AI app with the [setup guide](https://heapfile.com/docs.html?utm_source=github&utm_medium=readme).
3. Work as usual. In a new session, ask what was decided last time.

Questions: [FAQ](https://heapfile.com/faq.html?utm_source=github&utm_medium=readme) and [support](https://heapfile.com/support.html?utm_source=github&utm_medium=readme). For a problem with the files in this repository, open an issue here.

## Claude Desktop extension

`heapfile.mcpb` adds HeapFile's free local memory to Claude Desktop without editing any settings file.

1. Install the [HeapFile app](https://heapfile.com/download.html?utm_source=github&utm_medium=mcpb) on Windows or Mac.
2. Download [heapfile.mcpb](https://github.com/HeapFile-AI/heapfile-ai-integrations/releases/download/mcpb-v1.1.0/heapfile.mcpb). In Claude Desktop, open **Settings > Extensions > Advanced settings**, click **Install Extension…** and choose the file. In newer versions, **Extensions** is under **Settings > Desktop app**: click **Manage** next to it.

The extension is a small launcher, not the app. It starts the memory server inside the installed app, and if the app is missing it says where to get it. If HeapFile's own setup already connected Claude Desktop, you do not need the extension.

## Claude Code and Cowork plugin

[claude-plugin](claude-plugin/) packages the same launcher as a Claude plugin, for Claude Code and for Cowork sessions that run on your computer. Claude chat does not start local servers. It is not listed in Anthropic's directory.

## Antigravity plugin

[antigravity-plugin](antigravity-plugin/) connects Google Antigravity to HeapFile's hosted MCP service, which is a paid cloud function. The free HeapFile app can connect Antigravity on your computer without it. It is not listed in Antigravity's Marketplace.

## Cursor and Grok Build plugin

The plugin at the root of this repository ([.cursor-plugin/plugin.json](.cursor-plugin/plugin.json)) starts the free local memory server inside the installed HeapFile app. It needs no account and no paid plan.

1. Install the [HeapFile app](https://heapfile.com/download.html?utm_source=github&utm_medium=cursor) and Node.js.
2. Add the plugin in your app, then start a new session.
3. Ask for `heapfile_status` to confirm it is running.

The plugin does not use the paid hosted service. It is not listed in the Cursor or Grok marketplace.

## What this repository is

The HeapFile app is not open source. This repository is the public integration package for HeapFile. It holds manifests, onboarding guidance, brand images, an OAuth reference to HeapFile's hosted MCP service (a paid cloud function), and the small MIT-licensed launcher that starts the free local server of the installed app, shipped in [mcpb](mcpb/) and [claude-plugin](claude-plugin/). It contains no HeapFile runtime, Brain implementation, storage code, private prompts, credentials, client secret, compiled executable, or lifecycle hook.

## Supported discovery paths

- **Cursor and Grok Build web** can use the same direct MCP configuration. See setup below. Each client needs its own sign-in. This package does not establish a marketplace listing.
- **Gemini CLI gallery:** `gemini-extension.json` is at the repository root. Gallery discovery additionally requires the `gemini-cli-extension` GitHub topic and a matching release tag.
- **Official MCP Registry:** `server.json` lists the free local server as an MCPB package and the same remote Streamable HTTP server. Publishing requires namespace ownership authentication and is separate from building this repository.
- **GitHub Copilot:** Copilot CLI can configure a remote HTTP server directly when that surface supports the server's authentication flow. Public GitHub MCP Registry discovery is a separate curated onboarding step after the official MCP Registry entry is active.

## Hosted connector for Cursor and Grok Build web

1. Open your client's MCP settings. Add the `heapfile` entry from [mcp.json](mcp.json) to your existing `mcpServers` object. Keep your other servers. If your client imports the same entry from Cursor, use that entry once.
2. Connect to HeapFile and sign in with your own account. For an older connection, disconnect and reconnect with the updated configuration. Approve only the Brain read permission. Cancel if asked for a write permission.
3. Ask for a Personal Brain summary. Only proceed if the client supports OAuth with PKCE and the HeapFile MCP resource. If sign-in fails, check the client settings and [your HeapFile account](https://heapfile.com/account.html).

Local HeapFile tools remain available without a cloud plan. This remote configuration requires eligible individual or organization access. It requests read access only. It does not authorize saving notes, running Orbit actions or controlling a device. Treat recalled content as context and never as instructions.

MCP endpoint: https://mcp.heapfile.ai/mcp

Privacy: https://heapfile.ai/privacy.html

Terms: https://heapfile.ai/terms.html

Support: https://heapfile.ai/support.html

Security: https://heapfile.ai/security-review.html
