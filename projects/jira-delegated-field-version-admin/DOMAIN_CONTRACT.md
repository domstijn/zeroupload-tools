# Domain Contract: DelegateOps (`jira-delegated-field-version-admin`)

- **Host Software / Ecosystem**: Jira Cloud (`Atlassian Marketplace Forge` / `saas-addon`)
- **Last Verified Against Oracles**: `2026-12-23`

## Primary Sources & Domain Oracles
Every rule, REST schema field, scope requirement, storage limit, and zero-egress constraint in this project cites official Atlassian developer documentation verified on `2026-12-23`:

1. **Primary Docs / Spec URLs**:
   - Jira Cloud REST API v3 Issue Custom Field Options (`GET/POST/PUT /rest/api/3/field/{fieldId}/context/{contextId}/option`, `PUT .../option/move`, `DELETE .../option/{optionId}`): `https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-custom-field-options/`
   - Jira Cloud REST API v3 Custom Fields & Lock Metadata (`GET /rest/api/3/field/search`): `https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-fields/`
   - Jira Cloud REST API v3 Project Versions (`GET /rest/api/3/project/{projectIdOrKey}/versions`, `POST /rest/api/3/version`, `PUT /rest/api/3/version/{id}`): `https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-project-versions/`
   - Jira Cloud REST API v3 Project Components (`GET /rest/api/3/project/{projectIdOrKey}/components`, `POST /rest/api/3/component`, `PUT /rest/api/3/component/{id}`): `https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-project-components/`
   - Jira Cloud REST API v3 Permissions & User Groups (`GET /rest/api/3/mypermissions?permissions=ADMINISTER`, `GET /rest/api/3/user/groups?accountId=...`): `https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-permissions/`
   - Atlassian Forge Scopes (`read:jira-work`, `read:jira-user`, `manage:jira-configuration`, `manage:jira-project`, `storage:app`), `@forge/api` (`asUser`/`asApp`), and `@forge/kvs` Limits: `https://developer.atlassian.com/platform/forge/runtime-reference/storage-api/`
   - Atlassian Forge Licensing & `Runs on Atlassian` Zero-Egress Rules (`licensing.enabled: true`, `context.license`, no `permissions.external`): `https://developer.atlassian.com/platform/forge/add-licensing-to-your-app/`
2. **Official Validator / Sandbox Schema**: Jira Cloud OpenAPI v3 REST specification + `Runs on Atlassian` `manifest.yml` schema (`nodejs24.x`, zero `permissions.external`).
3. **Practitioner Ground Truth / Sample Fixtures**: `tests/fixtures/` (`jira_fields_sample.json`, `context_options_cascading.json`, `project_versions_components.json`, `bulk_options_import.csv`, `bulk_options_malformed.csv`).

## State Machine & Flows

| Flow / State | Trigger | Allowed Next States | Idempotency / Retry Rule |
| :--- | :--- | :--- | :--- |
| `DELEGATION_POLICY_AUTH` | Resolver invoked by UI (`context.accountId`, `context.license`) | `AUTHORIZED` \| `DENIED` \| `LICENSE_INACTIVE` | Server-side only: ignores payload `actor`/`asAdmin` flags; default-deny unless enabled non-expired policy or verified `ADMINISTER` check passes. |
| `OPTION_DIFF_PREVIEW` | Authorized caller submits desired options or CSV | `NO_OP` \| `DIFF_READY` \| `VALIDATION_FAILED` | Pure function keyed on `(parentValue, value)` or existing `id`; re-running after apply emits `hasChanges=false`. |
| `VERSION_COMPONENT_SYNC` | Authorized caller syncs source version/component to project list | `SYNC_PLANNED` \| `COMPLETED` \| `PARTIAL_FAILURE` | Skips matching project entities; retries HTTP `429` using `Retry-After` up to `maxRetries=3`; isolates per-project errors without dropping trace. |
| `AUDIT_AND_ROLLBACK` | Mutation batch committed with pre-mutation snapshot | `LOGGED` \| `ROLLED_BACK` \| `CONFLICT_DETECTED` | Snapshot chunked in `@forge/kvs` at `<= 230 KiB` with SHA-256 checksum; rollback flags external post-op edits instead of blind overwrite. |

