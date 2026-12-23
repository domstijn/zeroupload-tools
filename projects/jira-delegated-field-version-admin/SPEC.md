# Product & Technical Spec: DelegateOps (`jira-delegated-field-version-admin`)

- **Ecosystem**: `saas-addon`
- **Host Software**: Jira Cloud (`Atlassian Marketplace Forge` — `Runs on Atlassian` zero-egress)
- **Monetization Provider**: Atlassian Marketplace Cloud Licensing (`licensing.enabled: true`)

## 1. Pain & Evidence
- **Exact Friction**: Jira Cloud forces binary permission boundaries between powerless Project Admins and full Global Jira Admins (`ADMINISTER`), drowning Jira Administrators in recurring weekly requests to add/disable/reorder dropdown and cascading select options, keep release versions synchronized across microservices projects, and maintain project components without granting site-wide admin privileges.
- **Marketplace Evidence URLs (Audited 2026-12-23 via `marketplace.atlassian.com/rest/2/addons`)**:
  - `https://marketplace.atlassian.com/apps/1212085/customfield-editor-for-jira` (`jiracustomfieldeditorplugin`: 456 Cloud installs, 3.47/5 stars, `$0.76/u/mo` @ 100u, repeated 1-star complaints over unclear locked-field limits)
  - `https://marketplace.atlassian.com/apps/1218691/subcomponents-component-hierarchy-release-packages-for-jira` (`net.brokenbuild.cloud.subcomponents`: 1,590 Cloud installs, 3.05/5 stars, `$0.70/u/mo` @ 100u)
  - `https://marketplace.atlassian.com/apps/1213870/version-component-sync-for-jira` (`net.collabsoft.plugins.jira.jira-version-sync`: 337 Cloud installs, 4.07/5 stars, `$0.96/u/mo` @ 100u, still `connect=True` approaching Jan 31, 2027 Connect EOS)
  - `https://marketplace.atlassian.com/apps/1222493/octo-component-version-subcomponents-and-sync-for-jira` (`octo-jexo-component-management`: 525 Cloud installs, `$1.45/u/mo` @ 100u)

## 2. Target Persona & Value Proposition
- **Who pays**: Jira Cloud Site/Organization Admins, Release Managers, and PMO/IT Operations teams at 50–1,000+ user companies.
- **10x Relief**: One `Runs on Atlassian` zero-egress Forge app combining:
  1. **Least-Privilege Delegation Policies**: Delegate specific `(fieldId, contextId)` custom fields or target `projectIds` to named Jira users or groups with optional expiry and delete-lock protection.
  2. **Pre-Flight Diff, CSV Sync & Cascading Editor**: Preview exact creates/updates/disables before mutating up to 1,000 options/batch via Jira REST v3.
  3. **Cross-Project Version & Component Sync**: Idempotent multi-project release and component rollouts with ISO date and active-lead checks.
  4. **KVS Snapshot Rollback & Audit Trail**: 230 KiB chunked pre/post snapshots inside Atlassian `@forge/kvs` with conflict-aware 1-click rollback.

## 3. Free vs. Pro Feature Split (Atlassian Marketplace Native Billing)
- **Free Tier (`<= 10` Jira users / 30-day enterprise evaluation)**: Full delegated editing, pre-flight diff preview, CSV import/export, cross-project sync, audit log, and 1-click rollback for teams up to 10 users (0% Atlassian revenue share up to `$1M` lifetime Forge revenue).
- **Paid Commercial Tiers (`> 10` users)**: Automated Atlassian Marketplace user-tier subscription (`$0.45/user/month` at 100 users = `$45/mo`, undercutting fragmented incumbents costing `$70–$145/mo` per capability); expired/unlicensed instances drop to safe read-only audit/history view (`LICENSE_INACTIVE`).

## 4. Minimal Architecture & File Map (`nodejs24.x` ESM Forge App)
- `manifest.yml` — Zero-egress `Runs on Atlassian` Forge manifest (`nodejs24.x`, `licensing.enabled: true`, 5 least-privilege Jira/KVS scopes, zero external domains)
- `package.json` — Node >=22 ESM configuration
- `DOMAIN_CONTRACT.md` — Verified Jira REST API v3 & Forge platform oracles, state machines, invariants, failure modes
- `TEST_MATRIX.md` — Full `TC-001`..`TC-018` contract matrix across all 6 mandatory categories
- `src/core/policyEngine.mjs` — `validatePolicy`, `authorizeAction` (server-side `context.accountId`, anti-spoof, expiry, delete lock)
- `src/core/optionDiff.mjs` — `assertEditableField`, `computeOptionDiff`, `applyOptionDiffToState` (`MAX_OPTION_BATCH = 1000`, soft-disable default)
- `src/core/csvOptions.mjs` — `parseOptionsCsv` (UTF-8 BOM, RFC 4180 quotes, orphan cascading checks), `exportOptionsCsv` (formula-injection neutralization)
- `src/core/versionComponentSync.mjs` — `planVersionSync`, `planComponentSync` (ISO date validation, `assigneeType` enum, inactive lead rejection)
- `src/core/kvsChunker.mjs` — `validateKvsKey`, `chunkSnapshot`, `reassembleChunks` (`<= 230 KiB` chunks + SHA-256 checksums)
- `src/core/auditRollback.mjs` — `buildAuditEntry`, `planRollback` (conflict-aware inverse diff)
- `src/jira/client.mjs` — `executeBatchedMutations` (`429 Retry-After` backoff + partial per-project failure isolation)
- `src/resolvers/index.mjs` — Forge UI Kit resolver entrypoint (`handler`, `evaluateLicense`)
- `src/frontend/index.jsx` — Admin Policy Console + Project Workbench + Rollback Inspector UI
- `tests/` — Strict Red-Green TDD contract (`test_contract.py`), seeded property (`test_properties.py`), and Jira/CSV fixtures (`tests/fixtures/`)

## 5. Verification Plan
1. `python3 scripts/quality_gate.py check-contract --slug jira-delegated-field-version-admin` & `record-red-phase` before writing `src/`
2. `python3 scripts/quality_gate.py check-tdd --slug jira-delegated-field-version-admin` & `check-audit --slug jira-delegated-field-version-admin` before `STAGE_4_LAUNCH`
3. `python3 scripts/ship_check.py --slug jira-delegated-field-version-admin --package` & `check-pilot --slug jira-delegated-field-version-admin` before `COMPLETED`
