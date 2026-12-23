/**
 * Delegation policy validator and server-side fail-closed authorizer.
 * Zero external network calls; never trusts client-supplied actor/admin flags.
 */

export const TARGET_TYPES = Object.freeze(['field_options', 'project_sync']);

export const ALLOWED_ACTIONS = Object.freeze([
  'option_read',
  'option_create',
  'option_update',
  'option_reorder',
  'option_delete',
  'version_sync',
  'component_sync',
]);

function assertNonEmptyString(val, code, label) {
  if (typeof val !== 'string' || val.trim().length === 0) {
    throw new Error(`${code}: ${label} must be a non-empty string`);
  }
  const trimmed = val.trim();
  if (trimmed === '*' || trimmed.includes('*')) {
    throw new Error(`INVALID_POLICY_WILDCARD: Wildcard '*' is forbidden in ${label}`);
  }
  return trimmed;
}

function normalizeIdArray(arr, label, { required = false } = {}) {
  if (arr === undefined || arr === null) {
    if (required) throw new Error(`INVALID_POLICY_SCOPE: ${label} is required`);
    return [];
  }
  if (!Array.isArray(arr)) {
    throw new Error(`INVALID_POLICY_SCOPE: ${label} must be an array`);
  }
  const out = [];
  for (const item of arr) {
    out.push(assertNonEmptyString(item, 'INVALID_POLICY_SCOPE', label));
  }
  if (required && out.length === 0) {
    throw new Error(`INVALID_POLICY_SCOPE: ${label} must contain at least one ID`);
  }
  return Array.from(new Set(out));
}

export function validatePolicy(policy) {
  if (!policy || typeof policy !== 'object' || Array.isArray(policy)) {
    throw new Error('INVALID_POLICY: policy must be a plain object');
  }

  const id = assertNonEmptyString(policy.id, 'INVALID_POLICY', 'policy.id');
  const enabled = policy.enabled === undefined ? true : Boolean(policy.enabled);
  const targetType = policy.targetType;
  if (!TARGET_TYPES.includes(targetType)) {
    throw new Error(`INVALID_POLICY_TARGET: unsupported targetType '${String(targetType)}'`);
  }

  let fieldId = null;
  let contextId = null;
  let projectIds = [];
  if (targetType === 'field_options') {
    fieldId = assertNonEmptyString(policy.fieldId, 'INVALID_POLICY_SCOPE', 'fieldId');
    contextId = assertNonEmptyString(policy.contextId, 'INVALID_POLICY_SCOPE', 'contextId');
  } else {
    projectIds = normalizeIdArray(policy.projectIds, 'projectIds', { required: true });
  }

  const granteeAccountIds = normalizeIdArray(policy.granteeAccountIds, 'granteeAccountIds');
  const granteeGroupIds = normalizeIdArray(policy.granteeGroupIds, 'granteeGroupIds');
  if (granteeAccountIds.length === 0 && granteeGroupIds.length === 0) {
    throw new Error('INVALID_POLICY_GRANTEE: at least one granteeAccountId or granteeGroupId is required');
  }

  if (!Array.isArray(policy.allowedActions) || policy.allowedActions.length === 0) {
    throw new Error('INVALID_POLICY_ACTIONS: allowedActions must be a non-empty array');
  }
  const allowedActions = [];
  for (const act of policy.allowedActions) {
    if (!ALLOWED_ACTIONS.includes(act)) {
      throw new Error(`INVALID_POLICY_ACTIONS: unsupported action '${String(act)}'`);
    }
    allowedActions.push(act);
  }

  let expiresAt = null;
  if (policy.expiresAt !== undefined && policy.expiresAt !== null && policy.expiresAt !== '') {
    const parsed = Date.parse(String(policy.expiresAt));
    if (Number.isNaN(parsed)) {
      throw new Error('INVALID_POLICY_EXPIRY: expiresAt must be a valid ISO-8601 timestamp');
    }
    expiresAt = new Date(parsed).toISOString();
  }

  return {
    valid: true,
    policy: {
      id,
      enabled,
      targetType,
      fieldId,
      contextId,
      projectIds,
      granteeAccountIds,
      granteeGroupIds,
      allowedActions: Array.from(new Set(allowedActions)),
      allowDelete: policy.allowDelete === true,
      expiresAt,
    },
  };
}