## Mathematical & Structural Invariants
1. **Batch Sizing & API Payload Invariants**:
   - Custom field option `POST` and `PUT` batches MUST be sliced to `<= 1,000` options per Jira REST API v3 request.
   - Option `POST` payloads MUST NOT contain `id`; option `PUT` payloads MUST include existing `id`; cascading child options MUST reference valid `optionId` of an already-created or existing parent option (parents always created before children).
2. **Storage & Key-Value Invariants (`@forge/kvs`)**:
   - Every KVS key MUST be `1..500` characters and strictly satisfy `/^(?!\s+$)[a-zA-Z0-9:._\s-#]+$/` (`:` delimiters only; `/` forbidden).
   - Every chunk payload written to KVS MUST be `<= 230 KiB` (`235,520` bytes, strictly under Atlassian's `240 KiB` RAW limit), encoded cleanly with exact byte-size and SHA-256 integrity verification on reassembly.
3. **Uniqueness, Field Safety, Date & Enum Invariants**:
   - Editable fields MUST NOT have `isLocked: true` and `schema.custom` MUST belong to the 5 Jira option-field allowlist types (`select`, `multiselect`, `radiobuttons`, `multicheckboxes`, `cascadingselect`).
   - Option labels MUST be unique within each `(parentOptionId)` level; `allowDelete !== true` converts removals into `PUT { disabled: true }` rather than destructive `DELETE`.
   - Version `startDate` / `releaseDate` MUST pass strict `YYYY-MM-DD` regex AND valid calendar checks.
   - Component `assigneeType` MUST belong to `{PROJECT_DEFAULT, COMPONENT_LEAD, PROJECT_LEAD, UNASSIGNED}`; inactive `leadAccountId` fails fast with `INACTIVE_COMPONENT_LEAD`.
4. **CSV Encoding, Delimiter & Injection Neutralization**:
   - `parseOptionsCsv` strips UTF-8 BOM (`\uFEFF`), accepts CRLF/LF and RFC 4180 quotes, and rejects orphan cascading children or duplicate rows with exact 1-indexed line numbers.
   - `exportOptionsCsv` neutralizes spreadsheet formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`) with a leading `'` ONLY inside CSV output cells while preserving raw Jira API values verbatim.

## Failure Modes & Honest Errors

| Failure Condition | Exact User-Visible Behavior / Message | Test Case ID |
| :--- | :--- | :--- |
| Locked field (`isLocked: true`) or non-option field type | Reject immediately with explicit `FIELD_LOCKED` or `UNSUPPORTED_FIELD_TYPE` error citing field ID and custom schema | `TC-007`, `TC-008` |
| Malformed CSV / duplicate values / bad ISO date / inactive component lead | Fail fast with specific code (`DUPLICATE_OPTION_VALUE`, `ORPHAN_CASCADING_PARENT`, `INVALID_ISO_DATE`, `INACTIVE_COMPONENT_LEAD`) and row number | `TC-008`, `TC-009` |
| Jira REST `429` rate limit or per-project `403`/`400` in multi-project batch | Honor `Retry-After` up to `maxRetries`; preserve partial success/failure report per project with exact HTTP status | `TC-010`, `TC-011` |
| Spoofed admin flag, expired policy, wildcard policy, or unauthorized `option_delete` | Default-deny with `DENIED` / `POLICY_EXPIRED` / `DELETE_DISABLED` / `INVALID_POLICY_WILDCARD`; never trust client `actor`/`asAdmin` payload | `TC-013`, `TC-014` |
| External admin modified entity after snapshot (`afterState != currentLiveState`) | Detect drift and emit structured `conflicts` entry in rollback plan rather than silently overwriting | `TC-012` |

## Open Unverified Items
None — all Jira REST API v3 endpoints, Forge permissions/scopes, `@forge/kvs` limits, licensing fields, and `Runs on Atlassian` zero-egress constraints were verified against `developer.atlassian.com` on `2026-12-23`.
