/**
 * Custom field safety guards, deterministic two-stage cascading option diffing
 * (<=1,000/batch), child-before-parent deletes, and pure state simulation.
 */

export const MAX_OPTION_BATCH = 1000;

export const EDITABLE_CUSTOM_FIELD_TYPES = new Set([
  'com.atlassian.jira.plugin.system.customfieldtypes:select',
  'com.atlassian.jira.plugin.system.customfieldtypes:multiselect',
  'com.atlassian.jira.plugin.system.customfieldtypes:radiobuttons',
  'com.atlassian.jira.plugin.system.customfieldtypes:multicheckboxes',
  'com.atlassian.jira.plugin.system.customfieldtypes:cascadingselect',
]);

export function assertEditableField(fieldMeta) {
  if (!fieldMeta || typeof fieldMeta !== 'object') {
    throw new Error('INVALID_FIELD_META: field metadata object is required');
  }
  if (fieldMeta.isLocked === true) {
    throw new Error(`FIELD_LOCKED: Field '${fieldMeta.id || fieldMeta.name || 'unknown'}' is locked by Jira`);
  }
  const customType = fieldMeta.schema?.custom;
  if (!EDITABLE_CUSTOM_FIELD_TYPES.has(customType)) {
    throw new Error(
      `UNSUPPORTED_FIELD_TYPE: Custom type '${String(customType)}' does not support context options`
    );
  }
  return {
    editable: true,
    isCascading: customType === 'com.atlassian.jira.plugin.system.customfieldtypes:cascadingselect',
  };
}

function optionCompositeKey(parentValue, value) {
  return JSON.stringify([parentValue ?? null, value]);
}

function sliceBatches(items, maxSize = MAX_OPTION_BATCH) {
  const batches = [];
  for (let i = 0; i < items.length; i += maxSize) {
    batches.push(items.slice(i, i + maxSize));
  }
  return batches;
}

export function computeOptionDiff({
  currentOptions = [],
  desiredOptions = [],
  allowDelete = false,
  isCascading = false,
} = {}) {
  const curById = new Map();
  for (const opt of currentOptions) {
    if (opt && opt.id !== undefined && opt.id !== null) {
      curById.set(String(opt.id), opt);
    }
  }

  const curByKey = new Map();
  const curParentsByVal = new Map();
  for (const opt of currentOptions) {
    const parentId = opt.optionId !== undefined && opt.optionId !== null ? String(opt.optionId) : null;
    const parentVal = parentId ? (curById.get(parentId)?.value ?? null) : null;
    const entry = {
      id: opt.id !== undefined && opt.id !== null ? String(opt.id) : null,
      value: String(opt.value),
      disabled: Boolean(opt.disabled),
      optionId: parentId,
      parentValue: parentVal,
    };
    curByKey.set(optionCompositeKey(parentVal, entry.value), entry);
    if (!parentId && entry.id) {
      curParentsByVal.set(entry.value, entry.id);
    }
  }

  const desiredKeys = new Set();
  const desiredIds = new Set();
  const desiredNormalized = [];
  const desiredRootValues = new Set();

  for (const d of desiredOptions) {
    const rawParent = isCascading && d.parentValue != null ? String(d.parentValue).trim() : '';
    const parentVal = isCascading && rawParent.length > 0 ? rawParent : null;
    const value = String(d.value ?? '').trim();
    if (value.length === 0) {
      throw new Error('INVALID_OPTION_VALUE: option value must be non-empty');
    }
    const id = d.id !== undefined && d.id !== null ? String(d.id).trim() : null;
    if (id) {
      if (desiredIds.has(id)) {
        throw new Error(`DUPLICATE_OPTION_ID: duplicate option id '${id}' in desiredOptions`);
      }
      desiredIds.add(id);
    }
    const key = optionCompositeKey(parentVal, value);
    if (desiredKeys.has(key)) {
      throw new Error(`DUPLICATE_OPTION_VALUE: duplicate option '${value}' under parent '${parentVal ?? 'root'}'`);
    }
    desiredKeys.add(key);
    if (parentVal === null) {
      desiredRootValues.add(value);
    }
    desiredNormalized.push({
      id,
      parentValue: parentVal,
      value,
      disabled: Boolean(d.disabled),
    });
  }

  if (isCascading) {
    for (const item of desiredNormalized) {
      if (item.parentValue !== null && !desiredRootValues.has(item.parentValue) && !curParentsByVal.has(item.parentValue)) {
        throw new Error(
          `ORPHAN_CASCADING_PARENT: parent option '${item.parentValue}' does not exist for child '${item.value}'`
        );
      }
    }
  }

  // Always evaluate parents before children so renamed/new parents resolve cleanly
  const orderedDesired = [
    ...desiredNormalized.filter((item) => item.parentValue === null),
    ...desiredNormalized.filter((item) => item.parentValue !== null),
  ];

  // Track original-name -> new-name map for parents renamed by explicit id
  const renamedParentOldByNew = new Map();
  const toCreate = [];
  const stage1Creates = [];
  const pendingChildCreates = [];
  const toUpdate = [];
  const matchedCurIds = new Set();
  const matchedCurKeys = new Set();
  let unchanged = 0;

  for (const item of orderedDesired) {
    const rawExistingById = item.id ? curById.get(item.id) : null;
    const oldParentVal = item.parentValue && renamedParentOldByNew.has(item.parentValue)
      ? renamedParentOldByNew.get(item.parentValue)
      : item.parentValue;

    const byCompositeKey = curByKey.get(optionCompositeKey(item.parentValue, item.value))
      || (oldParentVal !== item.parentValue ? curByKey.get(optionCompositeKey(oldParentVal, item.value)) : null);

    // Explicit id always takes precedence (enables label swaps A<->B cleanly)
    const existing = rawExistingById
      ? {
          id: String(rawExistingById.id),
          value: String(rawExistingById.value),
          disabled: Boolean(rawExistingById.disabled),
          optionId: rawExistingById.optionId ? String(rawExistingById.optionId) : null,
          parentValue: rawExistingById.optionId
            ? (curById.get(String(rawExistingById.optionId))?.value ?? null)
            : null,
        }
      : byCompositeKey;

    if (!existing) {
      const payload = { value: item.value, disabled: item.disabled };
      if (isCascading && item.parentValue !== null) {
        const existingParentId = curParentsByVal.get(item.parentValue) || (
          renamedParentOldByNew.has(item.parentValue)
            ? curParentsByVal.get(renamedParentOldByNew.get(item.parentValue))
            : null
        );
        if (existingParentId) {
          payload.optionId = existingParentId;
          stage1Creates.push(payload);
        } else {
          payload.parentValue = item.parentValue;
          pendingChildCreates.push(payload);
        }
      } else {
        stage1Creates.push(payload);
      }
      toCreate.push(payload);
    } else {
      if (existing.id) matchedCurIds.add(existing.id);
      matchedCurKeys.add(optionCompositeKey(existing.parentValue, existing.value));
      if (item.parentValue === null && existing.value !== item.value) {
        renamedParentOldByNew.set(item.value, existing.value);
      }
      const targetParentId = item.parentValue
        ? (curParentsByVal.get(item.parentValue) || existing.optionId || null)
        : existing.optionId;
      if (
        existing.disabled !== item.disabled ||
        existing.value !== item.value ||
        (item.parentValue !== null && existing.parentValue !== item.parentValue && existing.parentValue !== oldParentVal)
      ) {
        const upd = {
          id: existing.id,
          value: item.value,
          disabled: item.disabled,
        };
        if (targetParentId) upd.optionId = targetParentId;
        toUpdate.push(upd);
      } else {
        unchanged += 1;
      }
    }
  }

  const toDisable = [];
  const toDeleteEntries = [];
  for (const [key, cur] of curByKey.entries()) {
    const isMatched = cur.id ? matchedCurIds.has(cur.id) : matchedCurKeys.has(key);
    if (isMatched) continue;
    if (allowDelete === true) {
      if (cur.id) toDeleteEntries.push(cur);
    } else if (cur.disabled !== true) {
      const dis = {
        id: cur.id,
        value: cur.value,
        disabled: true,
      };
      if (cur.optionId) dis.optionId = cur.optionId;
      toDisable.push(dis);
    }
  }

  // Delete cascading child options before parent options (Jira HTTP 400 otherwise)
  toDeleteEntries.sort((a, b) => Number(Boolean(b.optionId)) - Number(Boolean(a.optionId)));
  const toDelete = toDeleteEntries.map((c) => c.id);

  const allUpdates = [...toUpdate, ...toDisable];
  const hasChanges = toCreate.length > 0 || allUpdates.length > 0 || toDelete.length > 0;

  return {
    hasChanges,
    toCreate,
    stage1Creates,
    pendingChildCreates,
    toUpdate,
    toDisable,
    toDelete,
    createBatches: sliceBatches(toCreate, MAX_OPTION_BATCH),
    stage1CreateBatches: sliceBatches(stage1Creates, MAX_OPTION_BATCH),
    updateBatches: sliceBatches(allUpdates, MAX_OPTION_BATCH),
    summary: {
      creates: toCreate.length,
      updates: toUpdate.length,
      disables: toDisable.length,
      deletes: toDelete.length,
      unchanged,
    },
  };
}

