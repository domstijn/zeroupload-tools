#!/usr/bin/env python3
"""Strict Red-Green contract test suite for DelegateOps (TC-001..TC-017).

Executes real production ES modules under src/ via Node.js v22+ and validates
manifest.yml against Runs on Atlassian zero-egress rules.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJ_ROOT / "src"
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

OPTION_POST_ALLOWED_KEYS = {"value", "disabled", "optionId", "parentValue"}
OPTION_PUT_ALLOWED_KEYS = {"id", "value", "disabled", "optionId"}
VALID_ASSIGNEE_TYPES = {"PROJECT_DEFAULT", "COMPONENT_LEAD", "PROJECT_LEAD", "UNASSIGNED"}


def load_json(name: str):
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def load_text(name: str) -> str:
    return (FIXTURES_DIR / name).read_text(encoding="utf-8")


def run_node(js_body: str, payload: dict | list | None = None):
    """Run an inline Node.js ESM harness against real files inside src/."""
    env = {**os.environ, "DELEGATEOPS_SRC": str(SRC_DIR)}
    script = (
        "import fs from 'node:fs';\n"
        "import { pathToFileURL } from 'node:url';\n"
        "const srcRoot = process.env.DELEGATEOPS_SRC;\n"
        "const modUrl = (rel) => pathToFileURL(`${srcRoot}/${rel}`).href;\n"
        "const INPUT = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
        + js_body
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=json.dumps(payload if payload is not None else {}),
        text=True,
        capture_output=True,
        env=env,
        cwd=str(PROJ_ROOT),
    )
    assert proc.returncode == 0, (
        f"Node module execution failed (exit {proc.returncode}): {proc.stderr.strip()}\n"
        f"STDOUT: {proc.stdout.strip()}"
    )
    return json.loads(proc.stdout.strip())


def test_tc_001_happy_path_cascading_option_diff_and_csv() -> None:
    """TC-001 [happy-path]: Assert editable cascading field, parse BOM/CRLF CSV, diff & verify idempotency."""
    fields = load_json("jira_fields_sample.json")
    cascading_field = next(f for f in fields if f["id"] == "customfield_10101")
    current_options = load_json("context_options_cascading.json")["values"]
    csv_text = load_text("bulk_options_import.csv")

    res = run_node(
        """
        const { assertEditableField, computeOptionDiff, applyOptionDiffToState } = await import(modUrl('core/optionDiff.mjs'));
        const { parseOptionsCsv } = await import(modUrl('core/csvOptions.mjs'));

        const fieldCheck = assertEditableField(INPUT.field);
        const desired = parseOptionsCsv(INPUT.csvText, { isCascading: fieldCheck.isCascading });
        const diff1 = computeOptionDiff({
          currentOptions: INPUT.currentOptions,
          desiredOptions: desired,
          allowDelete: false,
          isCascading: true,
        });
        const nextState = applyOptionDiffToState(INPUT.currentOptions, diff1);
        const diff2 = computeOptionDiff({
          currentOptions: nextState,
          desiredOptions: desired,
          allowDelete: false,
          isCascading: true,
        });
        console.log(JSON.stringify({ fieldCheck, desired, diff1, nextState, diff2 }));
        """,
        {"field": cascading_field, "currentOptions": current_options, "csvText": csv_text},
    )

    assert res["fieldCheck"]["editable"] is True
    assert res["fieldCheck"]["isCascading"] is True
    assert len(res["desired"]) == 10
    assert any(r["value"] == "APAC, South" and r["parentValue"] is None for r in res["desired"])
    assert any(r["value"] == "Singapore" and r["parentValue"] == "APAC, South" for r in res["desired"])
    assert any(r["value"] == "=SUM(A1:A2) Tier" and r["parentValue"] is None for r in res["desired"])

    diff1 = res["diff1"]
    assert diff1["hasChanges"] is True
    created_values = [item["value"] for item in diff1["toCreate"]]
    assert created_values.index("APAC, South") < created_values.index("Singapore")
    assert "Netherlands" in created_values
    assert "United States" in created_values
    assert diff1["toDelete"] == []
    assert res["diff2"]["hasChanges"] is False


def test_tc_002_happy_path_version_and_component_sync() -> None:
    """TC-002 [happy-path]: Plan creates, updates, and idempotent skips across CORE, WEB, MOBILE."""
    fixture = load_json("project_versions_components.json")
    res = run_node(
        """
        const { planVersionSync, planComponentSync } = await import(modUrl('core/versionComponentSync.mjs'));
        const versionPlan = planVersionSync({
          sourceVersion: INPUT.sourceVersion,
          targetProjects: INPUT.targetProjects,
          existingVersionsByProject: INPUT.versionsByProject,
        });
        const componentPlan = planComponentSync({
          sourceComponent: INPUT.sourceComponent,
          targetProjects: INPUT.targetProjects,
          existingComponentsByProject: INPUT.componentsByProject,
          activeAccountIds: INPUT.activeAccountIds,
        });
        console.log(JSON.stringify({ versionPlan, componentPlan }));
        """,
        fixture,
    )

    vp = res["versionPlan"]
    assert vp["summary"] == {"creates": 1, "updates": 1, "skips": 1}
    by_proj_v = {op["projectKey"]: op for op in vp["operations"]}
    assert by_proj_v["CORE"]["action"] == "skip"
    assert by_proj_v["WEB"]["action"] == "create"
    assert by_proj_v["WEB"]["payload"]["releaseDate"] == "2027-01-15"
    assert by_proj_v["MOBILE"]["action"] == "update"
    assert by_proj_v["MOBILE"]["payload"]["id"] == "20002"

    cp = res["componentPlan"]
    assert cp["summary"] == {"creates": 1, "updates": 1, "skips": 1}
    by_proj_c = {op["projectKey"]: op for op in cp["operations"]}
    assert by_proj_c["CORE"]["action"] == "skip"
    assert by_proj_c["WEB"]["action"] == "create"
    assert by_proj_c["MOBILE"]["action"] == "update"
    assert by_proj_c["MOBILE"]["payload"]["assigneeType"] == "COMPONENT_LEAD"


def test_tc_003_happy_path_marketplace_license_evaluation() -> None:
    """TC-003 [happy-path]: Active paid, evaluation, <=10u free tier, and inactive read-only fallback."""
    res = run_node(
        """
        const { evaluateLicense } = await import(modUrl('resolvers/index.mjs'));
        console.log(JSON.stringify({
          paid: evaluateLicense({ active: true, isEvaluation: false, userCount: 100 }),
          evalTier: evaluateLicense({ active: true, isEvaluation: true, userCount: 250 }),
          freeSmall: evaluateLicense({ active: false, isEvaluation: false, userCount: 10 }),
          inactive: evaluateLicense({ active: false, isEvaluation: false, userCount: 25 }),
        }));
        """
    )

    assert res["paid"]["allowed"] is True
    assert res["evalTier"]["allowed"] is True
    assert res["freeSmall"]["allowed"] is True
    assert res["inactive"]["allowed"] is False
    assert res["inactive"]["code"] == "LICENSE_INACTIVE"
    assert res["inactive"]["readOnlyFallback"] is True


def test_tc_004_boundary_math_1000_option_batches() -> None:
    """TC-004 [boundary-math]: Split 2,501 option creates into strict <=1,000-item Jira POST batches."""
    desired = [{"parentValue": None, "value": f"Option-{i:04d}", "disabled": False} for i in range(2501)]
    res = run_node(
        """
        const { computeOptionDiff } = await import(modUrl('core/optionDiff.mjs'));
        const diff = computeOptionDiff({
          currentOptions: [],
          desiredOptions: INPUT.desired,
          allowDelete: false,
          isCascading: false,
        });
        console.log(JSON.stringify({
          totalCreates: diff.toCreate.length,
          batchSizes: diff.createBatches.map((b) => b.length),
          hasAnyId: diff.createBatches.flat().some((o) => Object.prototype.hasOwnProperty.call(o, 'id')),
        }));
        """,
        {"desired": desired},
    )

    assert res["totalCreates"] == 2501
    assert res["batchSizes"] == [1000, 1000, 501]
    assert res["hasAnyId"] is False


def test_tc_005_boundary_math_kvs_chunking_utf8_roundtrip() -> None:
    """TC-005 [boundary-math]: Chunk >520 KiB UTF-8 snapshot below 230 KiB/chunk and round-trip losslessly."""
    large_options = [
        {"id": str(10000 + i), "value": f"Regio-België-€-{i:04d}-" + ("x" * 160), "disabled": False}
        for i in range(2600)
    ]
    res = run_node(
        """
        const { chunkSnapshot, reassembleChunks, validateKvsKey } = await import(modUrl('core/kvsChunker.mjs'));
        const opId = 'op-big-20261223';
        const payload = { opId, beforeState: INPUT.largeOptions };
        const chunked = chunkSnapshot(opId, payload);
        validateKvsKey(chunked.metaKey);
        const store = { [chunked.metaKey]: chunked.metaValue };
        const byteSizes = [];
        for (const c of chunked.chunks) {
          validateKvsKey(c.key);
          byteSizes.push(Buffer.byteLength(c.value, 'utf8'));
          store[c.key] = c.value;
        }
        const restored = reassembleChunks(opId, store);
        console.log(JSON.stringify({
          partCount: chunked.metaValue.partCount,
          byteSizes,
          shaLen: chunked.metaValue.sha256.length,
          equal: JSON.stringify(restored) === JSON.stringify(payload),
        }));
        """,
        {"largeOptions": large_options},
    )

    assert res["partCount"] >= 3
    assert all(b <= 235520 for b in res["byteSizes"])
    assert res["shaLen"] == 64
    assert res["equal"] is True


def test_tc_006_boundary_math_dates_and_kvs_key_limits() -> None:
    """TC-006 [boundary-math]: Leap/month-end ISO dates pass; invalid calendar 2026-02-30 and 501-char keys fail."""
    res = run_node(
        """
        const { planVersionSync } = await import(modUrl('core/versionComponentSync.mjs'));
        const { validateKvsKey } = await import(modUrl('core/kvsChunker.mjs'));

        const leapPlan = planVersionSync({
          sourceVersion: { name: 'vLeap', archived: false, released: false, releaseDate: '2024-02-29' },
          targetProjects: [{ id: '1', key: 'CORE' }],
          existingVersionsByProject: { CORE: [] },
        });
        let badDateErr = '';
        try {
          planVersionSync({
            sourceVersion: { name: 'vBad', archived: false, released: false, releaseDate: '2026-02-30' },
            targetProjects: [{ id: '1', key: 'CORE' }],
            existingVersionsByProject: { CORE: [] },
          });
        } catch (e) { badDateErr = String(e.message || e); }

        const maxKey = 'a'.repeat(500);
        validateKvsKey(maxKey);
        let overKeyErr = '';
        try { validateKvsKey('a'.repeat(501)); } catch (e) { overKeyErr = String(e.message || e); }

        console.log(JSON.stringify({
          leapAction: leapPlan.operations[0].action,
          badDateErr,
          overKeyErr,
        }));
        """
    )

    assert res["leapAction"] == "create"
    assert "INVALID_ISO_DATE" in res["badDateErr"]
    assert "INVALID_KVS_KEY" in res["overKeyErr"]


def test_tc_007_malformed_locked_and_unsupported_fields() -> None:
    """TC-007 [malformed-input]: Reject isLocked=true fields and non-option schemas loudly."""
    fields = load_json("jira_fields_sample.json")
    locked = next(f for f in fields if f["id"] == "customfield_10020")
    textarea = next(f for f in fields if f["id"] == "customfield_10102")
    res = run_node(
        """
        const { assertEditableField } = await import(modUrl('core/optionDiff.mjs'));
        let lockedErr = '';
        let typeErr = '';
        try { assertEditableField(INPUT.locked); } catch (e) { lockedErr = String(e.message || e); }
        try { assertEditableField(INPUT.textarea); } catch (e) { typeErr = String(e.message || e); }
        console.log(JSON.stringify({ lockedErr, typeErr }));
        """,
        {"locked": locked, "textarea": textarea},
    )

    assert "FIELD_LOCKED" in res["lockedErr"]
    assert "UNSUPPORTED_FIELD_TYPE" in res["typeErr"]


def test_tc_008_malformed_csv_row_diagnostics() -> None:
    """TC-008 [malformed-input]: Reject invalid boolean, duplicates, orphan parent, blank value with line numbers."""
    malformed_full = load_text("bulk_options_malformed.csv")
    cases = {
        "bad_bool": "parent_value,value,disabled\n,Europe,false\n,Belgium,invalid_bool\n",
        "duplicate": "parent_value,value,disabled\n,Europe,false\nEurope,Belgium,false\nEurope,Belgium,false\n",
        "orphan": "parent_value,value,disabled\nMissingParent,Antwerp,false\n",
        "empty": "parent_value,value,disabled\n,  ,false\n",
    }
    res = run_node(
        """
        const { parseOptionsCsv } = await import(modUrl('core/csvOptions.mjs'));
        const errs = {};
        for (const [k, csv] of Object.entries(INPUT.cases)) {
          try {
            parseOptionsCsv(csv, { isCascading: true });
          } catch (e) {
            errs[k] = String(e.message || e);
          }
        }
        try {
          parseOptionsCsv(INPUT.malformedFull, { isCascading: true });
          errs.full = '';
        } catch (e) {
          errs.full = String(e.message || e);
        }
        console.log(JSON.stringify(errs));
        """,
        {"cases": cases, "malformedFull": malformed_full},
    )

    assert "MALFORMED_CSV_BOOLEAN" in res["bad_bool"] and "3" in res["bad_bool"]
    assert "DUPLICATE_OPTION_VALUE" in res["duplicate"] and "4" in res["duplicate"]
    assert "ORPHAN_CASCADING_PARENT" in res["orphan"] and "2" in res["orphan"]
    assert "MALFORMED_CSV_EMPTY_VALUE" in res["empty"] and "2" in res["empty"]
    assert res["full"] != ""


def test_tc_009_malformed_component_lead_and_assignee_enum() -> None:
    """TC-009 [malformed-input]: Reject inactive component leadAccountId, invalid assigneeType, bad date format."""
    fixture = load_json("project_versions_components.json")
    res = run_node(
        """
        const { planComponentSync, planVersionSync } = await import(modUrl('core/versionComponentSync.mjs'));
        let inactiveErr = '';
        let assigneeErr = '';
        let dateFmtErr = '';

        try {
          planComponentSync({
            sourceComponent: { ...INPUT.sourceComponent, leadAccountId: INPUT.inactiveAccountId },
            targetProjects: INPUT.targetProjects,
            existingComponentsByProject: INPUT.componentsByProject,
            activeAccountIds: INPUT.activeAccountIds,
          });
        } catch (e) { inactiveErr = String(e.message || e); }

        try {
          planComponentSync({
            sourceComponent: { ...INPUT.sourceComponent, assigneeType: 'RANDOM_OWNER' },
            targetProjects: INPUT.targetProjects,
            existingComponentsByProject: INPUT.componentsByProject,
            activeAccountIds: INPUT.activeAccountIds,
          });
        } catch (e) { assigneeErr = String(e.message || e); }

        try {
          planVersionSync({
            sourceVersion: { ...INPUT.sourceVersion, releaseDate: '23-12-2026' },
            targetProjects: INPUT.targetProjects,
            existingVersionsByProject: INPUT.versionsByProject,
          });
        } catch (e) { dateFmtErr = String(e.message || e); }

        console.log(JSON.stringify({ inactiveErr, assigneeErr, dateFmtErr }));
        """,
        fixture,
    )

    assert "INACTIVE_COMPONENT_LEAD" in res["inactiveErr"]
    assert "INVALID_ASSIGNEE_TYPE" in res["assigneeErr"]
    assert "INVALID_ISO_DATE" in res["dateFmtErr"]


def test_tc_010_state_recovery_429_retry_after() -> None:
    """TC-010 [state-recovery]: Retry HTTP 429 honoring Retry-After backoff without duplicate mutations."""
    res = run_node(
        """
        const { executeBatchedMutations } = await import(modUrl('jira/client.mjs'));
        let calls = 0;
        const sleepCalls = [];
        const fetcher = async (op) => {
          calls += 1;
          if (calls <= 2) {
            return { ok: false, status: 429, headers: { 'retry-after': '1' }, body: { message: 'Rate limited' } };
          }
          return { ok: true, status: 201, headers: {}, body: { id: '9001', projectKey: op.projectKey } };
        };
        const out = await executeBatchedMutations({
          operations: [{ id: 'op-1', projectKey: 'WEB', method: 'POST', path: '/rest/api/3/version', body: {} }],
          fetcher,
          maxRetries: 3,
          sleepFn: async (ms) => { sleepCalls.push(ms); },
        });
        console.log(JSON.stringify({ out, calls, sleepCalls }));
        """
    )

    assert res["calls"] == 3
    assert res["sleepCalls"] == [1000, 1000]
    assert len(res["out"]["succeeded"]) == 1
    assert res["out"]["failed"] == []
    assert res["out"]["partialFailure"] is False


def test_tc_011_state_recovery_partial_project_isolation() -> None:
    """TC-011 [state-recovery]: Isolate per-project 403 error and finish remaining projects in batch."""
    res = run_node(
        """
        const { executeBatchedMutations } = await import(modUrl('jira/client.mjs'));
        const visited = [];
        const fetcher = async (op) => {
          visited.push(op.projectKey);
          if (op.projectKey === 'MOBILE') {
            return { ok: false, status: 403, headers: {}, body: { errorMessages: ['Missing project permission'] } };
          }
          return { ok: true, status: 201, headers: {}, body: { id: op.projectKey } };
        };
        const out = await executeBatchedMutations({
          operations: [
            { id: '1', projectKey: 'CORE', method: 'POST', path: '/rest/api/3/version', body: {} },
            { id: '2', projectKey: 'MOBILE', method: 'POST', path: '/rest/api/3/version', body: {} },
            { id: '3', projectKey: 'WEB', method: 'POST', path: '/rest/api/3/version', body: {} },
          ],
          fetcher,
          maxRetries: 1,
          sleepFn: async () => {},
        });
        console.log(JSON.stringify({ out, visited }));
        """
    )

    assert res["visited"] == ["CORE", "MOBILE", "WEB"]
    assert len(res["out"]["succeeded"]) == 2
    assert len(res["out"]["failed"]) == 1
    assert res["out"]["failed"][0]["status"] == 403
    assert res["out"]["partialFailure"] is True


def test_tc_012_state_recovery_kvs_tamper_and_rollback_conflicts() -> None:
    """TC-012 [state-recovery]: Detect tampered/missing KVS chunk and flag external post-op edits during rollback."""
    res = run_node(
        """
        const { chunkSnapshot, reassembleChunks } = await import(modUrl('core/kvsChunker.mjs'));
        const { buildAuditEntry, planRollback } = await import(modUrl('core/auditRollback.mjs'));

        const beforeState = [
          { id: '10001', value: 'Europe', disabled: false },
          { id: '10002', value: 'North America', disabled: false },
        ];
        const afterState = [
          { id: '10001', value: 'Europe', disabled: false },
          { id: '10002', value: 'North America', disabled: true },
          { id: '10003', value: 'LATAM', disabled: false },
        ];
        const snapshot = buildAuditEntry({
          opId: 'op-roll-1',
          actorAccountId: 'acct-delegate-1',
          policyId: 'pol-1',
          target: { type: 'field_options', fieldId: 'customfield_10100', contextId: '10100' },
          beforeState,
          afterState,
          diffSummary: { creates: 1, updates: 1, disables: 1 },
          timestamp: '2026-12-23T12:00:00Z',
        });

        // External admin modified LATAM -> LATAM-Renamed after snapshot
        const driftedLiveState = [
          { id: '10001', value: 'Europe', disabled: false },
          { id: '10002', value: 'North America', disabled: true },
          { id: '10003', value: 'LATAM-Renamed-By-Other-Admin', disabled: false },
        ];
        const rb = planRollback({ snapshot, currentLiveState: driftedLiveState });

        const chunked = chunkSnapshot('op-roll-1', snapshot);
        const tamperedStore = { [chunked.metaKey]: chunked.metaValue };
        for (const c of chunked.chunks) tamperedStore[c.key] = c.value;
        const firstKey = chunked.chunks[0].key;
        tamperedStore[firstKey] = 'X' + tamperedStore[firstKey].slice(1);

        let tamperErr = '';
        try { reassembleChunks('op-roll-1', tamperedStore); } catch (e) { tamperErr = String(e.message || e); }

        const missingStore = { [chunked.metaKey]: chunked.metaValue };
        let missingErr = '';
        try { reassembleChunks('op-roll-1', missingStore); } catch (e) { missingErr = String(e.message || e); }

        console.log(JSON.stringify({ rb, tamperErr, missingErr }));
        """
    )

    assert len(res["rb"]["conflicts"]) >= 1
    assert "10003" in json.dumps(res["rb"]["conflicts"])
    assert "CHECKSUM_MISMATCH" in res["tamperErr"]
    assert "MISSING_SNAPSHOT_CHUNK" in res["missingErr"]


def test_tc_013_security_anti_spoof_expiry_wildcard_and_delete_lock() -> None:
    """TC-013 [security-injection]: Reject spoofed admin payload, expired policy, wildcard policy, and unlocked delete."""
    res = run_node(
        """
        const { validatePolicy, authorizeAction } = await import(modUrl('core/policyEngine.mjs'));

        let wildcardErr = '';
        try {
          validatePolicy({
            id: 'pol-bad',
            enabled: true,
            targetType: 'field_options',
            fieldId: '*',
            contextId: '10100',
            granteeAccountIds: ['acct-delegate-1'],
            allowedActions: ['option_create'],
          });
        } catch (e) { wildcardErr = String(e.message || e); }

        const activeNoDelete = validatePolicy({
          id: 'pol-nodelete',
          enabled: true,
          targetType: 'field_options',
          fieldId: 'customfield_10100',
          contextId: '10100',
          granteeAccountIds: ['acct-delegate-1'],
          granteeGroupIds: [],
          allowedActions: ['option_create', 'option_delete'],
          allowDelete: false,
          expiresAt: '2027-06-01T00:00:00Z',
        }).policy;

        const expiredPolicy = validatePolicy({
          id: 'pol-expired',
          enabled: true,
          targetType: 'field_options',
          fieldId: 'customfield_10100',
          contextId: '10100',
          granteeAccountIds: ['acct-expired-user'],
          granteeGroupIds: [],
          allowedActions: ['option_create'],
          allowDelete: false,
          expiresAt: '2026-12-01T00:00:00Z',
        }).policy;

        const spoofAttempt = authorizeAction({
          callerAccountId: 'acct-intruder',
          callerIsGlobalAdmin: false,
          callerGroupIds: [],
          policies: [activeNoDelete],
          nowIso: '2026-12-23T12:00:00Z',
          request: {
            targetType: 'field_options',
            fieldId: 'customfield_10100',
            contextId: '10100',
            action: 'option_create',
            asAdmin: true,
            isAdmin: true,
            actorAccountId: 'acct-admin-1',
            callerIsGlobalAdmin: true,
          },
        });

        const deleteBlocked = authorizeAction({
          callerAccountId: 'acct-delegate-1',
          callerIsGlobalAdmin: false,
          callerGroupIds: [],
          policies: [activeNoDelete],
          nowIso: '2026-12-23T12:00:00Z',
          request: {
            targetType: 'field_options',
            fieldId: 'customfield_10100',
            contextId: '10100',
            action: 'option_delete',
          },
        });

        const expiredAttempt = authorizeAction({
          callerAccountId: 'acct-expired-user',
          callerIsGlobalAdmin: false,
          callerGroupIds: [],
          policies: [expiredPolicy],
          nowIso: '2026-12-23T12:00:00Z',
          request: {
            targetType: 'field_options',
            fieldId: 'customfield_10100',
            contextId: '10100',
            action: 'option_create',
          },
        });

        console.log(JSON.stringify({ wildcardErr, spoofAttempt, deleteBlocked, expiredAttempt }));
        """
    )

    assert "INVALID_POLICY_WILDCARD" in res["wildcardErr"]
    assert res["spoofAttempt"]["authorized"] is False
    assert res["deleteBlocked"]["authorized"] is False
    assert res["deleteBlocked"]["code"] == "DELETE_DISABLED"
    assert res["expiredAttempt"]["authorized"] is False
    assert res["expiredAttempt"]["code"] == "POLICY_EXPIRED"


def test_tc_014_security_kvs_key_traversal_blocked() -> None:
    """TC-014 [security-injection]: Reject slashes, path traversal, and invalid characters in KVS keys."""
    res = run_node(
        """
        const { validateKvsKey } = await import(modUrl('core/kvsChunker.mjs'));
        const badKeys = ['snapshot/../secret', 'policy/123', '   ', 'bad$key!'];
        const errs = [];
        for (const k of badKeys) {
          try { validateKvsKey(k); } catch (e) { errs.push(String(e.message || e)); }
        }
        console.log(JSON.stringify({ errs }));
        """
    )

    assert len(res["errs"]) == 4
    assert all("INVALID_KVS_KEY" in msg for msg in res["errs"])


def test_tc_015_security_csv_formula_neutralization() -> None:
    """TC-015 [security-injection]: Neutralize =, +, -, @ formula cells ONLY in CSV export, never Jira strings."""
    res = run_node(
        """
        const { exportOptionsCsv } = await import(modUrl('core/csvOptions.mjs'));
        const opts = [
          { parentValue: null, value: '=SUM(A1:A2) Tier', disabled: false },
          { parentValue: null, value: "+cmd|'/C calc'!A0", disabled: false },
          { parentValue: null, value: '-2+3', disabled: false },
          { parentValue: null, value: '@IMPORT', disabled: false },
        ];
        const exported = exportOptionsCsv(opts);
        console.log(JSON.stringify({ exported, originalFirst: opts[0].value }));
        """
    )

    exported = res["exported"]
    assert "'=SUM(A1:A2) Tier" in exported
    assert "'+cmd" in exported
    assert "'-2+3" in exported
    assert "'@IMPORT" in exported
    assert res["originalFirst"] == "=SUM(A1:A2) Tier"


def test_tc_016_oracle_parity_jira_v3_payload_schemas() -> None:
    """TC-016 [oracle-parity]: Verify generated option/version/component JSON bodies match Jira REST v3 specs."""
    fixture = load_json("project_versions_components.json")
    current_options = load_json("context_options_cascading.json")["values"]
    res = run_node(
        """
        const { computeOptionDiff } = await import(modUrl('core/optionDiff.mjs'));
        const { planVersionSync, planComponentSync } = await import(modUrl('core/versionComponentSync.mjs'));

        const optDiff = computeOptionDiff({
          currentOptions: INPUT.currentOptions,
          desiredOptions: [
            { parentValue: null, value: 'Europe', disabled: false },
            { parentValue: null, value: 'LATAM', disabled: false },
            { parentValue: 'Europe', value: 'Belgium', disabled: true },
          ],
          allowDelete: false,
          isCascading: true,
        });
        const vp = planVersionSync({
          sourceVersion: INPUT.fixture.sourceVersion,
          targetProjects: INPUT.fixture.targetProjects,
          existingVersionsByProject: INPUT.fixture.versionsByProject,
        });
        const cp = planComponentSync({
          sourceComponent: INPUT.fixture.sourceComponent,
          targetProjects: INPUT.fixture.targetProjects,
          existingComponentsByProject: INPUT.fixture.componentsByProject,
          activeAccountIds: INPUT.fixture.activeAccountIds,
        });
        console.log(JSON.stringify({ optDiff, vp, cp }));
        """,
        {"currentOptions": current_options, "fixture": fixture},
    )

    for c in res["optDiff"]["toCreate"]:
        assert set(c.keys()).issubset(OPTION_POST_ALLOWED_KEYS)
        assert "id" not in c
        assert isinstance(c["disabled"], bool)
    for u in res["optDiff"]["toUpdate"] + res["optDiff"]["toDisable"]:
        assert set(u.keys()).issubset(OPTION_PUT_ALLOWED_KEYS)
        assert "id" in u
    for op in res["vp"]["operations"]:
        if op["action"] == "create":
            assert "projectId" in op["payload"] and "name" in op["payload"]
            if op["payload"].get("releaseDate"):
                assert re.match(r"^\d{4}-\d{2}-\d{2}$", op["payload"]["releaseDate"])
    for op in res["cp"]["operations"]:
        if op["action"] in ("create", "update"):
            assert op["payload"]["assigneeType"] in VALID_ASSIGNEE_TYPES


def test_tc_017_oracle_parity_runs_on_atlassian_manifest() -> None:
    """TC-017 [oracle-parity]: manifest.yml enforces nodejs24.x, licensing.enabled=true, 5 scopes & 0 external egress."""
    manifest_text = (PROJ_ROOT / "manifest.yml").read_text(encoding="utf-8")
    assert "nodejs24.x" in manifest_text
    assert re.search(r"licensing:\s*\n\s*enabled:\s*true", manifest_text)
    for scope in (
        "read:jira-work",
        "read:jira-user",
        "manage:jira-configuration",
        "manage:jira-project",
        "storage:app",
    ):
        assert scope in manifest_text, f"Missing required Forge scope: {scope}"
    assert not re.search(r"permissions:[\s\S]*\bexternal\s*:", manifest_text), (
        "Runs on Atlassian zero-egress violation: manifest.yml must NOT contain permissions.external"
    )


def main() -> int:
    tests = [
        test_tc_001_happy_path_cascading_option_diff_and_csv,
        test_tc_002_happy_path_version_and_component_sync,
        test_tc_003_happy_path_marketplace_license_evaluation,
        test_tc_004_boundary_math_1000_option_batches,
        test_tc_005_boundary_math_kvs_chunking_utf8_roundtrip,
        test_tc_006_boundary_math_dates_and_kvs_key_limits,
        test_tc_007_malformed_locked_and_unsupported_fields,
        test_tc_008_malformed_csv_row_diagnostics,
        test_tc_009_malformed_component_lead_and_assignee_enum,
        test_tc_010_state_recovery_429_retry_after,
        test_tc_011_state_recovery_partial_project_isolation,
        test_tc_012_state_recovery_kvs_tamper_and_rollback_conflicts,
        test_tc_013_security_anti_spoof_expiry_wildcard_and_delete_lock,
        test_tc_014_security_kvs_key_traversal_blocked,
        test_tc_015_security_csv_formula_neutralization,
        test_tc_016_oracle_parity_jira_v3_payload_schemas,
        test_tc_017_oracle_parity_runs_on_atlassian_manifest,
    ]
    for fn in tests:
        fn()
    print(f"PASS: All {len(tests)} DelegateOps contract tests (TC-001..TC-017) passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
