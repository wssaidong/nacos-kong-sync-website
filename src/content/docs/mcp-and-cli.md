---
title: MCP & CLI
description: Manage nacos-kong-sync from your terminal with bin/nks, or from AI clients over the MCP stdio server or the remote HTTP endpoint.
order: 5
---

# MCP & CLI

The CLI and the MCP server are thin clients of the admin API — they share the same `client/` module, never touch the local data directory, and have semantics identical to REST.

## CLI (`bin/nks`)

Global options: `--server` (default `http://localhost:8080`) and `--api-key` (or the `NKS_API_KEY` environment variable).

```bash
# Prerequisite: the server is running with its NKS_API_KEY set (client and server share the variable name)
export NKS_API_KEY=dev-key

bin/nks subscription list --kong kong-local --registry nacos-local
bin/nks subscription get demo
bin/nks subscription create --name demo --kong-cluster kong-local --registry nacos-local \
  --services demo-svc --namespace public
bin/nks subscription update demo --services '["a","b"]'   # only submitted fields change
bin/nks subscription delete demo --cleanup --dry-run      # cleanup preview; drop --dry-run to execute
bin/nks subscription resume demo --action resume_sync     # recover a cleaning_failed subscription (or continue_cleanup)
bin/nks subscription status demo
bin/nks subscription events demo --service demo-svc --limit 20
bin/nks subscription sync demo
bin/nks registry list
bin/nks registry notify nacos-local --services a,b
bin/nks cluster list
```

Failures exit non-zero with a readable error on stderr, and every level has `--help` (`nks --help`, `nks subscription --help`, `nks subscription create --help`, ...).

`bin/nks` locates the main jar in a sibling `../target/` or `../lib/` directory (override with `NKS_JAR`); you can also run `java -jar nacos-kong-sync.jar subscription list` directly.

### Native binary (new in v0.9.0)

Since v0.9.0 the CLI ships as a GraalVM native-image binary — a single executable with no JVM required and millisecond startup. The same binary also runs the MCP stdio server (`--mcp`), with behavior identical to the JVM build (the full CLI command surface and the MCP handshake are smoke-tested in both modes). Prebuilt binaries attach to every GitHub Release:

| Platform | Binary | Checksum |
|---|---|---|
| Linux amd64 | `nacos-kong-sync-cli-linux-amd64` | `linux-amd64.sha256` |
| Linux arm64 | `nacos-kong-sync-cli-linux-arm64` | `linux-arm64.sha256` |
| macOS aarch64 (Apple Silicon) | `nacos-kong-sync-cli-macos-aarch64` | `macos-aarch64.sha256` |

Download and verify (linux-amd64 example; the server itself keeps being distributed via Docker/Helm):

```bash
BASE=https://github.com/wssaidong/nacos-kong-sync/releases/download/v0.9.0
curl -fLO "$BASE/nacos-kong-sync-cli-linux-amd64"
curl -fLO "$BASE/linux-amd64.sha256"

# the checksum file embeds a linux-amd64/ directory prefix — strip it before verifying
sed 's#  .*/#  #' linux-amd64.sha256 | sha256sum -c -
chmod +x nacos-kong-sync-cli-linux-amd64
./nacos-kong-sync-cli-linux-amd64 subscription list
```

On macOS use `shasum -a 256 -c -` instead of `sha256sum -c -`. To connect an AI client over stdio MCP without a JVM, point the [stdio configuration](#claude-code-configuration) at the binary: `"command": "./nacos-kong-sync-cli-macos-aarch64", "args": ["--mcp", "--server", "http://127.0.0.1:8080"]`.

## MCP server (`--mcp`)

`--mcp` mode exposes the same REST capabilities as MCP tools to AI clients, over stdio, implemented with the official `io.modelcontextprotocol` Java SDK. This mode only runs the stdio tool loop: no web/reconciler is started, no data directory is read or written, and `.nks-lock` is untouched — the main nks instance keeps running independently, so AI clients starting/stopping MCP processes per session never interfere with the reconciler singleton.

Tool surface (16 tools as of v0.8.0, mirroring the CLI):

- `subscription_list`, `subscription_get`, `subscription_create`, `subscription_update`, `subscription_delete` (with `cleanup` / `dryRun` arguments)
- `subscription_resume` — recover a subscription in the explicit `cleaning_failed` state: `action: resume_sync` resumes syncing and keeps the bindings (a no-op on regular subscriptions), `action: continue_cleanup` retries the cleanup until the subscription is deleted (retriable on failure) (added in v0.7.0)
- `subscription_status`, `subscription_events`, `subscription_sync`
- `subscription_targets_list`, `subscription_targets_add`, `subscription_targets_update`, `subscription_targets_remove` — multi-cluster replication rule management (added in v0.5.0)
- `registry_list`, `registry_notify`, `kong_cluster_list`

When the upstream server is unreachable or authentication fails, tools return a readable error result; the process neither crashes nor hangs.

### Claude Code configuration

Copy-paste ready `mcpServers` entry for `~/.claude.json` or the project `.mcp.json`:

```json
{
  "mcpServers": {
    "nacos-kong-sync": {
      "command": "java",
      "args": [
        "-jar", "/opt/nacos-kong-sync/nacos-kong-sync-0.3.0.jar", "--mcp",
        "--server", "http://127.0.0.1:8080"
      ],
      "env": { "NKS_API_KEY": "replace-with-your-key" }
    }
  }
}
```

The same pattern works for any MCP-compatible client: run the jar with `--mcp`, point `--server` at your nacos-kong-sync instance, and pass the API key through the `NKS_API_KEY` environment variable.

## Remote MCP over HTTP (new in v0.8.0)

The main application also exposes the same tool surface as a remote MCP server at `http://<host>:<port>/mcp` (official MCP SDK streamable HTTP transport), so a team shares one always-on instance instead of configuring the stdio launcher per user. The endpoint sits behind the same `X-API-Key` gate as the admin API — send the server's `NKS_API_KEY` value in the `X-API-Key` header; requests without or with a wrong key get `401`. The two modes coexist: `--mcp` stdio keeps working unchanged, and both register the identical 16 tools (asserted by tests). MCP tool calls go through the local admin REST layer, so `.nks-lock` semantics are untouched.

### Claude Code configuration (remote)

Copy-paste ready `mcpServers` entry for `~/.claude.json` or the project `.mcp.json`:

```json
{
  "mcpServers": {
    "nacos-kong-sync": {
      "type": "http",
      "url": "http://127.0.0.1:8080/mcp",
      "headers": { "X-API-Key": "replace-with-your-key" }
    }
  }
}
```

### Cursor configuration (remote)

`~/.cursor/mcp.json`, or **Settings → MCP → Add MCP server** with type `HTTP`, URL `http://<host>:8080/mcp`, header name `X-API-Key`, and the server's API key as the value:

```json
{
  "mcpServers": {
    "nacos-kong-sync": {
      "url": "http://127.0.0.1:8080/mcp",
      "headers": { "X-API-Key": "replace-with-your-key" }
    }
  }
}
```
