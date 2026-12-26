/**
 * Jira Cloud REST API v3 batched mutation executor with WHATWG Fetch Response decoding,
 * strict HTTP 429 Retry-After parsing, two-stage cascading creation, and per-project isolation.
 */

import { MAX_OPTION_BATCH } from '../core/optionDiff.mjs';

const defaultSleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const MAX_RETRY_DELAY_MS = 60000;

function readHeader(headers, name) {
  if (!headers) return null;
  if (typeof headers.get === 'function') {
    return headers.get(name);
  }
  const target = name.toLowerCase();
  for (const [k, v] of Object.entries(headers)) {
    if (k.toLowerCase() === target) return v;
  }
  return null;
}

export function parseRetryDelayMs(headers, attempt = 0) {
  const raw = readHeader(headers, 'retry-after');
  if (raw !== null && raw !== undefined) {
    const trimmed = String(raw).trim();
    if (/^\d+(\.\d+)?$/.test(trimmed)) {
      const secs = Number(trimmed);
      if (Number.isFinite(secs) && secs >= 0) {
        return Math.min(MAX_RETRY_DELAY_MS, Math.max(100, Math.round(secs * 1000)));
      }
    }
    if (trimmed.length > 0 && trimmed !== 'Infinity') {
      const parsedMs = Date.parse(trimmed);
      if (!Number.isNaN(parsedMs)) {
        return Math.min(MAX_RETRY_DELAY_MS, Math.max(100, Math.round(parsedMs - Date.now())));
      }
    }
  }
  return Math.min(MAX_RETRY_DELAY_MS, 500 * Math.pow(2, attempt));
}

async function readResponsePayload(res) {
  if (!res) return null;
  if (typeof res.text === 'function') {
    const rawText = await res.text();
    if (!rawText) return null;
    try {
      return JSON.parse(rawText);
    } catch {
      return { rawText };
    }
  }
  if (typeof res.json === 'function') {
    try {
      return await res.json();
    } catch {
      return null;
    }
  }
  return res.body ?? null;
}

export async function executeBatchedMutations({
  operations = [],
  fetcher,
  maxRetries = 3,
  sleepFn = defaultSleep,
} = {}) {
  if (typeof fetcher !== 'function') {
    throw new Error('INVALID_FETCHER: fetcher function is required');
  }

  const succeeded = [];
  const failed = [];
  let totalAttempts = 0;

  for (const operation of operations) {
    let done = false;
    let retries = 0;

    while (!done) {
      totalAttempts += 1;
      let res;
      try {
        res = await fetcher(operation);
      } catch (err) {
        failed.push({
          operation,
          status: 0,
          error: String(err?.message || err),
        });
        done = true;
        continue;
      }

      const payload = await readResponsePayload(res);

      if (res && res.ok) {
        succeeded.push({
          operation,
          status: res.status ?? 200,
          body: payload,
        });
        done = true;
        continue;
      }

      const status = res?.status ?? 500;
      if (status === 429 && retries < maxRetries) {
        const delayMs = parseRetryDelayMs(res.headers, retries);
        retries += 1;
        await sleepFn(delayMs);
        continue;
      }

      failed.push({
        operation,
        status,
        error: payload ?? { message: `HTTP ${status}` },
      });
      done = true;
    }
  }

  return {
    succeeded,
    failed,
    attempts: totalAttempts,
    partialFailure: failed.length > 0,
  };
}

function sliceBatches(items, maxSize = MAX_OPTION_BATCH) {
  const batches = [];
  for (let i = 0; i < items.length; i += maxSize) {
    batches.push(items.slice(i, i + maxSize));
  }
  return batches;
}

