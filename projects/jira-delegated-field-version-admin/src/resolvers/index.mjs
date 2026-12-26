/**
 * DelegateOps Forge resolver entrypoint, fail-closed license/auth dispatcher,
 * and live Forge Jira REST + KVS storage bridge.
 */

import { authorizeAction, validatePolicy } from '../core/policyEngine.mjs';
import { assertEditableField, computeOptionDiff, applyOptionDiffToState } from '../core/optionDiff.mjs';
import { parseOptionsCsv } from '../core/csvOptions.mjs';
import { planVersionSync, planComponentSync } from '../core/versionComponentSync.mjs';
import { chunkSnapshot, reassembleChunks, validateKvsKey } from '../core/kvsChunker.mjs';
import { buildAuditEntry, planRollback } from '../core/auditRollback.mjs';
import {
  executeBatchedMutations,
  executeOptionMutations,
  buildVersionComponentRequests,
} from '../jira/client.mjs';

export function evaluateLicense(licenseContext = {}) {
  const ctx = licenseContext && typeof licenseContext === 'object' ? licenseContext : {};
  if (ctx.active === true || (ctx.active === undefined && ctx.isActive === true)) {
    return {
      allowed: true,
      mode: ctx.isEvaluation === true ? 'evaluation' : 'paid',
      readOnlyFallback: false,
    };
  }
  if (Number.isInteger(ctx.userCount) && ctx.userCount >= 1 && ctx.userCount <= 10) {
    return {
      allowed: true,
      mode: 'free_tier',
      readOnlyFallback: false,
    };
  }
  return {
    allowed: false,
    code: 'LICENSE_INACTIVE',
    reason: 'Active Atlassian Marketplace license required above 10 Jira users',
    readOnlyFallback: true,
  };
}

