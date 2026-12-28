---
title: Quickstart
description: Get nacos-kong-sync running and sync your first Nacos service into Kong.
order: 1
---

# Quickstart

New to the project? [Watch the 40-second demo](/nacos-kong-sync-website/#demo) on the home page for the full sync loop in motion.

nacos-kong-sync runs standalone with a built-in admin API and SQLite storage. You need:

- A **Kong 3.x** cluster reachable over its Admin API (the version is probed at registration time; non-3.x is rejected with `422`).
- A **Nacos 1.x, 2.x or 3.x** registry that instances register into.

## Run the service

**Docker** (image published to GHCR for every release tag, multi-arch `amd64`/`arm64`):

```bash
docker run --rm -p 8080:8080 \
  -e NKS_API_KEY=dev-key \
  -e NKS_DATA_DIR=/data \
  -v nks-data:/data \
  ghcr.io/wssaidong/nacos-kong-sync:0.9.0
```

**Helm** (chart published to `oci://ghcr.io/wssaidong/charts`, requires an API key Secret):

```bash
kubectl create secret generic nacos-kong-sync-api-key \
  --from-literal=api-key='replace-with-a-long-random-key'
helm install nacos-kong-sync oci://ghcr.io/wssaidong/charts/nacos-kong-sync \
  --version 0.9.0 \
  --namespace nacos-kong-sync --create-namespace \
  --set existingSecret=nacos-kong-sync-api-key \
  --set grafanaDashboard.enabled=true  # optional: bundle the Grafana dashboard
```

See the [Helm chart README](https://github.com/wssaidong/nacos-kong-sync/blob/main/charts/nacos-kong-sync/README.md) for `existingSecret`, credentials-directory mounting, persistence, Ingress, and the single-replica/single-PVC constraints.

**From source** (requires JDK 21; the Maven Wrapper is included in the repo):

```bash
./mvnw verify
NKS_API_KEY=dev-key NKS_DATA_DIR=./data ./mvnw spring-boot:run
```

The service listens on port `8080` (configurable via `NKS_LISTEN` / `NKS_PORT`). `NKS_API_KEY` must be set — otherwise everything except health checks returns `401`.

## Register your clusters

Use the admin API to register a Kong cluster, a Nacos registry, and a subscription. Versions are probed and credentials verified with a real query on create:

```bash
# 1. Register a Kong cluster (the Admin API is probed for its version on create)
curl -sS -X POST http://127.0.0.1:8080/api/v1/kong-clusters \
  -H 'X-API-Key: dev-key' -H 'Content-Type: application/json' \
  -d '{"name":"kong-local","admin_url":"http://127.0.0.1:8001"}'

# 2. Register a Nacos registry (version is probed and credentials verified with a real query on create)
curl -sS -X POST http://127.0.0.1:8080/api/v1/registries \
  -H 'X-API-Key: dev-key' -H 'Content-Type: application/json' \
  -d '{"name":"nacos-local","addresses":["127.0.0.1:8848"],"transport":"poll"}'

# 3. Create a subscription (default upstream name: nacos.<registry>.<namespace>.<service>)
curl -sS -X POST http://127.0.0.1:8080/api/v1/subscriptions \
  -H 'X-API-Key: dev-key' -H 'Content-Type: application/json' \
  -d '{"name":"demo","kong_cluster":"kong-local","registry":"nacos-local","services":["demo-svc"]}'

# 4. Check status
curl -sS -H 'X-API-Key: dev-key' http://127.0.0.1:8080/api/v1/subscriptions/demo/status
```

Within seconds the subscription reconciles: instances registered under `demo-svc` in Nacos appear as targets on the Kong upstream `nacos.nacos-local.public.demo-svc`.

## Open the web console

Open `http://<host>:8080/` in a browser and unlock it with your `NKS_API_KEY`. The console shows Kong clusters, Nacos registries, subscriptions, per-service expected vs. actual targets, sync events, and manual sync controls. See the screenshots on the [home page](/nacos-kong-sync-website/) for a preview.

## Next steps

- Tune behavior per subscription in [Configuration](/nacos-kong-sync-website/docs/configuration/).
- Add disaster-recovery clusters in [Multi-cluster replication](/nacos-kong-sync-website/docs/multi-cluster-replication/).
- Integrate external triggers in [Webhooks & alerts](/nacos-kong-sync-website/docs/webhooks-and-alerts/).
- Manage everything from your terminal or AI client with [MCP & CLI](/nacos-kong-sync-website/docs/mcp-and-cli/).

For the full endpoint reference, error codes, and response examples, see [docs/api.md](https://github.com/wssaidong/nacos-kong-sync/blob/main/docs/api.md) and [docs/openapi.yaml](https://github.com/wssaidong/nacos-kong-sync/blob/main/docs/openapi.yaml) in the main repository.
