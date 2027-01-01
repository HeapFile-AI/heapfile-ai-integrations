# HeapFile for Claude Code and Cowork

Work memory that stays on your computer. Save a decision, a note or the next step in one session and get it back in the next, without explaining the project again.

The plugin is a small launcher. It starts the memory server inside the free HeapFile app. It holds no copy of the app.

## Before you install

1. Install the free [HeapFile app](https://heapfile.com/download.html) on Windows or Mac. No account is needed.
2. Have [Node.js](https://nodejs.org) 16 or later on your computer. Claude Code starts the launcher with `node`.

Where it loads:

- **Claude Code:** yes.
- **Cowork:** when the session runs on your computer.
- **Claude chat:** no. Chat does not start local servers.

If HeapFile's own setup already connected Claude Code, you do not need this plugin. Adding it shows the tools twice.

## Things to try

- "Before we start, check what HeapFile already knows about the payment retry work."
- "Save that we kept retries at three, and why."
- "Search HeapFile for what we ruled out on the slow login page."

## What it runs

1. `node` runs `server/index.js` from this folder.
2. The launcher looks for the installed app:
   - Windows: `%LOCALAPPDATA%\Programs\HeapFile`. If it is not there, the launcher runs `reg.exe query` once to read the folder the HeapFile installer recorded for your user.
   - macOS: `/Applications/HeapFile.app`, then `~/Applications/HeapFile.app`.
   - `HEAPFILE_MCP_PATH`, when you set it, is the only place looked at.
3. It starts the app's `HeapFileMCP` program and passes MCP messages between it and Claude. It sets the profile, data folder and tool list that HeapFile's own setup uses, unless you already set them.
4. When the app is missing, it offers one tool that says where to get it.

The launcher downloads nothing and sends nothing over the network. The HeapFile app is a separate download. It is not open source, and what it does is covered by its own terms and privacy policy.

## Privacy Policy

Full policy: <https://heapfile.com/privacy.html>

- **What is collected:** the launcher collects nothing. The app saves the notes, decisions and work records that you or your AI ask it to keep.
- **Where it is kept:** on your computer, under `.heapfile` in your home folder by default.
- **Who else receives it:** what a tool returns becomes part of your conversation, so the company behind your AI app receives it. Cloud features of HeapFile are separate, optional and paid.
- **How long:** until you remove it. Removing the plugin does not delete what HeapFile saved.
- **Contact:** admin@heapfile.com

## If something is wrong

- **No HeapFile tools:** check that `node --version` works, then quit and reopen Claude.
- **"HeapFile is not installed":** install the app, or set `HEAPFILE_MCP_PATH` to its `HeapFileMCP` program.
- **Tools appear twice:** remove this plugin, or the `heapfile` server that HeapFile's setup added.

Help: <https://heapfile.com/support.html>

## License

The launcher in this folder is MIT licensed. The HeapFile app is not.
