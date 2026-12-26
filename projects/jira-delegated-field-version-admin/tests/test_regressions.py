#!/usr/bin/env python3
"""Permanent regression tests REG-001..REG-014 guarding every Adversarial QA finding."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJ_ROOT / "src"


def run_node(js_body: str, payload: dict | list | None = None):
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
    assert proc.returncode == 0, f"Node regression failed: {proc.stderr.strip()}\n{proc.stdout.strip()}"
    return json.loads(proc.stdout.strip())


def test_reg_001_plan_rollback_auth_enforced() -> None:
    """REG-001: Unprivileged/unauthenticated callers cannot execute planRollback."""
    res = run_node(
        """
        const { dispatchAction } = await import(modUrl('resolvers/index.mjs'));
        const { buildAuditEntry } = await import(modUrl('core/auditRollback.mjs'));
        const snapshot = buildAuditEntry({
          opId: 'op-sec-1',
          actorAccountId: 'acct-admin',
          policyId: 'pol-1',
          target: { targetType: 'field_options', fieldId: 'customfield_10100', contextId: '10100' },
          beforeState: [{ id: '1', value: 'A', disabled: false }],
          afterState: [{ id: '1', value: 'A', disabled: true }],
          diffSummary: { updates: 1 },
          timestamp: '2026-12-23T12:00:00Z',
        });

        const unauth = await dispatchAction({
          action: 'planRollback',
          context: { license: { active: true } },
          deps: { snapshot, currentLiveState: snapshot.afterState, callerIsGlobalAdmin: false },
        });
        const attacker = await dispatchAction({
          action: 'planRollback',
          context: { accountId: 'acct-attacker', license: { active: true } },
          deps: { snapshot, currentLiveState: snapshot.afterState, callerIsGlobalAdmin: false },
        });
        const admin = await dispatchAction({
          action: 'planRollback',
          context: { accountId: 'acct-admin', license: { active: true } },
          deps: { snapshot, currentLiveState: snapshot.afterState, callerIsGlobalAdmin: true },
        });
        console.log(JSON.stringify({ unauth, attacker, adminOk: admin.ok }));
        """
    )

    assert res["unauth"]["ok"] is False and res["unauth"]["error"] == "UNAUTHENTICATED"
    assert res["attacker"]["ok"] is False and res["attacker"]["error"] == "DENIED"
    assert res["adminOk"] is True


def test_reg_002_live_forge_bridge_hydration_and_persistence() -> None:
    """REG-002: Live bridge checks permRes.ok, uses asApp() for groups, paginates /option, persists policies & KVS chunks."""
    res = run_node(
        """
        const { createLiveForgeBridge, dispatchAction } = await import(modUrl('resolvers/index.mjs'));
        const kvsMap = new Map();
        const kvs = {
          get: async (k) => kvsMap.get(k),
          set: async (k, v) => { kvsMap.set(k, v); },
        };
        const route = (strings, ...vals) => strings.reduce((a, s, i) => a + s + (vals[i] ?? ''), '');
        const jiraCalls = [];
        const makeResp = (ok, status, data) => ({
          ok, status, headers: new Headers(), text: async () => JSON.stringify(data), json: async () => data,
        });
        const api = {
          asUser: () => ({
            requestJira: async (r) => {
              jiraCalls.push(['asUser', r]);
              if (r.includes('mypermissions')) return makeResp(true, 200, { permissions: { ADMINISTER: { havePermission: false } } });
              return makeResp(false, 403, {});
            },
          }),
          asApp: () => ({
            requestJira: async (r, opts = {}) => {
              jiraCalls.push(['asApp', opts.method || 'GET', r]);
              if (r.includes('/user/groups')) return makeResp(true, 200, [{ groupId: 'grp-admins-release' }]);
              if (r.includes('/field/search')) return makeResp(true, 200, { values: [{ id: 'customfield_10100', isLocked: false, schema: { custom: 'com.atlassian.jira.plugin.system.customfieldtypes:select' } }] });
              if (r.includes('startAt=0')) return makeResp(true, 200, { isLast: false, values: [{ id: '1', value: 'One', disabled: false }] });
              if (r.includes('startAt=1')) return makeResp(true, 200, { isLast: true, values: [{ id: '2', value: 'Two', disabled: false }] });
              if (opts.method === 'POST' && r.endsWith('/option')) return makeResp(true, 201, { options: [{ id: '3', value: 'Three', disabled: false }] });
              return makeResp(true, 200, []);
            },
          }),
        };

        const bridge = createLiveForgeBridge({ api, route, kvs });
        const saveRes = await dispatchAction({
          action: 'savePolicy',
          context: { accountId: 'acct-admin', license: { active: true } },
          payload: {
            policy: {
              id: 'pol-grp',
              enabled: true,
              targetType: 'field_options',
              fieldId: 'customfield_10100',
              contextId: '10100',
              granteeGroupIds: ['grp-admins-release'],
              allowedActions: ['option_read', 'option_create', 'option_update'],
              allowDelete: false,
            },
          },
          deps: { callerIsGlobalAdmin: true, policies: [], ...bridge },
        });
        const userCtx = await bridge.resolveUserContext({ accountId: 'acct-member', license: { active: true } });
        const applyRes = await dispatchAction({
          action: 'applyOptionDiff',
          context: { accountId: 'acct-member', license: { active: true } },
          payload: {
            opId: 'op-live-1',
            fieldId: 'customfield_10100',
            contextId: '10100',
            desiredOptions: [
              { value: 'One', disabled: false },
              { value: 'Two', disabled: false },
              { value: 'Three', disabled: false },
            ],
          },
          deps: { ...bridge, ...userCtx },
        });
        const loadedSnap = await bridge.loadSnapshot('op-live-1');
        const auditIdx = await bridge.loadAuditIndex();
        console.log(JSON.stringify({
          saveOk: saveRes.ok,
          storedPolicies: kvsMap.get('policies:list').length,
          groupIds: userCtx.callerGroupIds,
          applyOk: applyRes.ok,
          loadedOpId: loadedSnap?.opId,
          auditCount: auditIdx.length,
          paginatedCount: applyRes.audit?.beforeState?.length,
          usedAsAppForGroups: jiraCalls.some((c) => c[0] === 'asApp' && String(c[2]).includes('/user/groups')),
        }));
        """
    )

    assert res["saveOk"] is True and res["storedPolicies"] == 1
    assert res["groupIds"] == ["grp-admins-release"]
    assert res["usedAsAppForGroups"] is True
    assert res["applyOk"] is True
    assert res["paginatedCount"] == 2
    assert res["loadedOpId"] == "op-live-1"
    assert res["auditCount"] == 1


def test_reg_003_two_stage_cascading_post_and_child_first_delete() -> None:
    """REG-003: Stage-1 creates parent & resolves IDs before Stage-2 child POST; DELETE orders children before parents."""
    res = run_node(
        """
        const { computeOptionDiff } = await import(modUrl('core/optionDiff.mjs'));
        const { executeOptionMutations, buildOptionRequests } = await import(modUrl('jira/client.mjs'));

        const currentOptions = [
          { id: '10', value: 'OldParent', disabled: false },
          { id: '11', value: 'OldChild', optionId: '10', disabled: false },
        ];
        const diff = computeOptionDiff({
          currentOptions,
          desiredOptions: [
            { parentValue: null, value: 'NewParent', disabled: false },
            { parentValue: 'NewParent', value: 'NewChild', disabled: false },
          ],
          allowDelete: true,
          isCascading: true,
        });

        const calls = [];
        const fetcher = async (op) => {
          calls.push(op);
          if (op.method === 'POST' && op.kind === 'option_create_stage1') {
            return new Response(JSON.stringify({ options: [{ id: '999', value: 'NewParent', disabled: false }] }), { status: 201 });
          }
          return new Response(JSON.stringify({ options: [{ id: '1000', value: 'NewChild', optionId: '999' }] }), { status: 201 });
        };

        const execRes = await executeOptionMutations({ fieldId: 'cf_1', contextId: 'ctx_1', diffPlan: diff, fetcher });
        let orphanErr = '';
        try {
          computeOptionDiff({
            currentOptions: [],
            desiredOptions: [{ parentValue: 'Ghost', value: 'Orphan', disabled: false }],
            isCascading: true,
          });
        } catch (e) { orphanErr = String(e.message || e); }

        console.log(JSON.stringify({ toDelete: diff.toDelete, calls, execRes, orphanErr }));
        """
    )

    assert res["toDelete"] == ["11", "10"]
    assert res["calls"][0]["kind"] == "option_create_stage1"
    assert res["calls"][0]["body"]["options"] == [{"value": "NewParent", "disabled": False}]
    assert res["calls"][1]["kind"] == "option_create_stage2"
    assert res["calls"][1]["body"]["options"] == [{"value": "NewChild", "disabled": False, "optionId": "999"}]
    assert res["execRes"]["partialFailure"] is False
    assert "ORPHAN_CASCADING_PARENT" in res["orphanErr"]


def test_reg_004_response_streams_and_retry_after_parsing() -> None:
    """REG-004: executeBatchedMutations reads Fetch Response .text() and safe parseRetryDelayMs rejects blanks/Infinity."""
    res = run_node(
        """
        const { executeBatchedMutations, parseRetryDelayMs } = await import(modUrl('jira/client.mjs'));
        const futureDate = new Date(Date.now() + 2000).toUTCString();
        const delays = {
          blank: parseRetryDelayMs({ 'retry-after': '   ' }, 0),
          inf: parseRetryDelayMs({ 'retry-after': 'Infinity' }, 1),
          httpDate: parseRetryDelayMs({ 'retry-after': futureDate }, 0),
        };
        const out = await executeBatchedMutations({
          operations: [
            { id: '1', projectKey: 'WEB', method: 'POST', path: '/rest/api/3/version', body: {} },
            { id: '2', projectKey: 'BAD', method: 'POST', path: '/rest/api/3/version', body: {} },
          ],
          fetcher: async (op) => op.projectKey === 'WEB'
            ? new Response(JSON.stringify({ id: '42', name: 'v1' }), { status: 201 })
            : new Response('Bad Gateway', { status: 502 }),
        });
        console.log(JSON.stringify({ delays, out }));
        """
    )

    assert res["delays"]["blank"] == 500
    assert res["delays"]["inf"] == 1000
    assert 100 <= res["delays"]["httpDate"] <= 3000
    assert res["out"]["succeeded"][0]["body"]["id"] == "42"
    assert res["out"]["failed"][0]["error"] == {"rawText": "Bad Gateway"}


def test_reg_005_license_negative_and_fractional_user_count_blocked() -> None:
    """REG-005: evaluateLicense requires positive integer 1..10 for free_tier when inactive."""
    res = run_node(
        """
        const { evaluateLicense } = await import(modUrl('resolvers/index.mjs'));
        console.log(JSON.stringify({
          neg: evaluateLicense({ active: false, userCount: -1 }),
          zero: evaluateLicense({ active: false, userCount: 0 }),
          negInf: evaluateLicense({ active: false, userCount: -Infinity }),
          flt: evaluateLicense({ active: false, userCount: 5.5 }),
          valid: evaluateLicense({ active: false, userCount: 5 }),
        }));
        """
    )

    for key in ("neg", "zero", "negInf", "flt"):
        assert res[key]["allowed"] is False and res[key]["code"] == "LICENSE_INACTIVE"
    assert res["valid"]["allowed"] is True and res["valid"]["mode"] == "free_tier"


def test_reg_006_apply_action_scope_escalation_blocked() -> None:
    """REG-006: Check option_read pre-meta and enforce every mutated action kind (option_create vs option_update)."""
    res = run_node(
        """
        const { dispatchAction } = await import(modUrl('resolvers/index.mjs'));
        const createOnlyPol = {
          id: 'pol-c', enabled: true, targetType: 'field_options',
          fieldId: 'cf_1', contextId: '1', granteeAccountIds: ['acct-d'], granteeGroupIds: [],
          allowedActions: ['option_read', 'option_create'], allowDelete: false,
        };
        const lockedField = { id: 'cf_locked', isLocked: true, schema: { custom: 'com.atlassian.jira.plugin.system.customfieldtypes:select' } };
        const unauthLocked = await dispatchAction({
          action: 'previewOptionDiff',
          context: { accountId: 'acct-intruder', license: { active: true } },
          payload: { fieldId: 'cf_locked', contextId: '1', desiredOptions: [{ value: 'X', disabled: false }] },
          deps: { policies: [createOnlyPol], fieldMeta: lockedField, callerIsGlobalAdmin: false },
        });
        const updateEscalation = await dispatchAction({
          action: 'applyOptionDiff',
          context: { accountId: 'acct-d', license: { active: true } },
          payload: { fieldId: 'cf_1', contextId: '1', desiredOptions: [{ value: 'Existing', disabled: true }] },
          deps: {
            policies: [createOnlyPol],
            fieldMeta: { id: 'cf_1', isLocked: false, schema: { custom: 'com.atlassian.jira.plugin.system.customfieldtypes:select' } },
            currentOptions: [{ id: '1', value: 'Existing', disabled: false }],
            callerIsGlobalAdmin: false,
          },
        });
        console.log(JSON.stringify({ unauthLocked, updateEscalation }));
        """
    )

    assert res["unauthLocked"]["ok"] is False and res["unauthLocked"]["error"] == "DENIED"
    assert res["updateEscalation"]["ok"] is False and res["updateEscalation"]["error"] == "DENIED"


def test_reg_007_invalid_clock_fails_closed() -> None:
    """REG-007: Invalid nowIso fails closed with INVALID_CLOCK instead of bypassing expiry via NaN."""
    res = run_node(
        """
        const { authorizeAction } = await import(modUrl('core/policyEngine.mjs'));
        const out = authorizeAction({
          callerAccountId: 'acct-1',
          callerIsGlobalAdmin: false,
          policies: [{
            id: 'pol-exp', enabled: true, targetType: 'field_options', fieldId: 'cf_1', contextId: '1',
            granteeAccountIds: ['acct-1'], granteeGroupIds: [], allowedActions: ['option_create'],
            allowDelete: false, expiresAt: '2020-01-01T00:00:00Z',
          }],
          nowIso: 'not-a-date',
          request: { targetType: 'field_options', fieldId: 'cf_1', contextId: '1', action: 'option_create' },
        });
        console.log(JSON.stringify(out));
        """
    )

    assert res["authorized"] is False and res["code"] == "INVALID_CLOCK"


def test_reg_008_rollback_integrity_and_no_duplicate_on_conflict() -> None:
    """REG-008: Verify snapshot integritySha256 and never duplicate conflicted pre-existing options on rollback."""
    res = run_node(
        """
        const { buildAuditEntry, planRollback } = await import(modUrl('core/auditRollback.mjs'));
        const snap = buildAuditEntry({
          opId: 'op-rb-reg', actorAccountId: 'acct-1', policyId: 'p1',
          target: { targetType: 'field_options', fieldId: 'cf_1', contextId: '1' },
          beforeState: [{ id: '1', value: 'Europe', disabled: false }, { id: '2', value: 'US', disabled: false }],
          afterState: [{ id: '1', value: 'Europe', disabled: false }, { id: '2', value: 'US', disabled: true }],
          timestamp: '2026-12-23T10:00:00Z',
        });
        const tampered = structuredClone(snap);
        tampered.beforeState[0].value = 'TAMPERED';
        let tamperErr = '';
        try { planRollback({ snapshot: tampered, currentLiveState: snap.afterState }); } catch (e) { tamperErr = String(e.message || e); }

        const liveModified = [{ id: '1', value: 'Europe-Edited-Elsewhere', disabled: false }, { id: '2', value: 'US', disabled: true }];
        const cleanRb = planRollback({ snapshot: snap, currentLiveState: liveModified });
        console.log(JSON.stringify({ tamperErr, cleanRb }));
        """
    )

    assert "CHECKSUM_MISMATCH" in res["tamperErr"]
    assert len(res["cleanRb"]["conflicts"]) == 1
    assert res["cleanRb"]["reverseDiff"]["toCreate"] == []
    assert [u["id"] for u in res["cleanRb"]["reverseDiff"]["toUpdate"]] == ["2"]


def test_reg_009_frontend_ui_kit_and_error_handling() -> None:
    """REG-009: Frontend uses Label+id pairs, Lozenge status, try/catch around invoke, and wires all 3 workflow tabs."""
    jsx = (SRC_DIR / "frontend" / "index.jsx").read_text(encoding="utf-8")
    assert "Label" in jsx and 'labelFor="' in jsx
    assert "Lozenge" in jsx and "<Badge" not in jsx
    assert jsx.count("try {") >= 4
    for action_name in ("previewOptionDiff", "applyOptionDiff", "planSync", "executeSync", "savePolicy", "listAuditEntries", "planRollback"):
        assert action_name in jsx


def test_reg_010_version_component_numeric_project_null_clear_and_prototype_safety() -> None:
    """REG-010: Numeric projectId on versions, explicit null/empty clearing on updates, safe prototype key lookups."""
    res = run_node(
        """
        const { planVersionSync, planComponentSync } = await import(modUrl('core/versionComponentSync.mjs'));
        const vp = planVersionSync({
          sourceVersion: { name: 'v1', description: 'd', archived: false, released: false },
          targetProjects: [{ id: '10011', key: 'constructor' }],
          existingVersionsByProject: { constructor: [{ id: '55', name: 'v1', description: 'd', startDate: '2027-01-01', releaseDate: '2027-01-10', archived: false, released: false }] },
        });
        const vpProtoSafe = planVersionSync({
          sourceVersion: { name: 'v2', archived: false, released: false },
          targetProjects: [{ id: '10012', key: 'toString' }],
          existingVersionsByProject: {},
        });
        const cp = planComponentSync({
          sourceComponent: { name: 'API', description: 'd', assigneeType: 'UNASSIGNED', leadAccountId: null },
          targetProjects: [{ id: '10011', key: 'constructor' }],
          existingComponentsByProject: { constructor: [{ id: '88', name: 'API', description: 'd', assigneeType: 'COMPONENT_LEAD', leadAccountId: 'acct-old' }] },
        });
        console.log(JSON.stringify({ vp, vpProtoSafe, cp }));
        """
    )

    assert res["vp"]["operations"][0]["payload"]["startDate"] is None
    assert res["vp"]["operations"][0]["payload"]["releaseDate"] is None
    assert res["vpProtoSafe"]["operations"][0]["action"] == "create"
    assert res["vpProtoSafe"]["operations"][0]["payload"]["projectId"] == 10012
    assert res["cp"]["operations"][0]["payload"]["leadAccountId"] == ""


def test_reg_011_cascading_parent_rename_and_duplicate_id_rejected() -> None:
    """REG-011: Renaming cascading parent keeps children linked cleanly; duplicate IDs rejected."""
    res = run_node(
        """
        const { computeOptionDiff } = await import(modUrl('core/optionDiff.mjs'));
        const current = [
          { id: '10001', value: 'Europe', disabled: false },
          { id: '10003', value: 'Belgium', optionId: '10001', disabled: false },
        ];
        const renameDiff = computeOptionDiff({
          currentOptions: current,
          desiredOptions: [
            { id: '10001', parentValue: null, value: 'EMEA', disabled: false },
            { parentValue: 'EMEA', value: 'Belgium', disabled: false },
          ],
          isCascading: true,
        });
        let dupIdErr = '';
        try {
          computeOptionDiff({
            currentOptions: current,
            desiredOptions: [
              { id: '10001', value: 'X', disabled: false },
              { id: '10001', value: 'Y', disabled: false },
            ],
          });
        } catch (e) { dupIdErr = String(e.message || e); }
        console.log(JSON.stringify({ renameDiff, dupIdErr }));
        """
    )

    assert res["renameDiff"]["toCreate"] == []
    assert res["renameDiff"]["toDisable"] == []
    assert [u["id"] for u in res["renameDiff"]["toUpdate"]] == ["10001"]
    assert "DUPLICATE_OPTION_ID" in res["dupIdErr"]


def test_reg_012_kvs_empty_opid_control_chars_and_partcount_bounds() -> None:
    """REG-012: Empty opId, control whitespace \\n, undefined payload, and partCount=0/Infinity all throw cleanly."""
    res = run_node(
        """
        const { chunkSnapshot, reassembleChunks, validateKvsKey } = await import(modUrl('core/kvsChunker.mjs'));
        const capture = (fn) => { try { fn(); return ''; } catch (e) { return String(e.message || e); } };
        console.log(JSON.stringify({
          emptyOp: capture(() => chunkSnapshot('', { a: 1 })),
          undefPayload: capture(() => chunkSnapshot('op-1', undefined)),
          newlineKey: capture(() => validateKvsKey('snapshot:a\\nb:meta')),
          zeroParts: capture(() => reassembleChunks('op-1', { 'snapshot:op-1:meta': { partCount: 0, sha256: 'x' } })),
          infParts: capture(() => reassembleChunks('op-1', { 'snapshot:op-1:meta': { partCount: Infinity, sha256: 'x' } })),
        }));
        """
    )

    assert "INVALID_KVS_KEY" in res["emptyOp"]
    assert "INVALID_KVS_PAYLOAD" in res["undefPayload"]
    assert "INVALID_KVS_KEY" in res["newlineKey"]
    assert "MISSING_SNAPSHOT_CHUNK" in res["zeroParts"]
    assert "MISSING_SNAPSHOT_CHUNK" in res["infParts"]


def test_reg_013_csv_strict_quotes_column_arity_and_header_only() -> None:
    """REG-013: Reject mid-cell quotes, column-count mismatches, and empty header-only CSV files."""
    res = run_node(
        """
        const { parseOptionsCsv } = await import(modUrl('core/csvOptions.mjs'));
        const capture = (csv) => { try { parseOptionsCsv(csv); return ''; } catch (e) { return String(e.message || e); } };
        console.log(JSON.stringify({
          midQuote: capture('parent_value,value,disabled\\n,Eur"ope",false\\n'),
          extraCol: capture('parent_value,value,disabled\\n,Asia,false,GARBAGE\\n'),
          missingCol: capture('parent_value,value,disabled\\n,Europe\\n'),
          headerOnly: capture('parent_value,value,disabled\\n'),
        }));
        """
    )

    assert "MALFORMED_CSV_QUOTES" in res["midQuote"]
    assert "MALFORMED_CSV_COLUMNS" in res["extraCol"]
    assert "MALFORMED_CSV_COLUMNS" in res["missingCol"]
    assert "MALFORMED_CSV_EMPTY_ROWS" in res["headerOnly"]


def test_reg_014_csv_newline_formula_neutralized() -> None:
    """REG-014: Leading newline + formula payload inside option value is formula-neutralized on CSV export."""
    res = run_node(
        """
        const { exportOptionsCsv } = await import(modUrl('core/csvOptions.mjs'));
        console.log(JSON.stringify({
          csv: exportOptionsCsv([{ parentValue: null, value: '\\n=1+1', disabled: false }]),
        }));
        """
    )

    assert "'\\n" in json.dumps(res["csv"]) or "'\n=1+1" in res["csv"]


def test_reg_015_live_forge_route_template_no_encoded_slashes() -> None:
    """REG-015: Live Forge bridge uses parameterized route templates so slashes are never percent-encoded."""
    res = run_node(
        """
        const { createLiveForgeBridge } = await import(modUrl('resolvers/index.mjs'));
        const { planVersionSync, planComponentSync } = await import(modUrl('core/versionComponentSync.mjs'));
        const { buildVersionComponentRequests } = await import(modUrl('jira/client.mjs'));

        const realisticRoute = (strings, ...vals) => strings.reduce(
          (acc, s, i) => acc + s + (i < vals.length ? encodeURIComponent(String(vals[i])) : ''),
          '',
        );

        const calledRoutes = [];
        const bridge = createLiveForgeBridge({
          route: realisticRoute,
          kvs: { async get() { return null; }, async set() {} },
          api: {
            asUser: () => ({ requestJira: async () => ({ ok: true, status: 200, async json() { return {}; } }) }),
            asApp: () => ({
              requestJira: async (r, init) => {
                calledRoutes.push({ method: init?.method || 'GET', route: String(r) });
                return { ok: true, status: 200, async text() { return JSON.stringify({ options: [] }); } };
              },
            }),
          },
        });

        await bridge.executeOptionMutations({
          fieldId: 'customfield_10100',
          contextId: '10100',
          diffPlan: {
            stage1CreateBatches: [[{ value: 'APAC', disabled: false }]],
            pendingChildCreates: [],
            updateBatches: [[{ id: 'opt-2', value: 'EMEA', disabled: false }]],
            toDelete: ['opt-9'],
          },
        });

        const vPlan = planVersionSync({
          sourceVersion: { name: 'v2027.1', releaseDate: '2027-02-01' },
          targetProjects: [
            { id: '10001', key: 'CORE' },
            { id: '10002', key: 'WEB' },
          ],
          existingVersionsByProject: {
            CORE: [],
            WEB: [{ id: '201', name: 'v2027.1', released: false, archived: false }],
          },
        });
        const vReqs = buildVersionComponentRequests({ syncPlan: vPlan, kind: 'version' });
        await bridge.executeBatch(vReqs);

        const cPlan = planComponentSync({
          sourceComponent: { name: 'Billing', assigneeType: 'PROJECT_DEFAULT' },
          targetProjects: [
            { id: '10001', key: 'CORE' },
            { id: '10002', key: 'WEB' },
          ],
          existingComponentsByProject: {
            CORE: [],
            WEB: [{ id: '301', name: 'Billing', assigneeType: 'UNASSIGNED' }],
          },
        });
        const cReqs = buildVersionComponentRequests({ syncPlan: cPlan, kind: 'component' });
        await bridge.executeBatch(cReqs);

        let evilErr = '';
        try {
          await bridge.executeBatch([{ method: 'GET', path: '/rest/api/3/evil' }]);
        } catch (err) {
          evilErr = String(err.message || err);
        }

        console.log(JSON.stringify({ calledRoutes, evilErr }));
        """
    )

    routes = res["calledRoutes"]
    option_routes = routes[:3]
    batch_routes = routes[3:]
    assert all(r["route"].startswith("/rest/api/3/field/") and "%2F" not in r["route"] for r in option_routes)
    assert [(r["method"], r["route"]) for r in option_routes] == [
        ("POST", "/rest/api/3/field/customfield_10100/context/10100/option"),
        ("PUT", "/rest/api/3/field/customfield_10100/context/10100/option"),
        ("DELETE", "/rest/api/3/field/customfield_10100/context/10100/option/opt-9"),
    ]
    assert all("%2F" not in r["route"] for r in batch_routes)
    assert [(r["method"], r["route"]) for r in batch_routes] == [
        ("POST", "/rest/api/3/version"),
        ("PUT", "/rest/api/3/version/201"),
        ("POST", "/rest/api/3/component"),
        ("PUT", "/rest/api/3/component/301"),
    ]
    assert "UNSUPPORTED_JIRA_ROUTE" in res["evilErr"]


def test_reg_016_manifest_app_licensing_and_legacy_isactive() -> None:
    """REG-016: manifest.yml nests licensing under app.licensing and evaluateLicense handles active/isActive safely."""
    manifest_text = (Path(__file__).resolve().parent.parent / "manifest.yml").read_text(encoding="utf-8")
    assert not re.search(r"(?m)^licensing\s*:", manifest_text), "Top-level licensing: is invalid in Forge"
    assert re.search(r"(?m)^  licensing:\s*\n    enabled:\s*true\b", manifest_text), "Expected app.licensing.enabled: true"

    res = run_node(
        """
        const { evaluateLicense } = await import(modUrl('resolvers/index.mjs'));
        console.log(JSON.stringify({
          modernActive: evaluateLicense({ active: true }),
          legacyOnly: evaluateLicense({ isActive: true }),
          explicitFalseOverride: evaluateLicense({ active: false, isActive: true }),
        }));
        """
    )

    assert res["modernActive"]["allowed"] is True
    assert res["legacyOnly"]["allowed"] is True
    assert res["explicitFalseOverride"]["allowed"] is False
    assert res["explicitFalseOverride"]["code"] == "LICENSE_INACTIVE"


def test_reg_017_forge_resolver_esm_cjs_interop_and_definitions() -> None:
    """REG-017: Unwraps @forge/resolver CJS/ESM exports cleanly and executes real FaaS definitions."""
    has_real_pkg = (PROJ_ROOT / "node_modules" / "@forge" / "resolver").is_dir()
    res = run_node(
        """
        const { resolveForgeResolverClass, createResolverDefinitions } = await import(modUrl('resolvers/index.mjs'));

        class FakeResolver {}
        const unwrappedNested = resolveForgeResolverClass({ default: { default: FakeResolver } });
        const unwrappedFlat = resolveForgeResolverClass({ default: FakeResolver });

        let badExportErr = '';
        try {
          resolveForgeResolverClass({});
        } catch (err) {
          badExportErr = String(err?.message || err);
        }

        let liveStatus = null;
        if (INPUT.hasRealPkg) {
          const resolverMod = await import('@forge/resolver');
          const ResolverClass = resolveForgeResolverClass(resolverMod);
          const defs = createResolverDefinitions({
            ResolverClass,
            bridge: {
              resolveUserContext: async () => ({ callerIsGlobalAdmin: true, callerGroupIds: [], policies: [] }),
            },
          });
          liveStatus = await defs(
            { call: { functionKey: 'evaluateStatus', payload: {} }, context: {} },
            { principal: { accountId: 'acct-admin' }, license: { active: true } },
          );
        }

        console.log(JSON.stringify({
          nestedOk: unwrappedNested === FakeResolver,
          flatOk: unwrappedFlat === FakeResolver,
          badExportErr,
          liveStatus,
        }));
        """,
        payload={"hasRealPkg": has_real_pkg},
    )

    assert res["nestedOk"] is True
    assert res["flatOk"] is True
    assert "INVALID_FORGE_RESOLVER_EXPORT" in res["badExportErr"]
    if has_real_pkg:
        live = res["liveStatus"]
        assert live["ok"] is True
        assert live["accountId"] == "acct-admin"
        assert live["license"]["allowed"] is True
        assert live["isGlobalAdmin"] is True


def main() -> int:
    tests = [
        test_reg_001_plan_rollback_auth_enforced,
        test_reg_002_live_forge_bridge_hydration_and_persistence,
        test_reg_003_two_stage_cascading_post_and_child_first_delete,
        test_reg_004_response_streams_and_retry_after_parsing,
        test_reg_005_license_negative_and_fractional_user_count_blocked,
        test_reg_006_apply_action_scope_escalation_blocked,
        test_reg_007_invalid_clock_fails_closed,
        test_reg_008_rollback_integrity_and_no_duplicate_on_conflict,
        test_reg_009_frontend_ui_kit_and_error_handling,
        test_reg_010_version_component_numeric_project_null_clear_and_prototype_safety,
        test_reg_011_cascading_parent_rename_and_duplicate_id_rejected,
        test_reg_012_kvs_empty_opid_control_chars_and_partcount_bounds,
        test_reg_013_csv_strict_quotes_column_arity_and_header_only,
        test_reg_014_csv_newline_formula_neutralized,
        test_reg_015_live_forge_route_template_no_encoded_slashes,
        test_reg_016_manifest_app_licensing_and_legacy_isactive,
        test_reg_017_forge_resolver_esm_cjs_interop_and_definitions,
    ]
    for fn in tests:
        fn()
    print(f"PASS: All {len(tests)} DelegateOps regression tests passed (REG-001..REG-017)!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
