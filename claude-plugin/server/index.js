"use strict";

// The plugin's entry point: starts the launcher with the plugin's own version.

const path = require("node:path");

const { version } = require(path.join(__dirname, "..", ".claude-plugin", "plugin.json"));

require("./launcher").main({ version });
