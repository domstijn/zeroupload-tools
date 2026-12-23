/**
 * Tamper-evident audit entry builder, SHA-256 verification, and conflict-aware rollback planner.
 */

import { createHash } from 'node:crypto';
import { computeOptionDiff } from './optionDiff.mjs';

function computeEntryDigest(entry) {
  const canonical = {
    opId: String(entry.opId),
    actorAccountId: String(entry.actorAccountId),
    policyId: entry.policyId ?? null,
    target: entry.target ?? {},
    beforeState: entry.beforeState ?? [],
    afterState: entry.afterState ?? [],
    diffSummary: entry.diffSummary ?? {},
    timestamp: entry.timestamp,
  };
  return createHash('sha256').update(JSON.stringify(canonical), 'utf8').digest('hex');
}

export function buildAuditEntry({
  opId,
  actorAccountId,
  policyId = null,
  target,
  beforeState = [],
  afterState = [],
  diffSummary = {},
  timestamp,
} = {}) {
  const safeBefore = structuredClone(beforeState);
  const safeAfter = structuredClone(afterState);
  const canonical = {
    opId: String(opId),
    actorAccountId: String(actorAccountId),
    policyId: policyId ?? null,
    target: structuredClone(target ?? {}),
    beforeState: safeBefore,
    afterState: safeAfter,
    diffSummary: structuredClone(diffSummary),
    timestamp: timestamp || new Date().toISOString(),
  };

  return {
    ...canonical,
    integritySha256: computeEntryDigest(canonical),
  };
}

function indexById(items) {
  const map = new Map();
  for (const item of Array.isArray(items) ? items : []) {
    if (item && item.id !== undefined && item.id !== null) {
      map.set(String(item.id), item);
    }
  }
  return map;
}

export function planRollback({ snapshot, currentLiveState = [] } = {}) {
  if (!snapshot || typeof snapshot !== 'object') {
    throw new Error('INVALID_SNAPSHOT: snapshot object is required for rollback planning');
  }
  if (typeof snapshot.integritySha256 === 'string' && snapshot.integritySha256.length > 0) {
    const actualDigest = computeEntryDigest(snapshot);
    if (actualDigest !== snapshot.integritySha256) {
      throw new Error(
        `CHECKSUM_MISMATCH: Snapshot '${String(snapshot.opId)}' failed audit integrity verification`
      );
    }
  }

  const targetType = snapshot.target?.targetType || snapshot.target?.type || 'field_options';
  if (targetType !== 'field_options') {
    throw new Error(
      `ROLLBACK_UNSUPPORTED_TARGET: Rollback automation supports 'field_options', got '${String(targetType)}'`
    );
  }

  const beforeState = Array.isArray(snapshot.beforeState) ? snapshot.beforeState : [];
  const afterState = Array.isArray(snapshot.afterState) ? snapshot.afterState : [];
  const liveList = Array.isArray(currentLiveState) ? currentLiveState : [];

  const beforeById = indexById(beforeState);
  const afterById = indexById(afterState);
  const liveById = indexById(liveList);

  const conflicts = [];

  for (const [id, afterItem] of afterById.entries()) {
    const liveItem = liveById.get(id);
    if (!liveItem) {
      conflicts.push({
        id,
        type: 'deleted_externally',
        expected: afterItem,
        actual: null,
      });
      continue;
    }
    const drifted =
      String(liveItem.value) !== String(afterItem.value) ||
      Boolean(liveItem.disabled) !== Boolean(afterItem.disabled) ||
      String(liveItem.optionId ?? '') !== String(afterItem.optionId ?? '');
    if (drifted) {
      conflicts.push({
        id,
        type: 'modified_externally',
        expected: afterItem,
        actual: liveItem,
      });
    }
  }

  for (const [id, liveItem] of liveById.entries()) {
    if (!afterById.has(id) && !beforeById.has(id)) {
      conflicts.push({
        id,
        type: 'added_externally',
        expected: null,
        actual: liveItem,
      });
    }
  }

  const isCascading =
    beforeState.some((o) => Boolean(o.optionId)) || liveList.some((o) => Boolean(o.optionId));

  const conflictIds = new Set(conflicts.map((c) => String(c.id)));
  const nonConflictingLive = liveList.filter((item) => !conflictIds.has(String(item.id)));
  const nonConflictingDesired = beforeState
    .filter((item) => !conflictIds.has(String(item.id)))
    .filter((item) => !item.optionId || !conflictIds.has(String(item.optionId)))
    .map((item) => ({
      id: String(item.id),
      parentValue: item.optionId ? (beforeById.get(String(item.optionId))?.value ?? null) : null,
      value: String(item.value),
      disabled: Boolean(item.disabled),
    }));

  const reverseDiff = computeOptionDiff({
    currentOptions: conflictIds.size === 0 ? liveList : nonConflictingLive,
    desiredOptions: nonConflictingDesired,
    allowDelete: false,
    isCascading,
  });

  return {
    opId: snapshot.opId,
    reverseDiff,
    conflicts,
  };
}
