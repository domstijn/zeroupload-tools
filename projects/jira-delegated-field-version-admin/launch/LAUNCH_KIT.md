# Launch & Atlassian Marketplace Kit: DelegateOps (`jira-delegated-field-version-admin`)

## 1. Atlassian Forge Deploy & Marketplace Native Licensing Setup
DelegateOps is packaged as a zero-egress `Runs on Atlassian` Forge (`nodejs24.x`) app with native Marketplace billing (`licensing.enabled: true` in `manifest.yml`):

1. **Authenticate & Register Real App ID** (replaces placeholder `ari:cloud:ecosystem::app/00000000-...` in `manifest.yml`):
   ```bash
   cd projects/jira-delegated-field-version-admin
   npm install
   npx @forge/cli login
   npx @forge/cli register
   npx @forge/cli lint
   ```
2. **Deploy & Install into Live Jira Cloud Developer Site** (`go.atlassian.com/cloud-dev`):
   ```bash
   npx @forge/cli deploy --environment development
   npx @forge/cli install
   # After PILOT-01 & PILOT-02 pass:
   npx @forge/cli deploy --environment production
   ```
3. **Configure Native Atlassian Marketplace Billing (Partner Portal)**:
   - Listing Type: **Paid via Atlassian** (automated 30-day enterprise evaluation + per-user Cloud tiering).
   - **Free Tier (`<= 10` Jira users)**: Enforced automatically in `evaluateLicense()` — zero payment friction for small teams and evaluation sandboxes.
   - **Paid Tier (`> 10` users)**: `$0.45 / user / month` at 100 users (`$45/mo`), undercutting single-purpose incumbents (`$0.70–$1.45 / user / month` each). **0% Atlassian revenue share** up to `$1M` lifetime Forge revenue.
   - Unlicensed/expired sites (`> 10` users): Automatically enter read-only `LICENSE_INACTIVE` audit inspection mode (`listAuditEntries` and `evaluateStatus` remain accessible; mutations fail closed).

## 2. Atlassian Marketplace Listing Copy
- **App Name**: `DelegateOps`
- **Short Summary (117 chars, max 132)**:
  `Delegate Jira custom field options, release versions & components safely with pre-flight diffs & 1-click KVS rollback.`
- **Search Keywords**: `delegated admin`, `custom field options`, `cascading select`, `version sync`, `component sync`, `csv options import`, `runs on atlassian`, `forge`
- **Public Marketplace URLs (GitHub Pages)**:
  - Website / Product Overview: `https://domstijn.github.io/zeroupload-tools/products/jira-delegated-field-version-admin/`
  - Privacy Policy: `https://domstijn.github.io/zeroupload-tools/products/jira-delegated-field-version-admin/#privacy`
  - Security & Data Residency: `https://domstijn.github.io/zeroupload-tools/products/jira-delegated-field-version-admin/#security`
  - Support & Issue Tracker: `https://domstijn.github.io/zeroupload-tools/products/jira-delegated-field-version-admin/#support`
- **`Runs on Atlassian` & Minimal Scope Justification**:
  DelegateOps declares **zero** `permissions.external` entries in `manifest.yml`; all computation and rollback state stay inside Atlassian Forge (`nodejs24.x` + `@forge/kvs`):
  - `read:jira-work` — Fetch field lock/schema metadata, context options, project versions, and components for pre-flight diffs and drift detection.
  - `read:jira-user` — Verify group memberships for delegated `context.accountId` and check `active` flags on component leads before mutation.
  - `manage:jira-configuration` — Apply authorized custom field context option creates/updates/deletes in batches of `<= 1,000`.
  - `manage:jira-project` — Create/update synchronized release versions and components across delegated project keys.
  - `storage:app` — Persist delegation policies, SHA-256 checksummed 230 KiB rollback snapshots, and the last 100 audit index records in `@forge/kvs`.

## 3. Honest Atlassian Partner & Community Beta Outreach
Grounded in verified Stage 1 Marketplace findings (Dec 23, 2026 audit of `marketplace.atlassian.com/rest/2/addons`):
- Fragmented incumbent stack costs `$70–$145/mo` at 100 users across separate tools (`Customfield Editor for Jira` @ `$0.76/u/mo` with 3.47 stars and locked-field complaints; `Subcomponents` @ `$0.70/u/mo` with 3.05 stars; `Version & Component Sync` @ `$0.96/u/mo` still on `connect=True` ahead of the Jan 31, 2027 Connect End-of-Support; `Octo` @ `$1.45/u/mo`).

**Direct Outreach Copy (Zero-Hype Peer Validation)**:
> Subject: Zero-egress Forge replacement for delegated Jira field options + version sync?
>
> Hi [Name] — I noticed [team/practice] manages multiple Jira Cloud projects. We just packaged **DelegateOps**, a `Runs on Atlassian` zero-egress Forge app combining scoped custom field option editing (including CSV diff & two-stage cascading select), cross-project version/component sync, and 1-click KVS rollback in one app (`Free <=10 users`, `$0.45/u/mo` at 100u).
>
> Because it runs strictly inside Forge with zero external egress (`permissions.external` omitted), security reviews stay minimal, and unlike Connect sync apps facing the Jan 2027 EOS it is native `nodejs24.x` Forge from day one. Would you be open to testing it in a staging sandbox and telling us where the workflow still feels rough?

## 4. Live Sandbox Shadow Verification Protocol (`PILOT-01` & `PILOT-02`)
Execute both shadow runs against a live Jira Cloud developer tenant immediately after `forge install`, logging exact outcomes into `PILOT_SHADOW_LOG.md`:

1. **`PILOT-01` (Custom Field Options + Cascading CSV Sync + Rollback)**:
   - Configure a delegation policy for a non-admin user scoped to a Jira custom field `(fieldId, contextId)` with `allowDelete: false`.
   - Upload a CSV adding new top-level and cascading child options (`Parent -> Child`) plus disabling one stale option; inspect pre-flight diff (`assertEditableField` blocks locked system fields with `FIELD_LOCKED`).
   - Apply batch, confirm two-stage `POST` creates parents first then links child `optionId`s in Jira Cloud, confirm `snapshot:<opId>:meta` + `part:i` checksum verify in `@forge/kvs`, then run `planRollback` preview and confirm zero unexplained drift.
2. **`PILOT-02` (Cross-Project Release Version & Component Sync + Auth Boundaries)**:
   - Grant a release manager `project_sync` policy for 2–3 Jira projects (`CORE`, `WEB`, `MOBILE`), leaving an unauthorized project excluded.
   - Run `planSync` + `executeSync` for a new version (`YYYY-MM-DD`) and component (`PROJECT_DEFAULT`), confirm excluded project fails closed (`DENIED`), re-run `executeSync` and verify idempotent `skip` counts, and confirm `audit:index` records caller identity (`context.accountId`) accurately.
