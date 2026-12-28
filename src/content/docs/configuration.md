---
title: Configuration
description: Environment variables, subscription options, sync policies, and registry settings.
order: 2
---

# Configuration

All configuration is stored in SQLite and managed through the admin API, the web console, the CLI, or MCP — there is no config file to edit. This page covers the environment variables and the per-object options.

## Environment variables

| Variable | Default | Description |
| --- | --- | --- |
| `NKS_API_KEY` | empty | Required. The `X-API-Key` value for the admin API and `/actuator/prometheus`; can also be placed in a `NKS_SECRET_DIR/NKS_API_KEY` file |
| `NKS_LISTEN` | `8080` | Listen port; supports `8080` or `:8080` |
| `NKS_PORT` | `8080` | Fallback port configuration used when `NKS_LISTEN` is not set |
| `NKS_DATA_DIR` | `./data` | SQLite file and nacos-client cache directory |
| `NKS_SECRET_DIR` | empty | Credentials directory; Kong/Nacos config stores only file names (`secret_env`); read order: environment variables → files in this directory |
| `NKS_LOG_LEVEL` | `INFO` | Log level |
| `NKS_LOG_FORMAT` | `ecs` | Structured log format: `ecs` / `logstash` / `gelf` |
| `NKS_LIST_TTL_SEC` | `60` | Reserved list-cache TTL setting |
| `NKS_MAX_TARGET_EVENTS` | `10000` | Per-subscription target change event retention limit |

Secrets are never stored in the database: Kong and Nacos configurations only reference the *name* of an environment variable or a file inside `NKS_SECRET_DIR`, and the actual credential is resolved at runtime.

## Registry options

```json
{
  "name": "nacos-a",
  "addresses": ["nacos-a1.example.com:8848", "nacos-a2.example.com:8848"],
  "version": "3.x",
  "transport": "auto",
  "poll_interval_sec": 10,
  "username": "nacos",
  "secret_env": "NACOS_A_PASSWORD",
  "options": {"context_path": "/nacos", "timeout_sec": 10, "tls_insecure_skip_verify": false}
}
```

- `version` left empty is auto-probed (`3.x` → `2.x` → `1.x`); a real instance query verifies credentials on create and update.
- `transport`: `auto` (default — HTTP polling on 1.x, official Java client notifications on 2.x/3.x), `push`, or `poll` (`push` is rejected on 1.x).
- `vport` (optional, Higress-style): `{"default": 8080, "services": [{"name": "demo-svc", "value": 9090}]}` overrides the instance port used for targets, by service name or resolved upstream name.
- Instance metadata filtering: instances registered with `register-resource=mcp-bridge` (MCP resources) are ignored.

## Subscription options

```json
{
  "name": "demo",
  "kong_cluster": "kong-prod",
  "registry": "nacos-a",
  "namespace": "public",
  "group": "DEFAULT_GROUP",
  "services": ["demo-svc", "user-svc"],
  "adopt_existing": false,
  "empty_grace_sec": 300,
  "enabled": true,
  "upstream_config": {
    "algorithm": "round-robin",
    "hash_on": "none",
    "hash_fallback": "none"
  }
}
```

**`services` accepts three forms:**

- A list of service names — upstream names are generated as `nacos.<registry>.<namespace>[.<group>].<service>`.
- A map of service name → explicit upstream name, e.g. `{"demo-svc": "my-prefix.demo-svc"}`. Explicit names must be valid Kong hostnames; adopting an existing external upstream additionally requires `adopt_existing: true`.
- The wildcard `"*"` — Higress-style auto-discovery of every service in the current namespace + group, skipping empty names and `consumers:`-prefixed services. Services are added and removed dynamically; Nacos 2.x/3.x also use the push channel.

**`empty_grace_sec`** controls what happens when a service has no instances: the empty result is re-checked after 5 seconds, then:

- `300` (default) — remove targets after a 300-second grace period.
- `0` — remove immediately after the recheck.
- `-1` — never remove, alert only.

