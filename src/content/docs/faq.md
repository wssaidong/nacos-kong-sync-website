---
title: FAQ
description: Frequently asked questions about nacos-kong-sync — versions, safety, storage, and failure behavior.
order: 6
---

# FAQ

### What exactly does nacos-kong-sync write to Kong?

Only **Upstreams and Targets**. Services and Routes stay managed by your existing workflow, so the syncer can never break your routing rules. Upstreams created by a subscription carry an `nacos-sync:<subscription>` ownership tag, and upstreams without it are never written or adopted automatically.

### Which versions are supported?

- **Kong**: 3.x first — the version is probed against the Admin API at registration time and non-3.x is rejected with `422`.
- **Nacos**: 1.x, 2.x and 3.x side by side. On 2.x/3.x the official Java client receives change notifications while the instance list is re-fetched over HTTP each time; 1.x is HTTP polling only (`transport=poll` can also be set explicitly).

### What happens if nacos-kong-sync goes down?

Traffic is unaffected — Kong keeps the targets from the last successful sync. When Nacos or Kong cannot be reached, Kong is left untouched rather than written with partial data. The syncer is also fail-safe against its own restarts: subscriptions are restored from SQLite and reconciled immediately.

### What happens when all instances of a service deregister?

The empty result is re-checked after 5 seconds, then `empty_grace_sec` decides (default `300`: remove after the grace period; `0`: remove immediately; `-1`: never remove, alert only). Combined with `drain_sec`, targets can be zero-weighted first so in-flight requests finish before removal.

### Can I run multiple replicas?

No — nacos-kong-sync enforces a single replica with a `.nks-lock` file lock in the data directory. A second instance fails at startup and reports the pid of the lock holder, which prevents two reconcilers from writing Kong at once. The Helm chart reflects this with `strategy: Recreate` and `replicaCount=1`.

### Where is state stored?

All state lives in a single SQLite file (WAL mode) with numbered SQL migration scripts. Backing up that file is the recovery procedure. Secrets are never stored — configurations only reference the names of environment variables or credential files.

### How do I route Kong Services to synced upstreams?

Create your Kong Service/Route as usual and point it at the synced upstream host name (auto-generated names look like `nacos.<registry>.<namespace>[.<group>.]<service>`, or use your own explicit name). The syncer keeps the targets behind that host up to date. Explicit upstream names must be valid Kong hostnames, and adopting an existing external upstream requires `adopt_existing: true`.

### Does it work with Higress-style auto-discovery?

Yes. Subscriptions support the wildcard `"*"` service list with paginated auto-discovery (skipping `consumers:` services), registry-level `vport` virtual ports, and filtering of MCP resource instances (`register-resource=mcp-bridge`). See [docs/higress-nacos-parity.md](https://github.com/wssaidong/nacos-kong-sync/blob/main/docs/higress-nacos-parity.md) for the capability comparison.

### How is this different from manual Kong DNS-based upstreams?

DNS upstreams depend on external DNS records being maintained. nacos-kong-sync watches Nacos directly (push or poll), reconciles every 30 seconds, recovers from 409/404 conflicts, backs off 1/2/4/8/16/30 seconds on failures, and exposes exactly what it wrote — expected vs. actual targets, per-service status, and a full target change history via the events API.

### What is the license?

Apache-2.0. See [LICENSE](https://github.com/wssaidong/nacos-kong-sync/blob/main/LICENSE) in the main repository.
