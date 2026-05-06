"""
Generate a synthetic corpus of agent memory documents.
Each doc simulates a past session transcript or note.
"""

CORPUS = [
    {
        "id": "session_001",
        "filename": "2025-03-12_api_rate_limiting.md",
        "content": """# Session: API Rate Limiting Discussion
Date: 2025-03-12
Project: payment-service

We discovered that the Stripe webhook handler was hitting rate limits during peak hours (5-7pm EST).
The root cause was that failed webhooks were being retried immediately with no backoff.

Solution implemented: exponential backoff with jitter, starting at 2 seconds, max 5 retries.
The retry config lives in `payments/webhook_handler.py` line 45.

Also noted: the rate limit from Stripe is 100 requests/second per API key.
We're using API key sk-prod-payments-v2 for production."""
    },
    {
        "id": "session_002",
        "filename": "2025-03-15_database_migration.md",
        "content": """# Session: Users Table Migration
Date: 2025-03-15
Project: user-service

Migrated the users table to add a `preferences` JSONB column. Migration file: `migrations/0047_add_preferences.sql`.
Backfill script ran for 12 minutes on 2.3M rows. No downtime required since the column is nullable.

Key decision: we chose JSONB over a separate preferences table because read patterns dominate (95% reads)
and we rarely need to query individual preference keys.

The preferences schema is validated at the application layer in `models/user.py` using Pydantic.
Max preferences payload size: 64KB (enforced by nginx)."""
    },
    {
        "id": "session_003",
        "filename": "2025-03-18_auth_token_rotation.md",
        "content": """# Session: Auth Token Rotation
Date: 2025-03-18
Project: auth-service

Implemented token rotation for refresh tokens. When a refresh token is used, the old one is
invalidated and a new one is issued. This prevents replay attacks.

Token TTLs:
- Access token: 15 minutes
- Refresh token: 7 days
- Rotation grace period: 30 seconds (allows concurrent requests during rotation)

Storage: refresh tokens stored in Redis with TTL matching the token expiry.
Redis instance: auth-redis-prod-01 (us-east-1)

The rotation logic is in `auth/token_service.py`, method `rotate_refresh_token`.
We're using the `python-jose` library for JWT operations."""
    },
    {
        "id": "session_004",
        "filename": "2025-03-20_search_performance.md",
        "content": """# Session: Search Performance Investigation
Date: 2025-03-20
Project: search-service

The product search endpoint was P99 at 2.3 seconds. After investigation:
- Elasticsearch cluster had 3 nodes but only 1 was handling searches (bad shard allocation)
- The search query was doing a nested aggregation that scanned all documents

Fix:
1. Rebalanced shards across all 3 nodes
2. Added a filter context before the aggregation (reduced docs scanned by 80%)
3. Added a 500ms timeout to the search query

Results: P99 dropped to 340ms. P50 went from 450ms to 89ms.

ES cluster: search-prod-cluster (version 8.11)
Index: products_v3 (12GB, 4.2M documents)"""
    },
    {
        "id": "session_005",
        "filename": "2025-03-22_ci_pipeline_optimization.md",
        "content": """# Session: CI Pipeline Optimization
Date: 2025-03-22
Project: infrastructure

CI pipeline was taking 18 minutes. Breakdown:
- Docker build: 8 minutes (no layer caching)
- Tests: 6 minutes (running sequentially)
- Deploy: 4 minutes

Optimizations:
1. Added Docker layer caching using GitHub Actions cache - build down to 2 minutes
2. Parallelized test suites using pytest-xdist with 4 workers - tests down to 2.5 minutes
3. Switched to blue-green deploy with pre-warmed containers - deploy down to 1.5 minutes

Total pipeline time: 6 minutes (from 18). Cost stayed the same due to parallel runners.

CI config: `.github/workflows/main.yml`
Test parallelization config: `pytest.ini` (markers for test groups)"""
    },
    {
        "id": "session_006",
        "filename": "2025-03-25_memory_leak_investigation.md",
        "content": """# Session: Memory Leak in Notification Service
Date: 2025-03-25
Project: notification-service

The notification service was OOM-killing every 6 hours. Memory profile showed linear growth.

Root cause: WebSocket connections were being held in a dict (`active_connections`) but never cleaned up
when clients disconnected ungracefully (no close frame sent).

Fix: Added a heartbeat mechanism - server pings every 30 seconds, if no pong within 10 seconds,
connection is cleaned up. Also added a periodic sweep every 5 minutes for stale connections.

The fix is in `notifications/ws_manager.py`. The `active_connections` dict now has ~2000 entries
at peak (previously grew to 50,000+).

Memory usage stabilized at 512MB (was reaching 4GB before OOM).
Deployed to k8s pod: notification-service-prod (memory limit: 2GB)"""
    },
    {
        "id": "session_007",
        "filename": "2025-03-28_feature_flags.md",
        "content": """# Session: Feature Flag System Setup
Date: 2025-03-28
Project: platform

Set up LaunchDarkly for feature flags. SDK key stored in Vault at `secret/launchdarkly/sdk-key`.

Current flags:
- `new-checkout-flow`: 25% rollout, targeting users with account age > 30 days
- `ai-recommendations`: internal only (staff flag)
- `dark-mode`: 100% (ready to remove flag)
- `batch-notifications`: 0% (not yet ready)

Integration pattern: flags are evaluated server-side in the API gateway (`gateway/middleware/flags.py`).
Client-side flags use the LaunchDarkly React SDK with streaming updates.

TTL for flag cache: 5 minutes. Evaluation context includes user_id, account_tier, and region."""
    },
    {
        "id": "session_008",
        "filename": "2025-04-01_data_pipeline_failure.md",
        "content": """# Session: Data Pipeline Failure Post-Mortem
Date: 2025-04-01
Project: analytics

The nightly ETL pipeline failed for 3 consecutive nights. Impact: dashboards showed stale data.

Root cause: An upstream table (`raw_events`) had a schema change - a new column `event_metadata`
was added as NOT NULL without a default, breaking the INSERT from the Kafka consumer.

Fix:
1. ALTER TABLE to add a default value for `event_metadata` (empty JSON object)
2. Added schema validation in the Kafka consumer before INSERT
3. Added alerting on pipeline lag > 1 hour (PagerDuty integration)

Pipeline: Airflow DAG `nightly_analytics_etl` (runs at 02:00 UTC)
Kafka topic: `raw-events-prod` (retention: 7 days)
Alert config: PagerDuty service `analytics-pipeline-critical`"""
    },
    {
        "id": "session_009",
        "filename": "2025-04-03_api_versioning.md",
        "content": """# Session: API Versioning Strategy
Date: 2025-04-03
Project: platform

Decided on URL-path versioning: `/api/v1/`, `/api/v2/` etc. Considered header-based but
rejected it because:
- Harder to test in browser
- CDN caching is simpler with path-based
- Better developer experience for API consumers

Deprecation policy:
- 6 month notice before removing a version
- Sunset header added to deprecated versions
- Migration guide published in docs for each version bump

Current versions:
- v1: legacy, sunset date 2025-09-01
- v2: current stable
- v3: beta (breaking change: pagination uses cursor instead of offset)

Router config: `api/router.py` - version prefix is stripped before handler dispatch.
v3 breaking changes documented in `docs/migration/v2-to-v3.md`"""
    },
    {
        "id": "session_010",
        "filename": "2025-04-05_caching_strategy.md",
        "content": """# Session: Caching Layer Architecture
Date: 2025-04-05
Project: platform

Implemented a two-tier caching strategy:
- L1: In-process LRU cache (1000 items, 60s TTL) for hot paths
- L2: Redis cluster for shared state (5 minute TTL for most keys)

Cache invalidation uses pub/sub: when data is written, a message is published to Redis
and all instances invalidate their L1 cache for that key.

Cache hit rates after 1 week:
- L1: 78% hit rate (mostly for user session data)
- L2: 92% hit rate (product catalog, config)
- Overall: reduced DB load by 65%

Redis cluster: cache-prod-cluster (3 nodes, 32GB each)
Cache key prefix convention: `{service}:{entity}:{id}` (e.g., `user-svc:profile:12345`)
Monitoring: Grafana dashboard `cache-performance` shows hit/miss rates per service"""
    },
    {
        "id": "session_011",
        "filename": "2025-04-08_logging_standards.md",
        "content": """# Session: Logging Standards Agreement
Date: 2025-04-08
Project: platform-wide

Agreed on structured logging standards across all services:
- Format: JSON lines
- Required fields: timestamp, level, service, trace_id, message
- Optional: user_id, request_id, duration_ms, error_stack

Log levels:
- ERROR: requires investigation within 24h
- WARN: should be reviewed weekly
- INFO: normal operations (request lifecycle, key business events)
- DEBUG: only enabled in non-prod

Shipping: all logs go to Datadog via the dd-agent sidecar in k8s.
Retention: 15 days hot (searchable), 90 days cold (S3 archive).
Cost: ~$2,300/month for current log volume (estimated 50GB/day).

Library: we standardized on `structlog` for Python services.
Config template: `shared/logging_config.py`"""
    },
    {
        "id": "session_012",
        "filename": "2025-04-10_load_testing.md",
        "content": """# Session: Load Testing Results
Date: 2025-04-10
Project: payment-service

Ran load tests ahead of the summer sale event. Tool: k6 (scripts in `tests/load/`).

Results at 2x expected peak (1000 RPS):
- Payment creation: P99 280ms, 0 errors
- Payment status check: P99 45ms, 0 errors
- Webhook processing: P99 520ms, 0.02% timeout errors (acceptable)

At 5x peak (2500 RPS):
- Payment creation: P99 1.2s, 0.1% errors (DB connection pool exhaustion)
- Recommended: increase pool from 20 to 50 connections

Infrastructure:
- 4 pods, 2 CPU / 4GB each
- Auto-scaling threshold: 70% CPU
- DB: RDS Postgres r6g.xlarge (currently at 40% CPU during peak)

Bottleneck identified: the idempotency key lookup does a full table scan above 10M rows.
Need to add an index on `idempotency_keys(key, created_at)` before the sale."""
    },
    {
        "id": "session_013",
        "filename": "2025-04-12_gdpr_compliance.md",
        "content": """# Session: GDPR Data Deletion Implementation
Date: 2025-04-12
Project: user-service

Implemented the right-to-erasure flow:
1. User requests deletion via `/api/v2/me/delete`
2. 30-day grace period (soft delete - `deleted_at` timestamp set)
3. After 30 days, hard delete job runs and removes:
   - User record
   - All associated orders (anonymized, not deleted - legal requirement)
   - Payment methods
   - Session data
   - Audit logs (retained but PII redacted)

The deletion job is an Airflow DAG: `user_hard_delete` (runs daily at 04:00 UTC).
Orders are anonymized by replacing user fields with a hash: `DELETED_USER_{sha256(user_id)[:8]}`.

Data subject access requests (DSAR) are handled by `scripts/export_user_data.py` -
exports all user data as a ZIP file within 48 hours (SLA from legal).

Compliance dashboard: Retool app `gdpr-compliance` tracks pending deletions and DSARs."""
    },
    {
        "id": "session_014",
        "filename": "2025-04-14_microservice_communication.md",
        "content": """# Session: Inter-Service Communication Patterns
Date: 2025-04-14
Project: platform

Documented our service communication patterns:

Synchronous (HTTP/gRPC):
- Service-to-service auth: mTLS with certificates from internal CA
- Timeout policy: 5s default, 30s for report generation
- Retry policy: 3 retries with exponential backoff for 5xx errors
- Circuit breaker: opens after 5 consecutive failures, half-open after 30s

Asynchronous (Kafka):
- Event-driven for cross-domain communication
- Topics named: `{domain}.{entity}.{event}` (e.g., `payments.order.completed`)
- Consumer groups named: `{consuming-service}-{purpose}`
- Dead letter queue: `{topic}.dlq` with 7-day retention

Service mesh: Istio on k8s handles mTLS, load balancing, and observability.
Service registry: Consul for non-k8s services (legacy).

gRPC proto files: `proto/` directory in each service repo, compiled in CI."""
    },
    {
        "id": "session_015",
        "filename": "2025-04-16_frontend_performance.md",
        "content": """# Session: Frontend Performance Audit
Date: 2025-04-16
Project: web-app

Lighthouse scores before optimization: Performance 42, Accessibility 78, Best Practices 85.

Issues found:
1. Bundle size: 2.4MB (uncompressed) - main culprit: moment.js (300KB) and lodash (full import)
2. No code splitting - entire app loaded on first page
3. Images not optimized (PNG screenshots at 4MB each)
4. No preconnect hints for API/CDN origins

Fixes:
1. Replaced moment.js with dayjs (2KB), tree-shook lodash imports → bundle now 890KB
2. Added route-based code splitting with React.lazy → initial bundle 240KB
3. Converted images to WebP, added responsive srcset → largest image now 180KB
4. Added preconnect for api.example.com and cdn.example.com

Results: Lighthouse Performance score: 91. LCP: 1.2s (was 4.8s). FID: 12ms (was 180ms).

Build config: `vite.config.ts` with manual chunks for vendor libraries."""
    },
    {
        "id": "session_016",
        "filename": "2025-04-18_incident_response.md",
        "content": """# Session: Incident Response Runbook Update
Date: 2025-04-18
Project: operations

Updated the incident response process after the April 15 outage (45 minutes of downtime):

Severity levels:
- SEV1: Full outage or data loss. Response time: 5 min. War room immediately.
- SEV2: Degraded service affecting >10% users. Response: 15 min.
- SEV3: Minor issue, workaround available. Response: 1 hour.
- SEV4: Cosmetic/non-urgent. Normal sprint work.

On-call rotation: weekly, handoff on Mondays at 10am EST.
Escalation path: on-call → team lead → VP Eng → CTO

Post-incident:
- Blameless post-mortem within 48 hours
- Action items tracked in Linear project "INCIDENTS"
- Follow-up review in weekly eng sync

PagerDuty services configured per team. Alert routing rules in `infra/pagerduty/terraform/`."""
    },
    {
        "id": "session_017",
        "filename": "2025-04-20_database_sharding.md",
        "content": """# Session: Database Sharding Discussion
Date: 2025-04-20
Project: order-service

The orders table hit 500M rows. Query performance degrading despite indexes.

Sharding strategy decided:
- Shard key: customer_id (hash-based, 16 shards)
- Why customer_id: most queries are scoped to a single customer
- Trade-off: cross-customer reports now require scatter-gather (acceptable for analytics)

Implementation plan:
1. Phase 1: Logical sharding with Citus extension (no app changes needed)
2. Phase 2: Physical sharding if single-node Citus can't handle growth
3. Timeline: Phase 1 by end of Q2 2025

Current setup: single RDS Postgres r6g.2xlarge (500GB storage, 85% utilized)
Target: 16 logical shards on Citus, same hardware initially

Library: using `django-multitenant` for tenant-scoped queries.
Migration script: `scripts/shard_migration/prepare_sharding.py`"""
    },
    {
        "id": "session_018",
        "filename": "2025-04-22_secrets_management.md",
        "content": """# Session: Secrets Management Overhaul
Date: 2025-04-22
Project: infrastructure

Migrating from `.env` files to HashiCorp Vault for all secrets.

Vault setup:
- URL: https://vault.internal.example.com
- Auth method: Kubernetes service account (k8s workloads), OIDC (humans)
- Secret engines: KV v2 for static secrets, Transit for encryption-as-a-service
- Path convention: `secret/{environment}/{service}/{key}`

Migration status:
- payment-service: ✅ complete
- user-service: ✅ complete
- auth-service: 🔄 in progress (2 secrets remaining)
- notification-service: ❌ not started
- search-service: ❌ not started

Rotation policy:
- DB passwords: 90 days
- API keys: 180 days (or on suspected compromise)
- TLS certs: auto-rotated by cert-manager (30-day validity)

Emergency rotation runbook: `docs/runbooks/secret-rotation.md`"""
    },
    {
        "id": "session_019",
        "filename": "2025-04-24_testing_strategy.md",
        "content": """# Session: Testing Pyramid Agreement
Date: 2025-04-24
Project: platform-wide

Agreed on testing standards:

Unit tests:
- Coverage target: 80% line coverage (not enforced as gate, tracked as metric)
- Mock external dependencies, not internal modules
- Framework: pytest with fixtures

Integration tests:
- Test actual DB queries against test database (Docker Compose)
- Test inter-service contracts with contract tests (Pact)
- Run in CI on every PR

E2E tests:
- Critical user journeys only (login, checkout, data export)
- Run with Playwright
- Executed post-deploy to staging, gate to prod
- Max 10 minutes total runtime (currently 7 min)

Test database: ephemeral Postgres in Docker, migrations run fresh each time.
Fixtures: factory_boy for model factories (`tests/factories/`).
CI test config: `.github/workflows/test.yml` - runs unit + integration in parallel."""
    },
    {
        "id": "session_020",
        "filename": "2025-04-26_cost_optimization.md",
        "content": """# Session: Cloud Cost Optimization
Date: 2025-04-26
Project: infrastructure

Monthly AWS bill: $47,000. Target: reduce by 20% ($9,400/month savings).

Findings:
1. RDS: 3 dev databases running r6g.xlarge ($1,200/month each) - should be t3.medium ($150/month)
   Savings: $3,150/month
2. EC2: 8 instances in staging never stopped on weekends
   Savings: $1,800/month (with scheduling)
3. S3: 2TB of old log archives in Standard tier, should be Glacier
   Savings: $35/month (minimal but good hygiene)
4. NAT Gateway: $2,100/month - can use VPC endpoints for S3/DynamoDB traffic
   Savings: $800/month
5. Unused EBS volumes: 12 detached volumes totaling 2.4TB
   Savings: $240/month

Quick wins total: $6,025/month. Remaining gap: reserved instances for production RDS.

Implemented so far: #1, #5. Scheduled: #2 (needs Lambda for stop/start). Planning: #4.
Tracking: spreadsheet in Google Drive "AWS Cost Optimization 2025" """
    },
    {
        "id": "session_021",
        "filename": "2025-04-28_monitoring_setup.md",
        "content": """# Session: Observability Stack Setup
Date: 2025-04-28
Project: infrastructure

Finalized our observability stack:

Metrics: Prometheus + Grafana
- Scrape interval: 15s
- Retention: 30 days local, 1 year in Thanos
- Key dashboards: service-overview, database-health, cache-performance, k8s-resources

Traces: Jaeger (OpenTelemetry SDK in all services)
- Sampling: 10% in prod, 100% in staging
- Trace propagation: W3C TraceContext headers
- Storage: Elasticsearch (shared with log search)

Logs: Datadog (via dd-agent sidecar)
- Already covered in session_011

Alerting: Prometheus Alertmanager → PagerDuty
- Alert rules in `infra/prometheus/alerts/` (Terraform-managed)
- Silence rules for maintenance windows in Alertmanager UI

SLOs defined:
- API availability: 99.9% (allows 43 min downtime/month)
- Payment processing: 99.99% (allows 4.3 min downtime/month)
- Search latency P99: < 500ms"""
    },
    {
        "id": "session_022",
        "filename": "2025-04-30_email_service_migration.md",
        "content": """# Session: Email Service Migration (SendGrid → SES)
Date: 2025-04-30
Project: notification-service

Migrating from SendGrid to AWS SES for cost reasons.
SendGrid bill: $3,200/month for 2M emails. SES estimate: $200/month for same volume.

Migration plan:
1. Set up SES in production region (us-east-1) ✅
2. Verify sending domain (example.com) with DKIM/SPF ✅
3. Request production access (out of sandbox) ✅
4. Implement SES adapter in notification service 🔄
5. Shadow-send: send via both, compare deliverability for 2 weeks
6. Cut over to SES only

Template system: moving from SendGrid dynamic templates to SES templates stored in S3.
Template files: `notifications/templates/` (Jinja2 format).

Bounce/complaint handling: SES → SNS → Lambda → updates user preferences.
Suppression list synced daily from SES to our DB (`email_suppressions` table).

Key metric to watch: deliverability rate (currently 98.2% on SendGrid)."""
    },
    {
        "id": "session_023",
        "filename": "2025-05-01_graphql_gateway.md",
        "content": """# Session: GraphQL Gateway Evaluation
Date: 2025-05-01
Project: platform

Evaluated adding a GraphQL gateway in front of our REST microservices.

Decision: YES, implement with Apollo Federation.

Reasons:
- Frontend team making 5-8 REST calls per page load (waterfall problem)
- Mobile app needs different response shapes than web
- Type safety between frontend and backend

Architecture:
- Apollo Router as the gateway (Rust-based, performant)
- Each service exposes a subgraph (using @apollo/subgraph)
- Schema composition in CI (rover CLI)
- Persisted queries for production (no arbitrary queries from clients)

Performance budget: gateway adds < 10ms P99 latency overhead.

Timeline: MVP with user-service and order-service subgraphs by end of May.
Config: `gateway/supergraph.yaml` for composition config.
Client: Apollo Client 3.x on web, Apollo Kotlin on Android, Apollo iOS on iOS."""
    },
    {
        "id": "session_024",
        "filename": "2025-05-02_deployment_strategy.md",
        "content": """# Session: Deployment Strategy Review
Date: 2025-05-02
Project: infrastructure

Current: rolling deployment (k8s default). Problems: slow rollback, mixed versions serving traffic.

New strategy: Blue-Green with canary phase.

Flow:
1. Deploy new version to "green" environment (0% traffic)
2. Run smoke tests against green
3. Canary: shift 5% traffic to green for 10 minutes
4. Monitor error rate and latency during canary
5. If healthy: shift to 100%. If not: instant rollback (shift back to blue)

Implementation: Istio VirtualService for traffic splitting.
Rollback time: < 5 seconds (just update traffic weights).

Canary criteria (auto-promotion):
- Error rate < 0.5% (compared to blue baseline)
- P99 latency < 2x blue baseline
- No OOM kills

Tool: Flagger (k8s operator) manages the canary lifecycle automatically.
Config: `k8s/flagger/canary.yaml` per service.

Current deploy frequency: 3-4 times/day. Target: 10+/day with confidence."""
    },
    {
        "id": "session_025",
        "filename": "2025-05-03_ml_model_serving.md",
        "content": """# Session: ML Model Serving Architecture
Date: 2025-05-03
Project: recommendations-service

Set up model serving for the product recommendation engine.

Architecture:
- Training: runs weekly in SageMaker (collaborative filtering + content-based hybrid)
- Model artifact: stored in S3 at `s3://ml-models-prod/recommendations/latest/`
- Serving: TorchServe behind an internal ALB
- Input: user_id + context (current page, cart contents)
- Output: ranked list of 20 product IDs with scores

Performance:
- Inference latency: P50 12ms, P99 45ms
- Model size: 850MB (loaded in GPU memory)
- Throughput: 5000 inferences/second per GPU
- Hardware: 2x g4dn.xlarge instances

Fallback: if model service is unavailable, fall back to popularity-based ranking
(precomputed hourly, stored in Redis key `recommendations:popular:{category}`).

A/B test: 50% of users on ML recommendations, 50% on popularity.
Results after 2 weeks: ML model shows +12% click-through, +8% conversion."""
    },
    {
        "id": "session_026",
        "filename": "2025-05-03_oauth_provider_setup.md",
        "content": """# Session: OAuth Provider Configuration
Date: 2025-05-03
Project: auth-service

Added OAuth login support for Google, GitHub, and Apple.

Configuration:
- Google: Client ID `812345678-abc.apps.googleusercontent.com`, scopes: openid, email, profile
- GitHub: Client ID `gh-prod-abc123`, scopes: read:user, user:email
- Apple: Service ID `com.example.app.auth`, using Sign In with Apple JS

Callback URLs: `https://auth.example.com/oauth/{provider}/callback`

Flow:
1. Frontend redirects to provider
2. Provider redirects back with auth code
3. Backend exchanges code for tokens
4. Creates/links user account
5. Issues our own JWT (same as password login)

Account linking: if email matches existing account, prompt user to link (don't auto-link for security).
New accounts from OAuth skip email verification (provider already verified it).

Config file: `auth/oauth_providers.yaml` (client IDs only, secrets in Vault).
Rate limit on OAuth endpoints: 10 requests/minute per IP (prevents brute force)."""
    },
    {
        "id": "session_027",
        "filename": "2025-05-04_queue_processing.md",
        "content": """# Session: Background Job Processing
Date: 2025-05-04
Project: platform

Standardized background job processing across services.

Stack: Celery + Redis as broker.
- Redis broker: jobs-redis-prod (separate from cache Redis)
- Result backend: not used (fire-and-forget pattern)
- Concurrency: 8 workers per pod, prefork pool

Queue priorities:
- `critical`: payment webhooks, auth events (processed within 1s)
- `default`: emails, notifications, analytics events (processed within 30s)
- `bulk`: reports, exports, batch operations (processed within 5 min)

Monitoring:
- Flower dashboard for real-time queue depth
- Alert if `critical` queue depth > 100 for more than 30 seconds
- Alert if `default` queue depth > 10,000

Dead letter handling: failed jobs after 3 retries go to `{queue}.dlq` Redis list.
DLQ review: weekly manual review, script `scripts/review_dlq.py` shows failed jobs with tracebacks.

Config: `celery_config.py` in each service, inherits from `shared/celery_base.py`."""
    },
    {
        "id": "session_028",
        "filename": "2025-05-04_accessibility_audit.md",
        "content": """# Session: Accessibility Audit Results
Date: 2025-05-04
Project: web-app

External accessibility audit completed. Target: WCAG 2.1 AA compliance.

Critical issues (must fix):
1. Form inputs missing associated labels (47 instances across 12 pages)
2. Color contrast ratio below 4.5:1 on secondary buttons (ratio: 3.2:1)
3. No skip navigation link
4. Modal dialogs not trapping focus
5. Dynamic content updates not announced to screen readers

Moderate issues:
1. Tab order incorrect on checkout page
2. Some icons used as buttons lack aria-label
3. Error messages not associated with form fields via aria-describedby

Timeline: Critical fixes by May 30, moderate by June 15.

Testing tools used: axe-core (automated), NVDA + JAWS (manual screen reader testing).
Automated testing added to CI: `jest-axe` for component tests, Lighthouse CI for pages.

Design system update: all new components must pass aXe checks before merge.
Component library: `packages/ui/src/components/` - each has accessibility tests."""
    },
    {
        "id": "session_029",
        "filename": "2025-05-05_api_documentation.md",
        "content": """# Session: API Documentation Overhaul
Date: 2025-05-05
Project: platform

Moved from manually maintained Markdown docs to auto-generated OpenAPI specs.

Setup:
- OpenAPI 3.1 specs generated from code annotations (FastAPI auto-generates these)
- Hosted on Redocly at docs.example.com
- Versioned: each API version has its own spec file
- CI validates spec changes and generates changelogs

Developer portal features:
- Interactive "try it" console (proxied through a sandbox environment)
- Authentication: developers get sandbox API keys automatically
- Rate limit info shown per endpoint
- Code samples in Python, JavaScript, Go, and cURL

SDK generation: openapi-generator creates client SDKs for Python and TypeScript.
Published to internal PyPI and npm registry after each API release.

Spec files: `docs/openapi/v2.yaml`, `docs/openapi/v3.yaml`
Redocly config: `redocly.yaml` in repo root.

Analytics: tracking which endpoints are most viewed and which have the highest error rates
in sandbox (indicates confusing API design)."""
    },
    {
        "id": "session_030",
        "filename": "2025-05-05_kubernetes_resource_limits.md",
        "content": """# Session: Kubernetes Resource Tuning
Date: 2025-05-05
Project: infrastructure

After the April OOM incidents, standardized resource limits across all services.

Guidelines:
- Requests = what the service actually uses under normal load (from metrics, P90 over 7 days)
- Limits = 2x requests for CPU, 1.5x requests for memory
- No limits on CPU in non-prod (prevents throttling during development)

Per-service settings (production):
| Service | CPU Request | CPU Limit | Mem Request | Mem Limit |
|---------|------------|-----------|-------------|-----------|
| payment-service | 500m | 1000m | 512Mi | 768Mi |
| user-service | 250m | 500m | 256Mi | 384Mi |
| search-service | 1000m | 2000m | 2Gi | 3Gi |
| notification-service | 250m | 500m | 384Mi | 576Mi |
| gateway | 500m | 1000m | 512Mi | 768Mi |

HPA (Horizontal Pod Autoscaler) config:
- Scale up: CPU > 70% average for 2 minutes
- Scale down: CPU < 30% for 5 minutes
- Min replicas: 2 (prod), 1 (staging)
- Max replicas: 10 (prod), 3 (staging)

Resource quotas per namespace in `k8s/quotas/` (Terraform-managed)."""
    },
]

