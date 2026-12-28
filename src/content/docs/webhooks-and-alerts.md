---
title: Webhooks & alerts
description: Trigger reconciliation over HTTP and consume drift alerts, staleness detection, and Prometheus metrics.
order: 4
---

# Webhooks & alerts

nacos-kong-sync is pull-based: instance data is always fetched fresh from Nacos (or a generic HTTP endpoint), and reconciliation can be triggered from the outside over HTTP. Problems are surfaced through status APIs, structured logs, the web console, and Prometheus metrics — there is no built-in outbound webhook that pushes alerts to external systems.

## Webhook trigger endpoint

External systems can notify nacos-kong-sync that instances changed, per registry:

```bash
# Reconcile every subscription of this registry
curl -sS -X POST http://127.0.0.1:8080/api/v1/registries/nacos-a/notify \
  -H 'X-API-Key: dev-key' -H 'Content-Type: application/json' \
  -d '{}'

# Reconcile only specific services
curl -sS -X POST http://127.0.0.1:8080/api/v1/registries/nacos-a/notify \
  -H 'X-API-Key: dev-key' -H 'Content-Type: application/json' \
  -d '{"services":["demo-svc","user-svc"]}'
```

- An empty body or empty `services` reconciles all services; otherwise only the listed ones.
- The webhook only **triggers** reconciliation — instance data is still pulled fresh from the registry, so a stale or malicious notification cannot push wrong targets into Kong.
- This pairs with pluggable instance sources: a registry of `type: http` reads instances from a generic HTTP endpoint (`{base}/instances?service=` and `/services`) instead of Nacos, and skips Nacos probing and credential checks.
- Manual sync is also available per subscription via `POST /api/v1/subscriptions/{name}/sync` (optionally with a `services` body).

## Alerting surfaces

**Drift alerts.** Five consecutive write rounds with drift on the same service raise a drift alert (structured `WARN` log), and optional upstream-config reconciliation (`reconcile_upstream_config`) detects whitelisted-field drift on `algorithm`/hash/`healthchecks`/`slots` and repairs it with a single `PATCH`.

**Staleness detection.** A service that has not reconciled successfully for more than `poll_interval_sec × 3` (at least 30 seconds) is flagged as possibly stale in the web console and status API.

**Consistency observability.** The web console computes a data-consistency rate per subscription, diffs expected vs. actual targets (missing / extra / weight mismatch), counts pending writes, and offers filters such as *data inconsistent* or *possibly stale*. The admin API exposes the same data via `GET /api/v1/subscriptions/{name}/status` and `GET /api/v1/subscriptions/{name}/events`.

**Empty-result alerting.** When a service has no instances, the three-tier `empty_grace_sec` applies (`300` default / `0` immediate / `-1` never remove, alert only), and per-service state carries a reason: `no_instances`, `all_unhealthy`, `all_disabled`, or `all_filtered`.

## Prometheus metrics

`GET /actuator/prometheus` (requires `X-API-Key`) exposes:

- `nks_targets` — current target count.
- `nks_subscription_synced` — synced subscription count.
- `nks_reconcile_total` / `nks_reconcile_duration_seconds` — reconciliation count and duration.
- `nks_last_success_timestamp` — last successful sync time.
- `nks_service_state` — per-service state gauge.
- `nks_kong_request_duration_seconds` — Kong Admin API request duration.

`GET /actuator/health` is public and requires no key. Structured JSON logs ship by default in ECS format (`NKS_LOG_FORMAT`: `ecs` / `logstash` / `gelf`), and every write operation produces an audit log line with source IP, action, object name, and result.

## Grafana dashboard

A Grafana dashboard for the metrics above is bundled with the Helm chart — 34 panels in seven groups (sync loop, consistency, target changes, events, health, engine, notifications & percentiles), with metric names corresponding one-to-one to the app's Micrometer registrations. Since v0.8.0 the dashboard also charts reconcile-duration percentiles (`nks_reconcile_duration_seconds` quantiles 0.5 / 0.95 / 0.99). The dashboard JSON ships at `charts/nacos-kong-sync/files/grafana-dashboard.json` in the main repository, and a `subscription` template variable filters all panels.

**Path 1 — kube-prometheus-stack sidecar (recommended in cluster).** The `grafanaDashboard.enabled` value (default `false`) renders the dashboard as a ConfigMap labeled `grafana_dashboard: "1"`. With the Grafana sidecar's dashboards enabled (`sidecar.dashboards.enabled=true` + `sidecar.dashboards.label=grafana_dashboard`), it is loaded automatically from the Grafana namespace (`sidecar.dashboards.searchNamespace` controls the scope):

```bash
helm upgrade --install nacos-kong-sync oci://ghcr.io/wssaidong/charts/nacos-kong-sync \
  --version 0.9.0 \
  --namespace nacos-kong-sync --create-namespace \
  --set existingSecret=nacos-kong-sync-api-key \
  --set grafanaDashboard.enabled=true
```

**Path 2 — manual import.** Import `charts/nacos-kong-sync/files/grafana-dashboard.json` in Grafana (**Dashboards → New → Import**, Grafana 9+); pick the Prometheus datasource that scrapes the app when prompted, and set the `subscription` variable values as needed. The dashboard appears under **Dashboards → Nacos Kong Sync**.

See the [Grafana dashboard section of the main repository README](https://github.com/wssaidong/nacos-kong-sync#grafana-dashboard) for ConfigMap/sidecar verification steps and live screenshots.
