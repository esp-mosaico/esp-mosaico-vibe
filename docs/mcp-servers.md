# Espressif MCP services

[简体中文](mcp-servers_CN.md) | [Documentation index](README.md)

This workspace includes project-scoped MCP configuration for Codex, Claude Code
and Cursor. Open the workspace root (or the root of its Git worktree) in your
client so it can discover the configuration. The servers use Streamable HTTP;
no local MCP process, ESP-IDF installation or board is needed.

## Services and when to use them

| Server identifier | Endpoint | Use |
| --- | --- | --- |
| `esp-pilot` | <https://mcp.esp-pilot.espressif.com/mcp> | Find ADF/GMF multimedia capabilities and examples, Board Manager references and relevant remote skills. |
| `esp-component-registry` | <https://components.espressif.com/mcp> | Search for ESP-IDF components and retrieve component documentation. |

For component selection, search first, then retrieve the selected component's
details. Check results against this workspace's pinned ESP-IDF, target and
component versions and the owning source before integration. Remote recommendations
do not replace the application, build or device workflows in [AGENTS.md](../AGENTS.md).
See the [Espressif service overview](https://mcp.espressif.com/) for service capabilities.

## Enable in your client

Use the committed configuration for your client; there is no need to run an
`mcp add` command or copy these entries into global settings. Configuration files
contain only server names, URLs and the transport where required. They retain
client defaults for timeouts and tool authorization and contain no credentials.
Offline, consult the workspace and pinned component documentation.

Codex `.codex/config.toml` · Claude Code `.mcp.json` · Cursor `.cursor/mcp.json`

## Verify useful queries

Ask the connected client to perform these specific MCP calls:

| Server | Tool | Arguments | Expected result |
| --- | --- | --- | --- |
| `esp-component-registry` | `search_components` | `{"query":"espressif/esp-gsp"}` | Component results including `espressif/esp-gsp`. |
| `esp-pilot` | `server_info` | `{}` | ESP Pilot service and catalog source metadata. |

Confirm the client actually invokes the named MCP tool and receives a result
without a protocol error or tool error. An enabled configuration entry alone is
not a connection check. These queries are manual smoke checks; CI does not depend
on the public servers being online.

## Troubleshooting

- **Server missing or pending:** check the opened workspace root, project trust
  and server approval/enablement. Restart the client session after changes.
- **Unexpected URL or duplicate server:** inspect the effective client settings
  for an existing server with the same identifier or endpoint in another scope.
  Use the endpoints above when resolving the local configuration.
- **Connection failure or timeout:** check HTTPS access, proxy/TLS configuration
  and service availability. Test through the MCP client; opening `/mcp` in a
  browser does not perform the MCP initialization handshake.
- **Authentication requested:** follow the client's authentication flow for that
  server. Do not put tokens in the shared configuration.
- **Service unavailable:** continue with the owning source and official component
  or framework documentation, and report that the MCP check could not complete.
  Firmware builds and device operations do not depend on these services.