export function buildOptionRequests({ fieldId, contextId, diffPlan }) {
  const basePath = `/rest/api/3/field/${encodeURIComponent(fieldId)}/context/${encodeURIComponent(contextId)}/option`;
  const stage1Requests = [];
  const postCreates = diffPlan?.stage1CreateBatches || [];

  for (const batch of postCreates) {
    const cleanOptions = [];
    for (const item of batch) {
      if (item.parentValue && !item.optionId) {
        throw new Error(
          `UNRESOLVED_CASCADING_PARENT: Cannot send child '${item.value}' in stage-1 batch without parent optionId`
        );
      }
      cleanOptions.push({
        value: item.value,
        disabled: Boolean(item.disabled),
        ...(item.optionId ? { optionId: String(item.optionId) } : {}),
      });
    }
    stage1Requests.push({
      kind: 'option_create_stage1',
      method: 'POST',
      path: basePath,
      body: { options: cleanOptions },
    });
  }

  const updateAndDeleteRequests = [];
  for (const batch of diffPlan?.updateBatches || []) {
    const cleanUpdates = batch.map(({ id, value, disabled, optionId }) => ({
      id,
      value,
      disabled: Boolean(disabled),
      ...(optionId ? { optionId: String(optionId) } : {}),
    }));
    updateAndDeleteRequests.push({
      kind: 'option_update_batch',
      method: 'PUT',
      path: basePath,
      body: { options: cleanUpdates },
    });
  }

  for (const optionId of diffPlan?.toDelete || []) {
    updateAndDeleteRequests.push({
      kind: 'option_delete',
      method: 'DELETE',
      optionId: String(optionId),
      path: `${basePath}/${encodeURIComponent(optionId)}`,
    });
  }

  return {
    basePath,
    stage1Requests,
    pendingChildCreates: diffPlan?.pendingChildCreates || [],
    updateAndDeleteRequests,
  };
}

export async function executeOptionMutations({
  fieldId,
  contextId,
  diffPlan,
  fetcher,
  maxRetries = 3,
  sleepFn = defaultSleep,
} = {}) {
  const { basePath, stage1Requests, pendingChildCreates, updateAndDeleteRequests } =
    buildOptionRequests({ fieldId, contextId, diffPlan });

  const stage1Result = await executeBatchedMutations({
    operations: stage1Requests,
    fetcher,
    maxRetries,
    sleepFn,
  });

  const parentIdByValue = new Map();
  for (const okRes of stage1Result.succeeded) {
    const createdList = Array.isArray(okRes.body?.options) ? okRes.body.options : [];
    for (const opt of createdList) {
      if (opt && !opt.optionId && opt.value && opt.id) {
        parentIdByValue.set(String(opt.value), String(opt.id));
      }
    }
  }

  const stage2Requests = [];
  const unresolvedErrors = [];
  if (pendingChildCreates.length > 0) {
    const resolvedChildren = [];
    for (const child of pendingChildCreates) {
      const resolvedParentId = parentIdByValue.get(child.parentValue);
      if (!resolvedParentId) {
        unresolvedErrors.push({
          operation: { kind: 'option_create_stage2_child', value: child.value, parentValue: child.parentValue },
          status: 0,
          error: `UNRESOLVED_CASCADING_PARENT: Stage-1 did not return ID for parent '${child.parentValue}'`,
        });
        continue;
      }
      resolvedChildren.push({
        value: child.value,
        disabled: Boolean(child.disabled),
        optionId: resolvedParentId,
      });
    }
    for (const batch of sliceBatches(resolvedChildren, MAX_OPTION_BATCH)) {
      stage2Requests.push({
        kind: 'option_create_stage2',
        method: 'POST',
        path: basePath,
        body: { options: batch },
      });
    }
  }

  const stage2Result = await executeBatchedMutations({
    operations: [...stage2Requests, ...updateAndDeleteRequests],
    fetcher,
    maxRetries,
    sleepFn,
  });

  const succeeded = [...stage1Result.succeeded, ...stage2Result.succeeded];
  const failed = [...stage1Result.failed, ...unresolvedErrors, ...stage2Result.failed];
  return {
    succeeded,
    failed,
    attempts: stage1Result.attempts + stage2Result.attempts,
    partialFailure: failed.length > 0,
  };
}

export function buildVersionComponentRequests({ syncPlan, kind }) {
  const isVersion = kind === 'version';
  const requests = [];
  for (const op of syncPlan?.operations || []) {
    if (op.action === 'skip') continue;
    if (isVersion) {
      requests.push({
        projectKey: op.projectKey,
        projectId: op.projectId,
        method: op.action === 'create' ? 'POST' : 'PUT',
        path: op.action === 'create' ? '/rest/api/3/version' : `/rest/api/3/version/${encodeURIComponent(op.payload.id)}`,
        body: op.payload,
      });
    } else {
      requests.push({
        projectKey: op.projectKey,
        projectId: op.projectId,
        method: op.action === 'create' ? 'POST' : 'PUT',
        path: op.action === 'create' ? '/rest/api/3/component' : `/rest/api/3/component/${encodeURIComponent(op.payload.id)}`,
        body: op.payload,
      });
    }
  }
  return requests;
}