# Questions with gold answers for evaluation
QUESTIONS = [
    {
        "id": "q01",
        "question": "What is the retry configuration for the Stripe webhook handler?",
        "gold_answer": "Exponential backoff with jitter, starting at 2 seconds, max 5 retries.",
        "relevant_doc": "session_001"
    },
    {
        "id": "q02",
        "question": "What are the TTLs for access tokens and refresh tokens in the auth service?",
        "gold_answer": "Access token: 15 minutes. Refresh token: 7 days. Rotation grace period: 30 seconds.",
        "relevant_doc": "session_003"
    },
    {
        "id": "q03",
        "question": "How much did the CI pipeline time improve after optimization?",
        "gold_answer": "From 18 minutes down to 6 minutes.",
        "relevant_doc": "session_005"
    },
    {
        "id": "q04",
        "question": "What was the root cause of the memory leak in the notification service?",
        "gold_answer": "WebSocket connections were held in a dict (active_connections) but never cleaned up when clients disconnected ungracefully.",
        "relevant_doc": "session_006"
    },
    {
        "id": "q05",
        "question": "What sharding strategy was chosen for the orders table and why?",
        "gold_answer": "Hash-based sharding on customer_id with 16 shards, because most queries are scoped to a single customer.",
        "relevant_doc": "session_017"
    },
    {
        "id": "q06",
        "question": "What is the current monthly AWS bill and what's the savings target?",
        "gold_answer": "$47,000/month, target is 20% reduction ($9,400/month savings).",
        "relevant_doc": "session_020"
    },
    {
        "id": "q07",
        "question": "What's the SLO for payment processing availability?",
        "gold_answer": "99.99%, which allows 4.3 minutes of downtime per month.",
        "relevant_doc": "session_021"
    },
    {
        "id": "q08",
        "question": "Why is the team migrating from SendGrid to SES?",
        "gold_answer": "Cost reasons. SendGrid is $3,200/month for 2M emails, SES estimate is $200/month for the same volume.",
        "relevant_doc": "session_022"
    },
    {
        "id": "q09",
        "question": "What are the canary promotion criteria for the blue-green deployment?",
        "gold_answer": "Error rate < 0.5% compared to blue baseline, P99 latency < 2x blue baseline, no OOM kills.",
        "relevant_doc": "session_024"
    },
    {
        "id": "q10",
        "question": "What's the performance improvement from the ML recommendation model compared to popularity-based ranking?",
        "gold_answer": "+12% click-through rate and +8% conversion rate.",
        "relevant_doc": "session_025"
    },
    {
        "id": "q11",
        "question": "How long is the grace period before a user's data is hard-deleted after they request account deletion?",
        "gold_answer": "30 days.",
        "relevant_doc": "session_013"
    },
    {
        "id": "q12",
        "question": "What Elasticsearch version and index size is the product search running on?",
        "gold_answer": "Elasticsearch 8.11, index products_v3 with 12GB and 4.2M documents.",
        "relevant_doc": "session_004"
    },
    {
        "id": "q13",
        "question": "What's the cache hit rate for the L2 Redis cache?",
        "gold_answer": "92% hit rate, mostly for product catalog and config data.",
        "relevant_doc": "session_010"
    },
    {
        "id": "q14",
        "question": "What's the current rollout percentage of the new-checkout-flow feature flag?",
        "gold_answer": "25%, targeting users with account age > 30 days.",
        "relevant_doc": "session_007"
    },
    {
        "id": "q15",
        "question": "What caused the nightly ETL pipeline to fail for 3 nights?",
        "gold_answer": "An upstream table (raw_events) had a schema change - a new column event_metadata was added as NOT NULL without a default, breaking the INSERT from the Kafka consumer.",
        "relevant_doc": "session_008"
    },
    {
        "id": "q16",
        "question": "What's the naming convention for Kafka topics?",
        "gold_answer": "{domain}.{entity}.{event} (e.g., payments.order.completed).",
        "relevant_doc": "session_014"
    },
    {
        "id": "q17",
        "question": "What were the Lighthouse performance scores before and after the frontend optimization?",
        "gold_answer": "Before: 42. After: 91.",
        "relevant_doc": "session_015"
    },
    {
        "id": "q18",
        "question": "What are the queue priority levels for background jobs and their processing time targets?",
        "gold_answer": "Critical: within 1s. Default: within 30s. Bulk: within 5 minutes.",
        "relevant_doc": "session_027"
    },
    {
        "id": "q19",
        "question": "What OAuth providers are configured and what's the account linking policy?",
        "gold_answer": "Google, GitHub, and Apple. If email matches existing account, prompt user to link (don't auto-link for security).",
        "relevant_doc": "session_026"
    },
    {
        "id": "q20",
        "question": "What's the HPA scale-up threshold for production Kubernetes pods?",
        "gold_answer": "CPU > 70% average for 2 minutes.",
        "relevant_doc": "session_030"
    },
]
