---
title: Multi-cluster replication
description: Fan subscriptions out to additional Kong clusters for disaster recovery, with per-cluster policy overrides.
order: 3
---

# Multi-cluster replication

Added in v0.5.0, replication rules let one subscription sync to additional Kong clusters — a common disaster-recovery setup where a standby cluster runs at reduced weight. A single nacos-kong-sync deployment centrally manages multiple Kong clusters, and each subscription can fan out to any of them.

## How it works

- Each replication rule points at another Kong cluster and may override `sync_policy` for that cluster — for example, downweighting instances at the DR site while the primary cluster keeps full weights.
- Fan-out happens in the subscription manager layer; the reconciliation engine is untouched. Subscriptions **without** replication rules keep their behavior, configuration, and API response structure exactly as before (asserted byte-for-byte by dedicated tests).
- A failing target cluster backs off independently and never blocks the other clusters.
- `status` responses aggregate per cluster, and target `events` carry a `cluster` dimension.
- Deleting a subscription with `cleanup=true` iterates over **all** replication targets.

## API

Rules are managed under `/api/v1/subscriptions/{name}/targets`:

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/subscriptions/{name}/targets` | List replication rules |
| `POST` | `/api/v1/subscriptions/{name}/targets` | Add a replication rule |
| `PUT` | `/api/v1/subscriptions/{name}/targets/{cluster}` | Update a rule (e.g. change its `sync_policy`) |
| `DELETE` | `/api/v1/subscriptions/{name}/targets/{cluster}` | Remove a rule |

A rule identifies the target cluster (`kong_cluster` — unique within the subscription and different from the primary cluster), an optional `config_override`, and an `enabled` flag. Currently the only override is `sync_policy`, e.g. downweighting at the DR site:

```bash
curl -sS -X POST http://127.0.0.1:8080/api/v1/subscriptions/demo/targets \
  -H 'X-API-Key: dev-key' -H 'Content-Type: application/json' \
  -d '{"kong_cluster":"kong-dr","config_override":{"sync_policy":{"weight_strategy":"fixed","fixed_weight":50}}}'
```

When `config_override` is empty the rule follows the subscription's own policy — sync semantics stay identical across clusters.

All auth, error codes, and the response envelope are identical to the rest of the admin API (`X-API-Key` header, `422` when the target cluster is unreachable or not Kong 3.x).

## CLI and MCP

The same operations are available as `subscription_targets_*` MCP tools and as `bin/nks` commands, with semantics identical to REST — see [MCP & CLI](/nacos-kong-sync-website/docs/mcp-and-cli/).

## Observability

- Subscription status shows the primary cluster plus every replication target with its own state and error.
- Target change events include the cluster field, filterable via `GET /api/v1/subscriptions/{name}/events?cluster=kong-dr`.
- The web console surfaces per-cluster consistency and pending-write counters, so a degraded DR cluster is visible without grepping logs.