export async function dispatchAction({ action, context = {}, payload = {}, deps = {} } = {}) {
  try {
    const licenseCtx = { ...(context.license || {}) };
    if (licenseCtx.active !== true && licenseCtx.userCount === undefined && Number.isInteger(deps.siteUserCount)) {
      licenseCtx.userCount = deps.siteUserCount;
    }
    const license = evaluateLicense(licenseCtx);

    if (action === 'evaluateStatus') {
      return {
        ok: true,
        license,
        accountId: context.accountId ?? null,
        isGlobalAdmin: Boolean(deps.callerIsGlobalAdmin === true),
      };
    }

    const callerAccountId = context.accountId;
    const callerIsGlobalAdmin = Boolean(deps.callerIsGlobalAdmin === true);
    const callerGroupIds = Array.isArray(deps.callerGroupIds) ? deps.callerGroupIds : [];
    const policies = Array.isArray(deps.policies) ? deps.policies : [];
    const nowIso = deps.nowIso || new Date().toISOString();

    if (action === 'listAuditEntries') {
      if (typeof callerAccountId !== 'string' || callerAccountId.trim().length === 0) {
        return { ok: false, error: 'UNAUTHENTICATED', reason: 'Missing server-verified context.accountId' };
      }
      const entries = typeof deps.loadAuditIndex === 'function' ? await deps.loadAuditIndex() : [];
      return { ok: true, license, entries };
    }

    if (!license.allowed) {
      return { ok: false, error: license.code, reason: license.reason, license };
    }

    if (action === 'savePolicy') {
      if (typeof callerAccountId !== 'string' || callerAccountId.trim().length === 0) {
        return { ok: false, error: 'UNAUTHENTICATED', reason: 'Missing server-verified context.accountId' };
      }
      if (!callerIsGlobalAdmin) {
        return { ok: false, error: 'DENIED', reason: 'Only Jira Global Administrators may manage policies' };
      }
      const { policy } = validatePolicy(payload.policy);
      const nextPolicies = [
        ...policies.filter((p) => p && p.id !== policy.id),
        policy,
      ];
      if (typeof deps.persistPolicies === 'function') {
        await deps.persistPolicies(nextPolicies);
      }
      return { ok: true, policy, policies: nextPolicies };
    }

    if (action === 'previewOptionDiff' || action === 'applyOptionDiff') {
      const readAuth = authorizeAction({
        callerAccountId,
        callerIsGlobalAdmin,
        callerGroupIds,
        policies,
        nowIso,
        request: {
          targetType: 'field_options',
          fieldId: payload.fieldId,
          contextId: payload.contextId,
          action: 'option_read',
        },
      });
      if (!readAuth.authorized) {
        return { ok: false, error: readAuth.code, reason: readAuth.reason };
      }

      const fieldMeta = typeof deps.loadFieldMeta === 'function'
        ? await deps.loadFieldMeta(payload.fieldId)
        : deps.fieldMeta;
      const fieldCheck = assertEditableField(fieldMeta);
      const currentOptions = typeof deps.loadContextOptions === 'function'
        ? await deps.loadContextOptions(payload.fieldId, payload.contextId)
        : (deps.currentOptions || []);

      const desired = payload.csvText
        ? parseOptionsCsv(payload.csvText, { isCascading: fieldCheck.isCascading })
        : (payload.desiredOptions || []);

      const diff = computeOptionDiff({
        currentOptions,
        desiredOptions: desired,
        allowDelete: payload.allowDelete === true,
        isCascading: fieldCheck.isCascading,
      });

      if (action === 'previewOptionDiff') {
        return { ok: true, auth: readAuth, diff, currentOptions };
      }

      const requiredActions = [];
      if (diff.toCreate.length > 0) requiredActions.push('option_create');
      if (diff.toUpdate.length > 0 || diff.toDisable.length > 0) requiredActions.push('option_update');
      if (diff.toDelete.length > 0) requiredActions.push('option_delete');

      let writeAuth = readAuth;
      for (const reqAct of requiredActions) {
        const check = authorizeAction({
          callerAccountId,
          callerIsGlobalAdmin,
          callerGroupIds,
          policies,
          nowIso,
          request: {
            targetType: 'field_options',
            fieldId: payload.fieldId,
            contextId: payload.contextId,
            action: reqAct,
            confirmDelete: payload.confirmDelete,
            allowDelete: payload.allowDelete,
          },
        });
        if (!check.authorized) {
          return { ok: false, error: check.code, reason: check.reason };
        }
        writeAuth = check;
      }

      let jiraResult = null;
      if (diff.hasChanges && typeof deps.executeOptionMutations === 'function') {
        jiraResult = await deps.executeOptionMutations({
          fieldId: payload.fieldId,
          contextId: payload.contextId,
          diffPlan: diff,
        });
        if (jiraResult.failed && jiraResult.failed.length > 0 && jiraResult.succeeded.length === 0) {
          return { ok: false, error: 'JIRA_MUTATION_FAILED', reason: 'Jira rejected option updates', jiraResult };
        }
      }

      const afterState = typeof deps.loadContextOptions === 'function'
        ? await deps.loadContextOptions(payload.fieldId, payload.contextId)
        : applyOptionDiffToState(currentOptions, diff);
      const opId = payload.opId || `op-${Date.now()}`;
      const audit = buildAuditEntry({
        opId,
        actorAccountId: callerAccountId,
        policyId: writeAuth.policyId,
        target: { targetType: 'field_options', fieldId: payload.fieldId, contextId: payload.contextId },
        beforeState: currentOptions,
        afterState,
        diffSummary: diff.summary,
        timestamp: nowIso,
      });
      const kvsChunks = chunkSnapshot(opId, audit);
      if (typeof deps.persistSnapshotChunks === 'function') {
        await deps.persistSnapshotChunks(kvsChunks, audit);
      }
      return { ok: true, auth: writeAuth, diff, audit, kvsChunks, jiraResult };
    }

    if (action === 'planSync' || action === 'executeSync') {
      const syncAction = payload.kind === 'component' ? 'component_sync' : 'version_sync';
      const targetProjects = Array.isArray(payload.targetProjects) ? payload.targetProjects : [];
      const auth = authorizeAction({
        callerAccountId,
        callerIsGlobalAdmin,
        callerGroupIds,
        policies,
        nowIso,
        request: {
          targetType: 'project_sync',
          projectIds: targetProjects.map((p) => String(p.id)),
          action: syncAction,
        },
      });
      if (!auth.authorized) {
        return { ok: false, error: auth.code, reason: auth.reason };
      }

      const existingByProject = typeof deps.loadExistingByProject === 'function'
        ? await deps.loadExistingByProject(payload.kind, targetProjects)
        : (deps.existingByProject || {});
      const activeAccountIds = typeof deps.loadActiveAccountIds === 'function'
        ? await deps.loadActiveAccountIds()
        : (deps.activeAccountIds || null);

      const plan = syncAction === 'component_sync'
        ? planComponentSync({
            sourceComponent: payload.sourceComponent,
            targetProjects,
            existingComponentsByProject: existingByProject,
            activeAccountIds,
          })
        : planVersionSync({
            sourceVersion: payload.sourceVersion,
            targetProjects,
            existingVersionsByProject: existingByProject,
          });

      if (action === 'planSync') {
        return { ok: true, auth, plan };
      }

      const requests = buildVersionComponentRequests({ syncPlan: plan, kind: payload.kind });
      const execution = typeof deps.executeBatch === 'function'
        ? await deps.executeBatch(requests)
        : { succeeded: [], failed: [], attempts: 0, partialFailure: false };
      return { ok: true, auth, plan, execution };
    }

    if (action === 'planRollback') {
      const snapshot = typeof deps.loadSnapshot === 'function'
        ? await deps.loadSnapshot(payload.opId)
        : deps.snapshot;
      if (!snapshot || typeof snapshot !== 'object') {
        return { ok: false, error: 'INVALID_SNAPSHOT', reason: 'Snapshot not found for rollback' };
      }
      const target = snapshot.target || {};
      const rollbackReq = target.targetType === 'project_sync'
        ? { targetType: 'project_sync', projectIds: target.projectIds || [], action: 'version_sync' }
        : { targetType: 'field_options', fieldId: target.fieldId, contextId: target.contextId, action: 'option_update' };

      const auth = authorizeAction({
        callerAccountId,
        callerIsGlobalAdmin,
        callerGroupIds,
        policies,
        nowIso,
        request: rollbackReq,
      });
      if (!auth.authorized) {
        return { ok: false, error: auth.code, reason: auth.reason };
      }

      const currentLiveState = typeof deps.loadContextOptions === 'function'
        ? await deps.loadContextOptions(target.fieldId, target.contextId)
        : (deps.currentLiveState || []);
      const rb = planRollback({ snapshot, currentLiveState });
      return { ok: true, auth, rollback: rb };
    }

    return { ok: false, error: 'UNKNOWN_ACTION', reason: `Unsupported resolver action '${String(action)}'` };
  } catch (err) {
    const msg = String(err?.message || err);
    const code = msg.includes(':') ? msg.split(':', 1)[0].trim() : 'INTERNAL_ERROR';
    return { ok: false, error: code, reason: msg };
  }
}