**`sync_policy`** (JSON column) is optional; when absent, existing behavior is kept. It bundles:

- **`weight_strategy`**: `scale` (Nacos weight × 100 — the default), `raw`, `normalize`, or `fixed` with `fixed_weight` (1–65535, default 100).
- **`filters`**: instance include/exclude by `metadata_include` / `metadata_exclude` maps or `clusters_include` / `clusters_exclude` lists.
- **`target_tags`**: `from_metadata` maps instance metadata keys to tag keys, `fixed` adds constant tags. Only applied when tags rules are configured, so external tags are untouched.
- **`drain_sec`**: graceful drain — enter `DRAINING`, set weight to 0 first, then `DELETE` after the timer; instances coming back cancel the drain.
- **`reconcile_upstream_config`**: whitelisted comparison of `algorithm`/hash fields/`healthchecks`/`slots`, merged into a single `PATCH` when drift is found.
- **`canary`**: percentage-based canary release — see [Canary releases](#canary-releases-new-in-v090) below.

Example — fixed weight with graceful drain:

```json
{
  "sync_policy": {
    "weight_strategy": "fixed",
    "fixed_weight": 50,
    "drain_sec": 60
  }
}
```

### Canary releases (new in v0.9.0)

The optional `canary` block splits a subscription's instances into a canary group and a base group by instance metadata, then gives the canary group a fixed percentage of the service's total traffic:

```json
{
  "sync_policy": {
    "canary": {
      "match": { "metadata": { "version": "v2" } },
      "weight_percent": 10
    }
  }
}
```

- **`match.metadata`** — exactly one `key=value` condition (e.g. `version=v2`). Instances whose metadata match it form the canary group; everyone else stays in the base group.
- **`weight_percent`** (0–100) — the canary group's share of the whole service's traffic.

How the weights stack: **between-group ratio first, then the existing in-group strategy** — within each group, weights are normalized by the existing `weight_strategy` (scale/raw/normalize/fixed), and the canary group's normalized share is then scaled to `weight_percent` of the total. Behavior without `canary` configured is byte-for-byte the old behavior.

Operational notes:

- **Empty canary group falls back to base** — if no instance currently matches (e.g. no `version=v2` pods), 100% of traffic stays on base; no 503s, no manual intervention. A 100% `weight_percent` is equivalent to a full release.
- **Hot update** — change `weight_percent` with a subscription PUT and the new ratio applies on the next reconcile immediately, so a rollout can go 10% → 50% → 100% without restarting anything.
- **Three entry points** — REST subscription create/update, CLI (`--sync-policy` JSON), and MCP (`subscription_update`) all pass the block through; canary-driven target adjustments are counted in the `nks.targets.changes` metric like any other change.

## Kong cluster options

```json
{
  "name": "kong-prod",
  "admin_url": "http://kong-admin.example.com:8001",
  "auth_header": "Kong-Admin-Token",
  "secret_env": "KONG_PROD_ADMIN_TOKEN",
  "readonly": false,
  "timeout_sec": 10,
  "tls_insecure_skip_verify": false
}
```

- `auth_header` and `secret_env` must be set together or not at all.
- `readonly` clusters stop writes and surface pending changes as `reason=readonly` with `pending_writes`.
- Kong Enterprise workspaces are supported via the `workspace` field: the Admin API path is automatically prefixed with `/{workspace}`.

## Reliability defaults

- Failures back off 1/2/4/8/16/30 seconds; a Kong `401`/`403` pauses writes to that cluster for 60 seconds.
- Kong upstreams created by a subscription carry an `nacos-sync:<subscription>` ownership tag; upstreams without it are never written or adopted automatically.
- A `.nks-lock` file lock in the data directory enforces the single-replica constraint — a second instance fails at startup and reports the pid of the lock holder.
- If nacos-kong-sync itself is down, traffic is unaffected: Kong keeps the targets from the last successful sync.