function targetMatchesPolicy(policy, request) {
  if (policy.targetType !== request.targetType) return false;
  if (policy.targetType === 'field_options') {
    return policy.fieldId === request.fieldId && policy.contextId === request.contextId;
  }
  const reqProjects = Array.isArray(request.projectIds) ? request.projectIds : [];
  if (reqProjects.length === 0) return false;
  return reqProjects.every((pid) => policy.projectIds.includes(pid));
}

export function authorizeAction({
  callerAccountId,
  callerIsGlobalAdmin = false,
  callerGroupIds = [],
  policies = [],
  request = {},
  nowIso,
} = {}) {
  if (typeof callerAccountId !== 'string' || callerAccountId.trim().length === 0) {
    return {
      authorized: false,
      code: 'UNAUTHENTICATED',
      reason: 'Missing server-verified context.accountId',
    };
  }
  if (!request || typeof request !== 'object' || !TARGET_TYPES.includes(request.targetType) || !ALLOWED_ACTIONS.includes(request.action)) {
    return {
      authorized: false,
      code: 'INVALID_REQUEST',
      reason: 'Invalid targetType or action requested',
    };
  }

  let nowMs = Date.now();
  if (nowIso !== undefined && nowIso !== null && nowIso !== '') {
    nowMs = Date.parse(String(nowIso));
    if (Number.isNaN(nowMs)) {
      return {
        authorized: false,
        code: 'INVALID_CLOCK',
        reason: `Invalid evaluation timestamp '${String(nowIso)}'`,
      };
    }
  }

  if (callerIsGlobalAdmin === true) {
    if (request.action === 'option_delete' && request.confirmDelete !== true && request.allowDelete !== true) {
      return {
        authorized: false,
        code: 'DELETE_DISABLED',
        reason: 'Destructive option_delete requires explicit opt-in confirmation',
      };
    }
    return { authorized: true, mode: 'global_admin', policyId: null };
  }

  const groupSet = new Set(Array.isArray(callerGroupIds) ? callerGroupIds : []);
  let specificDenial = null;

  for (const rawPolicy of Array.isArray(policies) ? policies : []) {
    if (!rawPolicy || rawPolicy.enabled !== true) continue;
    const isGrantee =
      (rawPolicy.granteeAccountIds || []).includes(callerAccountId) ||
      (rawPolicy.granteeGroupIds || []).some((gid) => groupSet.has(gid));
    if (!isGrantee) continue;

    if (!targetMatchesPolicy(rawPolicy, request)) {
      if (!specificDenial) {
        specificDenial = {
          code: 'SCOPE_MISMATCH',
          reason: `Policy '${rawPolicy.id}' does not cover requested field/context/projects`,
        };
      }
      continue;
    }

    if (rawPolicy.expiresAt) {
      const expMs = Date.parse(rawPolicy.expiresAt);
      if (Number.isNaN(expMs) || nowMs >= expMs) {
        specificDenial = {
          code: 'POLICY_EXPIRED',
          reason: `Delegation policy '${rawPolicy.id}' expired at ${rawPolicy.expiresAt}`,
        };
        continue;
      }
    }

    if (!(rawPolicy.allowedActions || []).includes(request.action)) {
      if (!specificDenial) {
        specificDenial = {
          code: 'DENIED',
          reason: `Action '${request.action}' is not granted by policy '${rawPolicy.id}'`,
        };
      }
      continue;
    }

    if (request.action === 'option_delete' && rawPolicy.allowDelete !== true) {
      specificDenial = {
        code: 'DELETE_DISABLED',
        reason: `Policy '${rawPolicy.id}' has allowDelete=false; soft-disable must be used instead`,
      };
      continue;
    }

    return {
      authorized: true,
      mode: 'delegated_policy',
      policyId: rawPolicy.id,
    };
  }

  return {
    authorized: false,
    code: specificDenial ? specificDenial.code : 'DENIED',
    reason: specificDenial ? specificDenial.reason : 'No active delegation policy authorizes this action',
  };
}