export function createLiveForgeBridge({ api, route, kvs }) {
  const asAppJson = async (jiraRoute) => {
    const res = await api.asApp().requestJira(jiraRoute);
    if (!res.ok) {
      const txt = typeof res.text === 'function' ? await res.text() : '';
      throw new Error(`JIRA_API_ERROR: HTTP ${res.status} ${txt}`.trim());
    }
    return res.json();
  };

  const buildVersionOrComponentRoute = (op) => {
    const method = String(op?.method || '').toUpperCase();
    const path = String(op?.path || '');
    if (method === 'POST' && path === '/rest/api/3/version') {
      return route`/rest/api/3/version`;
    }
    if (method === 'PUT' && path.startsWith('/rest/api/3/version/')) {
      const rawId = op.body?.id ?? decodeURIComponent(path.slice('/rest/api/3/version/'.length));
      const id = rawId === null || rawId === undefined ? '' : String(rawId);
      if (!id) throw new Error(`UNSUPPORTED_JIRA_ROUTE: ${method} ${path}`);
      return route`/rest/api/3/version/${id}`;
    }
    if (method === 'POST' && path === '/rest/api/3/component') {
      return route`/rest/api/3/component`;
    }
    if (method === 'PUT' && path.startsWith('/rest/api/3/component/')) {
      const rawId = op.body?.id ?? decodeURIComponent(path.slice('/rest/api/3/component/'.length));
      const id = rawId === null || rawId === undefined ? '' : String(rawId);
      if (!id) throw new Error(`UNSUPPORTED_JIRA_ROUTE: ${method} ${path}`);
      return route`/rest/api/3/component/${id}`;
    }
    throw new Error(`UNSUPPORTED_JIRA_ROUTE: ${method} ${path}`);
  };

  return {
    async resolveUserContext(context) {
      const permRes = await api.asUser().requestJira(route`/rest/api/3/mypermissions?permissions=ADMINISTER`);
      if (!permRes.ok) {
        throw new Error(`PERMISSION_CHECK_FAILED: HTTP ${permRes.status} from /rest/api/3/mypermissions`);
      }
      const permJson = await permRes.json();
      const callerIsGlobalAdmin = Boolean(permJson?.permissions?.ADMINISTER?.havePermission);

      let callerGroupIds = [];
      if (context.accountId) {
        const grpRes = await api.asApp().requestJira(route`/rest/api/3/user/groups?accountId=${context.accountId}`);
        if (!grpRes.ok) {
          throw new Error(`GROUP_LOOKUP_FAILED: HTTP ${grpRes.status} from /rest/api/3/user/groups`);
        }
        const grpJson = await grpRes.json();
        callerGroupIds = Array.isArray(grpJson) ? grpJson.map((g) => g.groupId).filter(Boolean) : [];
      }

      let siteUserCount;
      if (context.license?.active !== true) {
        const roles = await asAppJson(route`/rest/api/3/applicationrole`);
        if (Array.isArray(roles)) {
          siteUserCount = roles.reduce((mx, r) => Math.max(mx, Number(r?.numberOfSeats || 0)), 0);
        }
      }

      const policies = (await kvs.get('policies:list')) || [];
      return { callerIsGlobalAdmin, callerGroupIds, policies, siteUserCount };
    },
    async persistPolicies(nextPolicies) {
      await kvs.set('policies:list', nextPolicies);
    },
    async loadFieldMeta(fieldId) {
      const data = await asAppJson(route`/rest/api/3/field/search?id=${fieldId}`);
      const values = Array.isArray(data?.values) ? data.values : [];
      return values.find((f) => f.id === fieldId) || null;
    },
    async loadContextOptions(fieldId, contextId) {
      const all = [];
      let startAt = 0;
      while (true) {
        const page = await asAppJson(
          route`/rest/api/3/field/${fieldId}/context/${contextId}/option?startAt=${startAt}&maxResults=100`
        );
        const vals = Array.isArray(page?.values) ? page.values : [];
        all.push(...vals);
        if (page?.isLast !== false || vals.length === 0) break;
        startAt += vals.length;
      }
      return all;
    },
    async executeOptionMutations({ fieldId, contextId, diffPlan }) {
      const fetcher = async (op) => {
        let jiraRoute;
        if (op.kind === 'option_delete') {
          const optId = String(op.optionId ?? decodeURIComponent(String(op.path || '').split('/').pop() || ''));
          jiraRoute = route`/rest/api/3/field/${fieldId}/context/${contextId}/option/${optId}`;
        } else {
          jiraRoute = route`/rest/api/3/field/${fieldId}/context/${contextId}/option`;
        }
        return api.asApp().requestJira(jiraRoute, {
          method: op.method,
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: op.body ? JSON.stringify(op.body) : undefined,
        });
      };
      return executeOptionMutations({ fieldId, contextId, diffPlan, fetcher });
    },
    async loadExistingByProject(kind, targetProjects) {
      const result = {};
      for (const proj of targetProjects) {
        const endpoint = kind === 'component'
          ? route`/rest/api/3/project/${proj.key}/components`
          : route`/rest/api/3/project/${proj.key}/versions`;
        result[proj.key] = await asAppJson(endpoint);
      }
      return result;
    },
    async executeBatch(requests) {
      const routeByOp = new Map();
      for (const op of requests || []) {
        routeByOp.set(op, buildVersionOrComponentRoute(op));
      }
      const fetcher = async (op) => api.asApp().requestJira(routeByOp.get(op), {
        method: op.method,
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: op.body ? JSON.stringify(op.body) : undefined,
      });
      return executeBatchedMutations({ operations: requests, fetcher });
    },
    async persistSnapshotChunks(kvsChunks, audit) {
      await kvs.set(kvsChunks.metaKey, kvsChunks.metaValue);
      for (const ch of kvsChunks.chunks) {
        await kvs.set(ch.key, ch.value);
      }
      const index = (await kvs.get('audit:index')) || [];
      index.unshift({
        opId: audit.opId,
        actorAccountId: audit.actorAccountId,
        target: audit.target,
        diffSummary: audit.diffSummary,
        timestamp: audit.timestamp,
      });
      await kvs.set('audit:index', index.slice(0, 100));
    },
    async loadAuditIndex() {
      return (await kvs.get('audit:index')) || [];
    },
    async loadSnapshot(opId) {
      const metaKey = validateKvsKey(`snapshot:${opId}:meta`);
      const meta = await kvs.get(metaKey);
      if (!meta) return null;
      const chunksMap = { [metaKey]: meta };
      for (let i = 0; i < meta.partCount; i += 1) {
        const pk = validateKvsKey(`snapshot:${opId}:part:${i}`);
        chunksMap[pk] = await kvs.get(pk);
      }
      return reassembleChunks(opId, chunksMap);
    },
  };
}

