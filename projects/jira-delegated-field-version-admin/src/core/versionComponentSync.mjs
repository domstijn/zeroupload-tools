/**
 * Deterministic cross-project Version & Component sync planners matching Jira REST API v3.
 * Hardened against prototype key lookups, numeric projectId schema, and explicit null/empty clearing.
 */

const ISO_DATE_RE = /^(\d{4})-(\d{2})-(\d{2})$/;

export const COMPONENT_ASSIGNEE_TYPES = new Set([
  'PROJECT_DEFAULT',
  'COMPONENT_LEAD',
  'PROJECT_LEAD',
  'UNASSIGNED',
]);

function getOwnList(mapObj, key1, key2) {
  if (!mapObj || typeof mapObj !== 'object') return [];
  if (Object.hasOwn(mapObj, key1) && Array.isArray(mapObj[key1])) return mapObj[key1];
  if (Object.hasOwn(mapObj, key2) && Array.isArray(mapObj[key2])) return mapObj[key2];
  return [];
}

function toJiraProjectId(rawId) {
  const str = String(rawId);
  return /^\d+$/.test(str) ? Number(str) : str;
}

export function assertValidIsoDate(dateStr, label = 'date') {
  if (dateStr === undefined || dateStr === null || dateStr === '') return null;
  if (typeof dateStr !== 'string') {
    throw new Error(`INVALID_ISO_DATE: ${label} must be a YYYY-MM-DD string`);
  }
  const m = ISO_DATE_RE.exec(dateStr.trim());
  if (!m) {
    throw new Error(`INVALID_ISO_DATE: ${label} '${dateStr}' does not match YYYY-MM-DD`);
  }
  const y = Number(m[1]);
  const month = Number(m[2]);
  const day = Number(m[3]);
  const dt = new Date(Date.UTC(y, month - 1, day));
  if (
    dt.getUTCFullYear() !== y ||
    dt.getUTCMonth() !== month - 1 ||
    dt.getUTCDate() !== day
  ) {
    throw new Error(`INVALID_ISO_DATE: ${label} '${dateStr}' is not a valid calendar date`);
  }
  return dateStr.trim();
}

export function planVersionSync({
  sourceVersion,
  targetProjects = [],
  existingVersionsByProject = {},
} = {}) {
  if (!sourceVersion || typeof sourceVersion.name !== 'string' || !sourceVersion.name.trim()) {
    throw new Error('INVALID_VERSION: sourceVersion.name is required');
  }
  const name = sourceVersion.name.trim();
  const description = sourceVersion.description ?? '';
  const archived = Boolean(sourceVersion.archived);
  const released = Boolean(sourceVersion.released);
  const startDate = assertValidIsoDate(sourceVersion.startDate, 'startDate');
  const releaseDate = assertValidIsoDate(sourceVersion.releaseDate, 'releaseDate');

  if (startDate && releaseDate && releaseDate < startDate) {
    throw new Error(`INVALID_ISO_DATE: releaseDate (${releaseDate}) cannot precede startDate (${startDate})`);
  }

  const operations = [];
  let creates = 0;
  let updates = 0;
  let skips = 0;

  for (const proj of targetProjects) {
    const projectIdStr = String(proj.id);
    const projectId = toJiraProjectId(proj.id);
    const projectKey = String(proj.key);
    const existingList = getOwnList(existingVersionsByProject, projectKey, projectIdStr);
    const match = existingList.find((v) => String(v.name).trim() === name);

    if (!match) {
      creates += 1;
      operations.push({
        projectId: projectIdStr,
        projectKey,
        action: 'create',
        payload: {
          projectId,
          name,
          description,
          archived,
          released,
          ...(startDate ? { startDate } : {}),
          ...(releaseDate ? { releaseDate } : {}),
        },
      });
      continue;
    }

    const sameDesc = (match.description ?? '') === description;
    const sameArch = Boolean(match.archived) === archived;
    const sameRel = Boolean(match.released) === released;
    const sameStart = (match.startDate ?? null) === startDate;
    const sameRelease = (match.releaseDate ?? null) === releaseDate;

    if (sameDesc && sameArch && sameRel && sameStart && sameRelease) {
      skips += 1;
      operations.push({ projectId: projectIdStr, projectKey, action: 'skip', existingId: String(match.id) });
    } else {
      updates += 1;
      operations.push({
        projectId: projectIdStr,
        projectKey,
        action: 'update',
        payload: {
          id: String(match.id),
          projectId,
          name,
          description,
          archived,
          released,
          startDate: startDate ?? null,
          releaseDate: releaseDate ?? null,
        },
      });
    }
  }

  return {
    totalTargets: targetProjects.length,
    operations,
    summary: { creates, updates, skips },
  };
}

export function planComponentSync({
  sourceComponent,
  targetProjects = [],
  existingComponentsByProject = {},
  activeAccountIds = null,
} = {}) {
  if (!sourceComponent || typeof sourceComponent.name !== 'string' || !sourceComponent.name.trim()) {
    throw new Error('INVALID_COMPONENT: sourceComponent.name is required');
  }
  const name = sourceComponent.name.trim();
  const description = sourceComponent.description ?? '';
  const assigneeType = sourceComponent.assigneeType || 'PROJECT_DEFAULT';
  if (!COMPONENT_ASSIGNEE_TYPES.has(assigneeType)) {
    throw new Error(`INVALID_ASSIGNEE_TYPE: unsupported assigneeType '${String(assigneeType)}'`);
  }

  const leadAccountId = sourceComponent.leadAccountId ? String(sourceComponent.leadAccountId).trim() : null;
  if (leadAccountId && activeAccountIds !== null && activeAccountIds !== undefined) {
    const activeSet = activeAccountIds instanceof Set ? activeAccountIds : new Set(activeAccountIds);
    if (!activeSet.has(leadAccountId)) {
      throw new Error(`INACTIVE_COMPONENT_LEAD: leadAccountId '${leadAccountId}' is inactive or missing`);
    }
  }

  const operations = [];
  let creates = 0;
  let updates = 0;
  let skips = 0;

  for (const proj of targetProjects) {
    const projectIdStr = String(proj.id);
    const projectKey = String(proj.key);
    const existingList = getOwnList(existingComponentsByProject, projectKey, projectIdStr);
    const match = existingList.find((c) => String(c.name).trim() === name);

    if (!match) {
      creates += 1;
      operations.push({
        projectId: projectIdStr,
        projectKey,
        action: 'create',
        payload: {
          name,
          description,
          assigneeType,
          project: projectKey,
          projectId: projectIdStr,
          ...(leadAccountId ? { leadAccountId } : {}),
        },
      });
      continue;
    }

    const sameDesc = (match.description ?? '') === description;
    const sameType = (match.assigneeType || 'PROJECT_DEFAULT') === assigneeType;
    const sameLead = (match.leadAccountId || null) === leadAccountId;

    if (sameDesc && sameType && sameLead) {
      skips += 1;
      operations.push({ projectId: projectIdStr, projectKey, action: 'skip', existingId: String(match.id) });
    } else {
      updates += 1;
      operations.push({
        projectId: projectIdStr,
        projectKey,
        action: 'update',
        payload: {
          id: String(match.id),
          name,
          description,
          assigneeType,
          project: projectKey,
          projectId: projectIdStr,
          leadAccountId: leadAccountId ?? '',
        },
      });
    }
  }

  return {
    totalTargets: targetProjects.length,
    operations,
    summary: { creates, updates, skips },
  };
}
