# HeapFile MCPB bundle

`heapfile.mcpb` is a launcher for the MCP server inside the installed HeapFile app. See the
[MCPB manifest spec](https://github.com/modelcontextprotocol/mcpb/blob/main/MANIFEST.md) and the registry's
[package types](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/package-types.mdx).

## Why a launcher and not the app

- The app is closed source. The bundle holds only this readable JavaScript, the manifest, the icon and the license.
- The app updates itself, so the bundle does not have to be rebuilt for each app release.
- The signed program the installer put on the computer is the one that runs. A second copy inside a zip would need
  its own build per platform, signing and updates.
- The extension and the desktop app share one memory.

The launcher uses the Node runtime that ships with Claude Desktop.

## What it does

| Situation | Result |
| --- | --- |
| App installed | Starts `HeapFileMCP` with the settings HeapFile's setup uses and passes MCP messages through |
| App missing | Answers MCP with one tool, `heapfile_install_help`, which gives the download link |
| Server cannot start | The same, with the error code |

It looks for the app in these places:

- Windows: `%LOCALAPPDATA%\Programs\HeapFile`, then the folder the installer recorded for this user
- macOS: `/Applications/HeapFile.app`, then `~/Applications/HeapFile.app`

Set `HEAPFILE_MCP_PATH` to look in one other place only.

## Build and test

```sh
python3 mcpb/build.py                  # writes mcpb/dist/heapfile.mcpb and its .sha256
python3 -m unittest discover -s mcpb -v
```

The build is reproducible. The tests fail if `server.json` has a different SHA-256 from the build, so any change to
a bundled file means copying the new value into `server.json`.

## Release, in this order

The registry checks that the download link works, so the release comes before the registry publish.

1. Merge to `main`.
2. Build from `main`, then create the release with **both** files and without making it the latest:

   ```sh
   python3 mcpb/build.py
   gh release create mcpb-v1.1.0 mcpb/dist/heapfile.mcpb mcpb/dist/heapfile.mcpb.sha256 \
     --target main --latest=false --title "HeapFile local MCP bundle 1.1.0" \
     --notes "Claude Desktop extension that starts the installed HeapFile app's local MCP server."
   ```

3. Run the **Publish to MCP Registry** workflow.

Do not attach the bundle alone, and keep `--latest=false`. Gemini CLI installs this repository from its latest
release and treats a release's only asset as the extension archive, which fails for an `.mcpb` file.

For a later version, change the version in `manifest.json` and in `server.json` (and the tag in its download link)
together. Registry versions cannot be changed once published.

## Tried

Unpacked the built file, filled in `${__dirname}` the way a client does, and spoke MCP to the configured command on
Windows 11 (HeapFile 5.0.29) and on macOS (HeapFile 5.0.15), with a temporary home folder. Listing tools, saving a note,
finding it again, closing, and the missing-app answer all worked.

## Not covered

- Not yet installed through Claude Desktop's own extension screen, on either system.
- Linux is not listed: the Linux app has no fixed install folder.
- The bundle is not signed (`mcpb sign`), so a client may warn that the publisher is unverified.
- If HeapFile's setup already added a `heapfile` server to Claude Desktop's config, adding this extension too shows
  the tools twice. Removing one of the two fixes it.
