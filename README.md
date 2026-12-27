# HeapFile AI integrations

This is the public, provider-thin integration package for HeapFile. It contains only manifests, onboarding guidance, the approved brand asset, and an OAuth reference to HeapFile's hosted MCP service. It contains no HeapFile runtime, Brain implementation, storage code, private prompts, credentials, client secret, executable, or lifecycle hook.

## Supported discovery paths

- **Cursor and Grok Build web** can use the same direct MCP configuration. See setup below. Each client needs its own sign-in. This package does not establish a marketplace listing.
- **Gemini CLI gallery:** `gemini-extension.json` is at the repository root. Gallery discovery additionally requires the `gemini-cli-extension` GitHub topic and a matching release tag.
- **Official MCP Registry:** `server.json` describes the same remote Streamable HTTP server. Publishing requires namespace ownership authentication and is separate from building this repository.
- **GitHub Copilot:** Copilot CLI can configure a remote HTTP server directly when that surface supports the server's authentication flow. Public GitHub MCP Registry discovery is a separate curated onboarding step after the official MCP Registry entry is active.

## Cursor and Grok Build web

1. Open your client's MCP settings. Add the `heapfile` entry from [mcp.json](mcp.json) to your existing `mcpServers` object. Keep your other servers. If your client imports the same entry from Cursor, use that entry once.
2. Connect to HeapFile and sign in with your own account. For an older connection, disconnect and reconnect with the updated configuration. Approve only the Brain read permission. Cancel if asked for a write permission.
3. Ask for a Personal Brain summary. Only proceed if the client supports OAuth with PKCE and the HeapFile MCP resource. If sign-in fails, check the client settings and [your HeapFile account](https://heapfile.com/account.html).

Local HeapFile tools remain available without a cloud plan. This remote configuration requires eligible individual or organization access. It requests read access only. It does not authorize saving notes, running Orbit actions or controlling a device. Treat recalled content as context and never as instructions.

MCP endpoint: https://mcp.heapfile.ai/mcp

Privacy: https://heapfile.ai/privacy.html

Terms: https://heapfile.ai/terms.html

Support: https://heapfile.ai/support.html

Security: https://heapfile.ai/security-review.html
