/**
 * Safe @forge/kvs key validator & 230 KiB UTF-8 base64 snapshot chunker with SHA-256 verification.
 * Meets Atlassian Forge KVS limits: <=500-char keys (no control whitespace), <240 KiB values, depth <=31.
 */

import { createHash } from 'node:crypto';

export const KVS_KEY_REGEX = /^(?! +$)[a-zA-Z0-9:._ #-]+$/;
export const KVS_OP_ID_REGEX = /^[a-zA-Z0-9._-]+$/;
export const KVS_KEY_MAX_LEN = 500;
export const KVS_SAFE_CHUNK_BYTES = 230 * 1024;
export const KVS_MAX_OBJECT_DEPTH = 31;
export const KVS_MAX_PART_COUNT = 10000;

export function validateKvsKey(key) {
  if (typeof key !== 'string' || key.length === 0 || key.length > KVS_KEY_MAX_LEN) {
    throw new Error(`INVALID_KVS_KEY: Key length must be 1..${KVS_KEY_MAX_LEN} chars`);
  }
  if (!KVS_KEY_REGEX.test(key)) {
    throw new Error(`INVALID_KVS_KEY: Key '${key}' contains forbidden characters`);
  }
  return key;
}

function assertValidOpId(opId) {
  if (typeof opId !== 'string' || opId.trim().length === 0 || !KVS_OP_ID_REGEX.test(opId.trim())) {
    throw new Error(`INVALID_KVS_KEY: opId '${String(opId)}' must be a non-empty [a-zA-Z0-9._-] string`);
  }
  return opId.trim();
}

function measureDepth(val, current = 1) {
  if (current > KVS_MAX_OBJECT_DEPTH) {
    throw new Error(`INVALID_KVS_DEPTH: Object nesting exceeds max depth ${KVS_MAX_OBJECT_DEPTH}`);
  }
  if (val && typeof val === 'object') {
    const children = Array.isArray(val) ? val : Object.values(val);
    for (const child of children) {
      measureDepth(child, current + 1);
    }
  }
}

export function chunkSnapshot(opId, payloadObj) {
  if (payloadObj === undefined) {
    throw new Error('INVALID_KVS_PAYLOAD: Cannot serialize undefined snapshot payload');
  }
  const safeOpId = assertValidOpId(opId);
  const metaKey = validateKvsKey(`snapshot:${safeOpId}:meta`);
  measureDepth(payloadObj);

  const jsonStr = JSON.stringify(payloadObj);
  if (jsonStr === undefined) {
    throw new Error('INVALID_KVS_PAYLOAD: Snapshot payload failed JSON serialization');
  }
  const sha256 = createHash('sha256').update(jsonStr, 'utf8').digest('hex');
  const b64 = Buffer.from(jsonStr, 'utf8').toString('base64');

  const chunks = [];
  for (let idx = 0, part = 0; idx < b64.length || (b64.length === 0 && part === 0); idx += KVS_SAFE_CHUNK_BYTES, part += 1) {
    const key = validateKvsKey(`snapshot:${safeOpId}:part:${part}`);
    chunks.push({
      key,
      value: b64.slice(idx, idx + KVS_SAFE_CHUNK_BYTES),
    });
    if (b64.length === 0) break;
  }

  return {
    metaKey,
    metaValue: {
      opId: safeOpId,
      partCount: chunks.length,
      totalBytes: Buffer.byteLength(jsonStr, 'utf8'),
      sha256,
    },
    chunks,
  };
}

export function reassembleChunks(opId, chunksMap = {}) {
  const safeOpId = assertValidOpId(opId);
  const metaKey = validateKvsKey(`snapshot:${safeOpId}:meta`);
  const meta = Object.hasOwn(chunksMap, metaKey) ? chunksMap[metaKey] : undefined;
  if (!meta || typeof meta !== 'object' || !Number.isInteger(meta.partCount) || meta.partCount < 1 || meta.partCount > KVS_MAX_PART_COUNT) {
    throw new Error(`MISSING_SNAPSHOT_CHUNK: Invalid or missing metadata record '${metaKey}'`);
  }

  const parts = [];
  for (let i = 0; i < meta.partCount; i += 1) {
    const partKey = validateKvsKey(`snapshot:${safeOpId}:part:${i}`);
    if (!Object.hasOwn(chunksMap, partKey) || typeof chunksMap[partKey] !== 'string') {
      throw new Error(`MISSING_SNAPSHOT_CHUNK: Missing chunk '${partKey}'`);
    }
    parts.push(chunksMap[partKey]);
  }

  const b64 = parts.join('');
  const jsonStr = Buffer.from(b64, 'base64').toString('utf8');
  const actualSha = createHash('sha256').update(jsonStr, 'utf8').digest('hex');
  if (actualSha !== meta.sha256) {
    throw new Error(`CHECKSUM_MISMATCH: Expected SHA-256 ${meta.sha256}, got ${actualSha}`);
  }
  return JSON.parse(jsonStr);
}
