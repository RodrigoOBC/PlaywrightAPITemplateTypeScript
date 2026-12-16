// UTCP's console logs are diagnostics. Keep stdout reserved for MCP JSON-RPC.
for (const level of ["debug", "info", "log"]) {
  console[level] = console.error.bind(console);
}