export function resolveForgeResolverClass(resolverMod) {
  if (typeof resolverMod === 'function') return resolverMod;
  if (typeof resolverMod?.default === 'function') return resolverMod.default;
  if (typeof resolverMod?.default?.default === 'function') return resolverMod.default.default;
  throw new Error('INVALID_FORGE_RESOLVER_EXPORT: Could not resolve @forge/resolver constructor');
}

const ALL_ACTIONS = [
  'evaluateStatus',
  'savePolicy',
  'previewOptionDiff',
  'applyOptionDiff',
  'planSync',
  'executeSync',
  'listAuditEntries',
  'planRollback',
];

export function createResolverDefinitions({ ResolverClass, bridge }) {
  const resolver = new ResolverClass();
  for (const actionName of ALL_ACTIONS) {
    resolver.define(actionName, async ({ payload, context }) => {
      const userCtx = await bridge.resolveUserContext(context);
      return dispatchAction({
        action: actionName,
        context,
        payload,
        deps: { ...bridge, ...userCtx },
      });
    });
  }
  return resolver.getDefinitions();
}

let cachedDefinitions;

export async function handler(...args) {
  if (!cachedDefinitions) {
    const [resolverMod, apiMod, kvsMod] = await Promise.all([
      import('@forge/resolver'),
      import('@forge/api'),
      import('@forge/kvs'),
    ]);
    const ResolverClass = resolveForgeResolverClass(resolverMod);
    const api = apiMod.default || apiMod;
    const route = apiMod.route || api?.route;
    const kvs = kvsMod.kvs || kvsMod.default;
    const bridge = createLiveForgeBridge({ api, route, kvs });
    cachedDefinitions = createResolverDefinitions({ ResolverClass, bridge });
  }
  return cachedDefinitions(...args);
}
