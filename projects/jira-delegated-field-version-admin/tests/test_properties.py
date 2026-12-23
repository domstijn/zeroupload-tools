#!/usr/bin/env python3
"""Seeded randomized property & invariant tests for DelegateOps (TC-018)."""

from __future__ import annotations

import json
import os
import random
import subprocess
from pathlib import Path

PROPERTY_TEST_CASES = 100
PROJ_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJ_ROOT / "src"


def run_node_properties(cases: list[dict]) -> dict:
    env = {**os.environ, "DELEGATEOPS_SRC": str(SRC_DIR)}
    script = (
        "import fs from 'node:fs';\n"
        "import { pathToFileURL } from 'node:url';\n"
        "const srcRoot = process.env.DELEGATEOPS_SRC;\n"
        "const modUrl = (rel) => pathToFileURL(`${srcRoot}/${rel}`).href;\n"
        "const CASES = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
        "const { computeOptionDiff, applyOptionDiffToState } = await import(modUrl('core/optionDiff.mjs'));\n"
        "const { chunkSnapshot, reassembleChunks, validateKvsKey } = await import(modUrl('core/kvsChunker.mjs'));\n"
        "const { buildAuditEntry, planRollback } = await import(modUrl('core/auditRollback.mjs'));\n"
        "const { parseOptionsCsv, exportOptionsCsv } = await import(modUrl('core/csvOptions.mjs'));\n"
        "let checked = 0;\n"
        "for (const c of CASES) {\n"
        "  const d1 = computeOptionDiff({ currentOptions: c.initial, desiredOptions: c.desired, allowDelete: false, isCascading: false });\n"
        "  if (!d1.createBatches.every((b) => b.length <= 1000)) throw new Error('Batch exceeded 1000');\n"
        "  const after = applyOptionDiffToState(c.initial, d1);\n"
        "  const d2 = computeOptionDiff({ currentOptions: after, desiredOptions: c.desired, allowDelete: false, isCascading: false });\n"
        "  if (d2.hasChanges) throw new Error('Diff not idempotent on case ' + c.idx);\n"
        "  const enabledVals = new Set(after.filter((o) => !o.disabled).map((o) => o.value));\n"
        "  const desiredEnabledVals = new Set(c.desired.filter((o) => !o.disabled).map((o) => o.value));\n"
        "  if (enabledVals.size !== desiredEnabledVals.size) throw new Error('Enabled cardinality mismatch on ' + c.idx);\n"
        "  for (const v of desiredEnabledVals) if (!enabledVals.has(v)) throw new Error('Missing desired enabled value ' + v);\n"
        "  const snap = buildAuditEntry({ opId: 'prop-' + c.idx, actorAccountId: 'acct-1', policyId: 'pol-1', target: { fieldId: 'cf_1', contextId: '1' }, beforeState: c.initial, afterState: after, diffSummary: d1.summary, timestamp: '2026-12-23T00:00:00Z' });\n"
        "  const rb = planRollback({ snapshot: snap, currentLiveState: after });\n"
        "  if (rb.conflicts.length !== 0) throw new Error('Unexpected rollback conflict on clean state ' + c.idx);\n"
        "  const chunked = chunkSnapshot('prop-' + c.idx, snap);\n"
        "  validateKvsKey(chunked.metaKey);\n"
        "  const store = { [chunked.metaKey]: chunked.metaValue };\n"
        "  for (const ch of chunked.chunks) {\n"
        "    validateKvsKey(ch.key);\n"
        "    if (Buffer.byteLength(ch.value, 'utf8') > 235520) throw new Error('Chunk exceeded 230 KiB');\n"
        "    store[ch.key] = ch.value;\n"
        "  }\n"
        "  const restored = reassembleChunks('prop-' + c.idx, store);\n"
        "  if (JSON.stringify(restored) !== JSON.stringify(snap)) throw new Error('KVS roundtrip mismatch');\n"
        "  const csv = exportOptionsCsv(c.desired.map((o) => ({ parentValue: null, value: o.value, disabled: o.disabled })));\n"
        "  const parsed = parseOptionsCsv(csv, { isCascading: false });\n"
        "  if (parsed.length !== c.desired.length) throw new Error('CSV row count mismatch');\n"
        "  checked += 1;\n"
        "}\n"
        "console.log(JSON.stringify({ checked }));\n"
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=json.dumps(cases),
        text=True,
        capture_output=True,
        env=env,
        cwd=str(PROJ_ROOT),
    )
    assert proc.returncode == 0, f"Property suite failed: {proc.stderr.strip()}\n{proc.stdout.strip()}"
    return json.loads(proc.stdout.strip())


def test_tc_018_seeded_option_kvs_rollback_properties() -> None:
    """TC-018 [oracle-parity]: Verify 100 seeded random diff/KVS/rollback/CSV cases preserve invariants."""
    rng = random.Random(20261223)
    vocab = [f"Label-{i:02d}" for i in range(18)] + ["België-€", "Team, A & B"]
    cases = []
    for idx in range(PROPERTY_TEST_CASES):
        init_names = rng.sample(vocab, k=rng.randint(2, 8))
        initial = [
            {"id": str(1000 + i), "value": name, "disabled": rng.choice([False, False, True])}
            for i, name in enumerate(init_names)
        ]
        des_names = rng.sample(vocab, k=rng.randint(2, 10))
        desired = [
            {"parentValue": None, "value": name, "disabled": rng.choice([False, False, True])}
            for name in des_names
        ]
        cases.append({"idx": idx, "initial": initial, "desired": desired})

    res = run_node_properties(cases)
    assert res["checked"] == PROPERTY_TEST_CASES


if __name__ == "__main__":
    test_tc_018_seeded_option_kvs_rollback_properties()
    print(f"PASS: All {PROPERTY_TEST_CASES} TC-018 property invariant cases passed!")