export function applyOptionDiffToState(currentOptions = [], diffPlan = {}) {
  const deleteSet = new Set((diffPlan.toDelete || []).map(String));
  const updateById = new Map();
  for (const upd of [...(diffPlan.toUpdate || []), ...(diffPlan.toDisable || [])]) {
    updateById.set(String(upd.id), upd);
  }

  let nextNumericId = 90000;
  for (const opt of currentOptions) {
    const n = Number(opt?.id);
    if (Number.isInteger(n) && n >= nextNumericId) nextNumericId = n + 1;
  }

  const nextState = [];
  const rootIdByVal = new Map();
  for (const opt of currentOptions) {
    const id = String(opt.id);
    if (deleteSet.has(id)) continue;
    const upd = updateById.get(id);
    const merged = upd
      ? {
          id,
          value: upd.value,
          disabled: Boolean(upd.disabled),
          ...(upd.optionId ? { optionId: String(upd.optionId) } : opt.optionId ? { optionId: String(opt.optionId) } : {}),
        }
      : {
          id,
          value: String(opt.value),
          disabled: Boolean(opt.disabled),
          ...(opt.optionId ? { optionId: String(opt.optionId) } : {}),
        };
    nextState.push(merged);
    if (!merged.optionId) rootIdByVal.set(merged.value, merged.id);
  }

  for (const c of diffPlan.toCreate || []) {
    const newId = String(nextNumericId++);
    let parentId = c.optionId ? String(c.optionId) : undefined;
    if (!parentId && c.parentValue) {
      parentId = rootIdByVal.get(c.parentValue);
      if (!parentId) {
        throw new Error(`ORPHAN_CASCADING_PARENT: unresolved parent '${c.parentValue}' during state apply`);
      }
    }
    const created = {
      id: newId,
      value: String(c.value),
      disabled: Boolean(c.disabled),
      ...(parentId ? { optionId: parentId } : {}),
    };
    nextState.push(created);
    if (!parentId) rootIdByVal.set(created.value, created.id);
  }

  return nextState;
}
