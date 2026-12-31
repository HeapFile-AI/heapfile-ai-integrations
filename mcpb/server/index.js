"use strict";

// The bundle's entry point. It calls main() without a require.main check, so it
// also works when the client loads this file from its own runtime.

const path = require("node:path");

const { version } = require(path.join(__dirname, "..", "manifest.json"));

require("./launcher").main({ version });
