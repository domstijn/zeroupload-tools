# DelegateOps (`jira-delegated-field-version-admin`)

**Scoped Delegated Admin for Jira Cloud Custom Field Options, Release Versions & Components — Built natively on `Runs on Atlassian` (Zero-Egress Forge).**

DelegateOps lets Jira Cloud Global Administrators delegate bounded maintenance of specific `(fieldId, contextId)` custom field options and cross-project versions/components to named Jira users or groups without granting site-wide `ADMINISTER` permissions.

## Security & `Runs on Atlassian` Architecture
- **Zero External Egress**: `manifest.yml` declares **zero** `permissions.external` entries and makes zero outbound network calls outside Atlassian Cloud.
- **5 Least-Privilege Scopes**:
  - `read:jira-work` — Read Jira custom field metadata, context options, project versions, and components.
  - `read:jira-user` — Resolve caller group memberships (`context.accountId`) and verify component lead accounts.
  - `manage:jira-configuration` — Execute batched Jira REST API v3 custom field option creates/updates/deletes (only after policy authorization).
  - `manage:jira-project` — Synchronize versions and components across authorized target projects.
  - `storage:app` — Persist delegation policies, 230 KiB chunked SHA-256 snapshots, and audit entries inside Atlassian `@forge/kvs`.
- **Fail-Closed Authorization & Licensing**: Server-side identity (`context.accountId`), Global Admin verification (`/rest/api/3/mypermissions?permissions=ADMINISTER`), expiry checks, default soft-disable (`allowDelete=false`), and automatic read-only fallback (`LICENSE_INACTIVE`) if unpaid above 10 Jira users.

## Repository File Map
- `manifest.yml` — Forge `nodejs24.x` (`arm64`) app manifest with `licensing.enabled: true`
- `package.json` — Node >=22 ESM Forge dependencies (`@forge/api`, `@forge/bridge`, `@forge/kvs`, `@forge/react`, `@forge/resolver`, `react`)
- `SPEC.md` & `DOMAIN_CONTRACT.md` — Verified Jira REST API v3 & Forge platform contract
- `src/core/policyEngine.mjs` — Policy validation, group/user resolution, expiry, delete-lock enforcement
- `src/core/optionDiff.mjs` — Locked-field guard, 5-type custom field allowlist, 1,000-option batch planner, soft-disable default
- `src/core/csvOptions.mjs` — UTF-8 BOM + strict RFC-4180 CSV parser & formula-safe exporter
- `src/core/versionComponentSync.mjs` — Idempotent multi-project version & component sync planner with calendar date & lead checks
- `src/core/kvsChunker.mjs` — Key-safe `@forge/kvs` 230 KiB snapshot chunker + SHA-256 reassembly
- `src/core/auditRollback.mjs` — Immutable audit entries & conflict-aware inverse diff rollback planner
- `src/jira/client.mjs` — Two-stage cascading POST / child-first DELETE executor with HTTP `429 Retry-After` backoff
- `src/resolvers/index.mjs` — Forge resolver dispatcher (`dispatchAction`) & live Jira/KVS bridge (`createLiveForgeBridge`)
- `src/frontend/index.jsx` — Forge UI Kit (`@forge/react`) Admin Policy Console, Project Workbench & Rollback Inspector
- `tests/` — Contract tests (`test_contract.py`), seeded property tests (`test_properties.py`), permanent regressions (`test_regressions.py`), and Jira/CSV fixtures (`tests/fixtures/`)

## Running Local Verification
```bash
cd projects/jira-delegated-field-version-admin
python3 tests/test_contract.py
python3 tests/test_properties.py
python3 tests/test_regressions.py
```

## Deploying to Jira Cloud via Atlassian Forge CLI
```bash
cd projects/jira-delegated-field-version-admin
npm install
npx @forge/cli login
npx @forge/cli register      # stamps your real Forge App ID into manifest.yml
npx @forge/cli lint
npx @forge/cli deploy --environment production
npx @forge/cli install
```
