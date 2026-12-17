#!/usr/bin/env python3
"""Deterministic enforcement for the 5-Layer Deep-Vertical Quality Protocol."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROJECTS_DIR = REPO_ROOT / "projects"
DEFAULT_STATE_PATH = REPO_ROOT / "pipeline" / "state.json"
DEFAULT_KAIZEN_PATH = REPO_ROOT / "pipeline" / "kaizen.json"

MANDATORY_MATRIX_CATEGORIES = (
    "happy-path",
    "boundary-math",
    "malformed-input",
    "state-recovery",
    "security-injection",
    "oracle-parity",
)

MANDATORY_CONTRACT_SECTIONS = (
    "## Primary Sources & Domain Oracles",
    "## State Machine & Flows",
    "## Mathematical & Structural Invariants",
    "## Failure Modes & Honest Errors",
)

PLACEHOLDER_RE = re.compile(r"<[A-Z][A-Z0-9_ -]{2,}>")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
TC_ID_RE = re.compile(r"\bTC-\d{3}\b")
REG_ID_RE = re.compile(r"\bREG-\d{3}\b")
MAILTO_URI_RE = re.compile(r"\((mailto:[^)]+)\)")
GREETING_LINE_RE = re.compile(r"^\s*(dag|hi|hallo|beste)\b", re.IGNORECASE)

OUTREACH_BANNED_PHRASES = (
    "kan dit even door",
    "betaalde tool",
    "loopt prima",
    "een kort antwoord volstaat",
    "mind forwarding",
    "is plenty",
    "maanden pro gratis",
    "levenslange partner",
    "gratis proefcheck",
    "evaluating commercial software",
    "<blockquote",
    "apple-mail-urlsharewrapperclass",
)

MARKETPLACE_SIGNALS = (
    "slack.com",
    "linear.app",
    "stripe.com",
    "shopify",
    "atlassian",
    "hubspot",
    "exact",
    "teamleader",
    "yuki",
    "xero",
    "quickbooks",
    "marketplace",
    "app store",
    "chrome web store",
    "integrations",
    "native",
    "odoo",
    "http",
)


def strip_html_comments(text: str) -> str:
    return HTML_COMMENT_RE.sub("", text)


def _find_placeholders(text: str) -> list[str]:
    return sorted(set(PLACEHOLDER_RE.findall(text)))


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _collect_test_files(tests_dir: Path) -> list[Path]:
    if not tests_dir.is_dir():
        return []
    return sorted(
        {p for pat in ("test_*.py", "*_test.py") for p in tests_dir.glob(pat) if p.is_file()}
    )


def _count_asserts(path: Path) -> int:
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return len(re.findall(r"\bassert\b", source))
    count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            count += 1
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr.startswith("assert"):
                count += 1
    return count


def _run_test_suite(proj_dir: Path) -> tuple[bool, list[str], list[str]]:
    """Run all test_*.py / *_test.py files. Returns (all_passed, passed_rels, failures)."""
    tests_dir = proj_dir / "tests"
    test_files = _collect_test_files(tests_dir)
    if not test_files:
        return False, [], [f"No test_*.py or *_test.py files found in {tests_dir}"]

    passed: list[str] = []
    failures: list[str] = []
    for test_file in test_files:
        rel = str(test_file.relative_to(proj_dir))
        proc = subprocess.run(
            [sys.executable, str(test_file)],
            cwd=str(proj_dir),
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            passed.append(rel)
        else:
            snippet = (proc.stderr or proc.stdout or f"exit {proc.returncode}").strip().splitlines()
            tail = snippet[-1] if snippet else f"exit {proc.returncode}"
            failures.append(f"{rel} failed (exit {proc.returncode}): {tail}")
    return len(failures) == 0, passed, failures


def _read_matrix_rows(matrix_text: str) -> tuple[dict[str, str], list[str]]:
    """Parse markdown table rows of `| TC-xxx | category | ... |` from TEST_MATRIX.md."""
    tc_categories: dict[str, str] = {}
    categories_seen: list[str] = []
    for line in strip_html_comments(matrix_text).splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        tc_match = TC_ID_RE.search(cells[0])
        if tc_match:
            tc_id = tc_match.group(0)
            cat = cells[1].lower()
            tc_categories[tc_id] = cat
            categories_seen.append(cat)
    return tc_categories, categories_seen


def validate_discovery_fields(raw: dict[str, Any]) -> list[str]:
    """Validate Layer 1 (marketplace-first + primary oracle + no stateless converters)."""
    errors: list[str] = []
    workflow_type = str(raw.get("workflow_type") or "recurring-workflow").strip().lower()
    if workflow_type == "stateless-converter":
        errors.append(
            "workflow_type='stateless-converter' blocked by Stage 1 Kaizen Cycle 17 rule "
            "(build recurring operational workflows or deep verticals instead)"
        )

    marketplace_audit = str(raw.get("marketplace_audit") or "").strip()
    if len(marketplace_audit) < 10 or not any(tok in marketplace_audit.lower() for tok in MARKETPLACE_SIGNALS):
        errors.append(
            "marketplace_audit missing or lacks a direct ecosystem marketplace/store/native check"
        )

    oracle_source = str(raw.get("oracle_source") or "").strip()
    if len(oracle_source) < 8:
        errors.append(
            "oracle_source missing (must cite primary vendor docs, spec/XSD, sandbox, or pilot practitioner)"
        )
    return errors


def check_discovery(slug: str, state_path: Path = DEFAULT_STATE_PATH) -> list[str]:
    if not state_path.is_file():
        return [f"Missing state file: {state_path}"]
    state = json.loads(state_path.read_text(encoding="utf-8"))
    opp = next((o for o in state.get("opportunities", []) if o.get("id") == slug), None)
    if not opp:
        return [f"Opportunity '{slug}' not found in {state_path}"]
    return validate_discovery_fields(opp)


def check_contract(proj_dir: Path) -> list[str]:
    """Enforce Layers 1 & 2: DOMAIN_CONTRACT.md + TEST_MATRIX.md before Stage 3 coding."""
    errors: list[str] = []
    contract_path = proj_dir / "DOMAIN_CONTRACT.md"
    matrix_path = proj_dir / "TEST_MATRIX.md"

    if not contract_path.is_file():
        errors.append("Missing required DOMAIN_CONTRACT.md")
    else:
        contract_raw = strip_html_comments(contract_path.read_text(encoding="utf-8"))
        placeholders = _find_placeholders(contract_raw)
        if placeholders:
            errors.append(f"Unreplaced placeholders in DOMAIN_CONTRACT.md: {', '.join(placeholders)}")
        if re.search(r"\[UNVERIFIED|NEEDS ORACLE", contract_raw, re.IGNORECASE):
            errors.append("DOMAIN_CONTRACT.md still contains '[UNVERIFIED' / 'NEEDS ORACLE' items")
        for sec in MANDATORY_CONTRACT_SECTIONS:
            if sec not in contract_raw:
                errors.append(f"DOMAIN_CONTRACT.md missing required section: '{sec}'")
        if not re.search(r"https?://\S+|oracle:", contract_raw, re.IGNORECASE):
            errors.append("DOMAIN_CONTRACT.md must cite at least one primary URL or 'oracle:' source")

    if not matrix_path.is_file():
        errors.append("Missing required TEST_MATRIX.md")
    else:
        matrix_raw = strip_html_comments(matrix_path.read_text(encoding="utf-8"))
        placeholders = _find_placeholders(matrix_raw)
        if placeholders:
            errors.append(f"Unreplaced placeholders in TEST_MATRIX.md: {', '.join(placeholders)}")
        tc_categories, seen = _read_matrix_rows(matrix_raw)
        if len(tc_categories) < len(MANDATORY_MATRIX_CATEGORIES):
            errors.append(
                f"TEST_MATRIX.md must define at least {len(MANDATORY_MATRIX_CATEGORIES)} TC-xxx rows "
                f"(found {len(tc_categories)})"
            )
        missing_cats = [c for c in MANDATORY_MATRIX_CATEGORIES if c not in seen]
        if missing_cats:
            errors.append(f"TEST_MATRIX.md missing mandatory categories: {', '.join(missing_cats)}")

    return errors


def _all_test_text(tests_dir: Path) -> str:
    parts: list[str] = []
    for p in _collect_test_files(tests_dir):
        parts.append(p.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


def record_red_phase(proj_dir: Path) -> tuple[bool, list[str]]:
    """Run check-contract, verify failing tests (Red phase), and lock test hashes."""
    errors = check_contract(proj_dir)
    if errors:
        return False, errors

    matrix_text = (proj_dir / "TEST_MATRIX.md").read_text(encoding="utf-8")
    tc_categories, _ = _read_matrix_rows(matrix_text)
    tests_dir = proj_dir / "tests"
    test_files = _collect_test_files(tests_dir)
    if not test_files:
        return False, [f"No test_*.py or *_test.py files found in {tests_dir}"]

    combined = _all_test_text(tests_dir)
    missing_tcs = [tc for tc in sorted(tc_categories) if tc not in combined]
    if missing_tcs:
        return False, [f"Contract tests do not reference TEST_MATRIX IDs: {', '.join(missing_tcs)}"]

    all_passed, _passed, failures = _run_test_suite(proj_dir)
    contract_failures = [
        f
        for f in failures
        if TC_ID_RE.search((proj_dir / f.split(" failed ")[0]).read_text(encoding="utf-8", errors="replace"))
    ]
    if all_passed or not contract_failures:
        return False, [
            "Red phase violation: contract tests referencing TC-xxx must FAIL before implementation begins "
            "(prove red-green TDD before unlocking STAGE_3_BUILD)"
        ]

    file_records: dict[str, dict[str, Any]] = {}
    for tf in test_files:
        rel = str(tf.relative_to(proj_dir))
        file_records[rel] = {
            "sha256": _sha256_file(tf),
            "asserts": _count_asserts(tf),
        }

    lock_dir = proj_dir / ".quality"
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_payload = {
        "schema": "zeroupload.quality.red_lock/v1",
        "red_phase_failed": True,
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tc_ids": sorted(tc_categories),
        "failures_observed": failures,
        "files": file_records,
    }
    (lock_dir / "contract_tests.lock.json").write_text(
        json.dumps(lock_payload, indent=2) + "\n", encoding="utf-8"
    )
    return True, []


def check_red_phase(proj_dir: Path) -> list[str]:
    errors: list[str] = []
    lock_path = proj_dir / ".quality" / "contract_tests.lock.json"
    if not lock_path.is_file():
        return [
            "Missing Red-phase TDD lock (.quality/contract_tests.lock.json); "
            "run 'quality_gate.py record-red-phase' first"
        ]
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Corrupt contract_tests.lock.json: {exc}"]

    if lock.get("red_phase_failed") is not True:
        errors.append("Red-phase lock does not confirm failing tests prior to build")
    if not lock.get("files"):
        errors.append("Red-phase lock records zero test files")

    matrix_path = proj_dir / "TEST_MATRIX.md"
    if matrix_path.is_file():
        tc_categories, _ = _read_matrix_rows(matrix_path.read_text(encoding="utf-8"))
        locked_tcs = set(lock.get("tc_ids", []))
        unlocked = [tc for tc in sorted(tc_categories) if tc not in locked_tcs]
        if unlocked:
            errors.append(
                f"TEST_MATRIX IDs added after Red-phase lock without re-recording Red phase: {', '.join(unlocked)}"
            )
    return errors


def check_tdd(proj_dir: Path, run_suite: bool = True) -> list[str]:
    """Enforce Layer 3: Contract + Red-phase + Anti-weakening + Property/Oracle tests + Green suite."""
    errors = check_contract(proj_dir)
    errors.extend(check_red_phase(proj_dir))
    lock_path = proj_dir / ".quality" / "contract_tests.lock.json"
    tests_dir = proj_dir / "tests"
    test_files = _collect_test_files(tests_dir)
    combined = _all_test_text(tests_dir)

    if lock_path.is_file():
        try:
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            lock = {}
        amendment_path = proj_dir / "TEST_AMENDMENT_LOG.md"
        amendment_text = (
            amendment_path.read_text(encoding="utf-8", errors="replace")
            if amendment_path.is_file()
            else ""
        )

        for tc in lock.get("tc_ids", []):
            if tc not in combined:
                errors.append(f"Anti-weakening guard: locked {tc} removed from tests/")

        for rel, meta in (lock.get("files") or {}).items():
            tf = proj_dir / rel
            if not tf.is_file():
                errors.append(f"Anti-weakening guard: locked test file deleted: {rel}")
                continue
            cur_hash = _sha256_file(tf)
            if cur_hash != meta.get("sha256"):
                cur_asserts = _count_asserts(tf)
                locked_asserts = int(meta.get("asserts", 0))
                if cur_asserts < locked_asserts:
                    errors.append(
                        f"Anti-weakening guard: {rel} reduced assertions from {locked_asserts} to {cur_asserts}"
                    )
                if not amendment_text.strip() or (
                    rel not in amendment_text and tf.name not in amendment_text
                ):
                    errors.append(
                        f"Anti-weakening guard: {rel} modified since Red phase without entry in TEST_AMENDMENT_LOG.md"
                    )

    # Property / fuzz test requirement
    has_property_test = any("propert" in tf.name.lower() for tf in test_files) or any(
        marker in combined for marker in ("PROPERTY_TEST_CASES", "random.Random(", "hypothesis")
    )
    if not has_property_test:
        errors.append(
            "Missing randomized property/fuzz test (add tests/test_properties.py or seeded random.Random loop)"
        )

    # Oracle fixture directory requirement
    fixtures_dir = tests_dir / "fixtures"
    real_fixtures = (
        [
            p
            for p in fixtures_dir.rglob("*")
            if p.is_file() and p.name not in (".gitkeep", ".DS_Store") and p.stat().st_size > 0
        ]
        if fixtures_dir.is_dir()
        else []
    )
    if not real_fixtures:
        errors.append("Missing real oracle sample fixture(s) inside tests/fixtures/")

    if run_suite:
        all_passed, _passed, failures = _run_test_suite(proj_dir)
        if not all_passed:
            errors.extend(failures)

    return errors


def check_audit(proj_dir: Path) -> list[str]:
    """Enforce Layer 4: Independent Adversarial QA + REG-xxx regressions."""
    errors: list[str] = []
    audit_path = proj_dir / "ADVERSARIAL_AUDIT.md"
    if not audit_path.is_file():
        return ["Missing required ADVERSARIAL_AUDIT.md"]

    text = strip_html_comments(audit_path.read_text(encoding="utf-8"))
    placeholders = _find_placeholders(text)
    if placeholders:
        errors.append(f"Unreplaced placeholders in ADVERSARIAL_AUDIT.md: {', '.join(placeholders)}")

    if not re.search(r"Reviewer Role.*Adversarial Auditor", text, re.IGNORECASE):
        errors.append("ADVERSARIAL_AUDIT.md must specify an independent Adversarial Auditor Reviewer Role")

    tests_text = _all_test_text(proj_dir / "tests")
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not re.match(r"^F-\d{3}$", cells[0]):
            continue
        sev = cells[1].lower()
        status = cells[3].lower()
        reg_cell = cells[4]
        if sev in {"critical", "high"} and status not in {"fixed", "resolved", "closed"}:
            errors.append(f"Open {cells[1]} finding in ADVERSARIAL_AUDIT.md: {cells[0]} ({cells[3]})")
        for reg_id in REG_ID_RE.findall(reg_cell):
            if reg_id not in tests_text:
                errors.append(
                    f"Regression test {reg_id} cited in ADVERSARIAL_AUDIT.md is missing from tests/"
                )

    if "PASS (0 Critical / 0 High open)" not in text:
        errors.append("ADVERSARIAL_AUDIT.md verdict must be 'PASS (0 Critical / 0 High open)'")

    return errors


def check_pilot(proj_dir: Path) -> list[str]:
    """Enforce Layer 5: Real Practitioner Shadow Runs before COMPLETED."""
    errors: list[str] = []
    pilot_path = proj_dir / "PILOT_SHADOW_LOG.md"
    if not pilot_path.is_file():
        return ["Missing required PILOT_SHADOW_LOG.md"]

    text = strip_html_comments(pilot_path.read_text(encoding="utf-8"))
    placeholders = _find_placeholders(text)
    if placeholders:
        errors.append(f"Unreplaced placeholders in PILOT_SHADOW_LOG.md: {', '.join(placeholders)}")

    tests_text = _all_test_text(proj_dir / "tests")
    pass_runs = 0
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and re.match(r"^PILOT-\d{2}$", cells[0]):
            if cells[3].upper() == "PASS":
                pass_runs += 1
            disc = cells[4].strip()
            reg_cell = cells[5].strip()
            if disc and disc.lower() not in {"none", "n/a", "0", "-"}:
                regs = REG_ID_RE.findall(reg_cell)
                if not regs:
                    errors.append(
                        f"{cells[0]} logged a discrepancy ('{disc}') without a REG-xxx regression ID"
                    )
                for reg_id in regs:
                    if reg_id not in tests_text:
                        errors.append(f"{cells[0]} references {reg_id} missing from tests/")

    if pass_runs < 2:
        errors.append(f"PILOT_SHADOW_LOG.md requires >=2 PASS shadow runs (found {pass_runs})")

    if not re.search(r"Pilot Sign-Off\**:\s*`?APPROVED`?", text):
        errors.append("PILOT_SHADOW_LOG.md missing 'Pilot Sign-Off: APPROVED'")

    return errors


def check_kaizen(
    slug: str,
    state_path: Path = DEFAULT_STATE_PATH,
    kaizen_path: Path = DEFAULT_KAIZEN_PATH,
) -> list[str]:
    """Verify kaizen.json records continuous process learning for this project/cycle."""
    if not kaizen_path.is_file():
        return [f"Missing {kaizen_path}"]
    try:
        data = json.loads(kaizen_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON in {kaizen_path}: {exc}"]

    entries = data.get("kaizen_log") if isinstance(data, dict) else data
    if not isinstance(entries, list) or not entries:
        return [f"Empty kaizen_log in {kaizen_path}"]

    selected_date = ""
    if state_path.is_file():
        try:
            st = json.loads(state_path.read_text(encoding="utf-8"))
            selected_at = str((st.get("projects") or {}).get(slug, {}).get("selected_at") or "")
            selected_date = selected_at[:10]
        except Exception:
            pass

    for entry in entries:
        blob = json.dumps(entry).lower()
        if slug.lower() in blob:
            return []
        if selected_date and str(entry.get("date") or "") >= selected_date:
            return []

    return [
        f"pipeline/kaizen.json has no entry referencing '{slug}' or dated >= '{selected_date or 'cycle start'}'"
    ]


def check_outreach(proj_dir: Path) -> list[str]:
    """Opt-in deterministic verification for direct B2B outreach target sheets."""
    launch_dir = proj_dir / "launch"
    target_files = (
        sorted(
            {
                *launch_dir.glob("*TARGETS*.md"),
                *launch_dir.glob("*OUTREACH*.md"),
            }
        )
        if launch_dir.is_dir()
        else []
    )
    if not target_files:
        return [f"Missing outreach target sheet (*TARGETS*.md or *OUTREACH*.md) in {launch_dir}"]

    errors: list[str] = []
    total_mailto = 0
    for target_file in target_files:
        rel = str(target_file.relative_to(proj_dir))
        text = strip_html_comments(target_file.read_text(encoding="utf-8"))
        placeholders = _find_placeholders(text)
        if placeholders:
            errors.append(f"Unreplaced placeholders in {rel}: {', '.join(placeholders)}")

        for uri in MAILTO_URI_RE.findall(text):
            total_mailto += 1
            parsed = urlparse(uri)
            recip = unquote(parsed.path).strip() or f"entry-{total_mailto}"
            qs = parse_qs(parsed.query)
            subject = qs.get("subject", [""])[0].strip()
            body = qs.get("body", [""])[0].strip()

            if not subject or not body:
                errors.append(f"{rel} ({recip}): mailto link missing subject or body")
                continue

            words = len(body.split())
            if words > 95:
                errors.append(f"{rel} ({recip}): Email #1 exceeds 95-word cap ({words} words)")

            combined = f"{subject}\n{body}"
            if "—" in combined:
                errors.append(f"{rel} ({recip}): contains em-dash '—'")

            lower = combined.lower()
            for phrase in OUTREACH_BANNED_PHRASES:
                if phrase in lower:
                    errors.append(f"{rel} ({recip}): contains banned outreach phrase '{phrase}'")

            body_lower = body.lower()
            if "doorsturen naar" in body_lower or "forward the question" in body_lower:
                non_empty_lines = [ln for ln in body.splitlines() if ln.strip()]
                for ln in non_empty_lines[1:]:
                    if GREETING_LINE_RE.match(ln):
                        errors.append(
                            f"{rel} ({recip}): double greeting '{ln.strip()}' after catch-all forwarding opener"
                        )
                        break

            if ("275/3" in lower or "belspo" in lower) and "274.20" in lower:
                errors.append(
                    f"{rel} ({recip}): statutory error 274.20 referenced for employee Art. 275/3 (use 274.10)"
                )

    if total_mailto == 0:
        errors.append("No mailto: links found in outreach target sheet(s)")

    return errors


def check_all(
    proj_dir: Path,
    up_to: str = "pilot",
    state_path: Path = DEFAULT_STATE_PATH,
    kaizen_path: Path = DEFAULT_KAIZEN_PATH,
) -> tuple[bool, list[str]]:
    slug = proj_dir.name
    order = ["contract", "tdd", "audit", "pilot"]
    if up_to not in order:
        raise ValueError(f"Unknown --up-to stage '{up_to}'")
    limit_idx = order.index(up_to)

    results: list[str] = []
    all_ok = True

    steps: list[tuple[str, list[str]]] = [("contract", check_contract(proj_dir))]
    if limit_idx >= 1:
        steps.append(("tdd", check_tdd(proj_dir)))
    if limit_idx >= 2:
        steps.append(("audit", check_audit(proj_dir)))
    if limit_idx >= 3:
        steps.append(("pilot", check_pilot(proj_dir)))
        steps.append(("kaizen", check_kaizen(slug, state_path=state_path, kaizen_path=kaizen_path)))

    for name, errs in steps:
        if errs:
            all_ok = False
            results.append(f"FAIL [{name}]: " + "; ".join(errs))
        else:
            results.append(f"PASS [{name}]")
    return all_ok, results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Enforce 5-Layer Deep-Vertical Quality Gates.")
    parser.add_argument("--projects-dir", default=str(DEFAULT_PROJECTS_DIR))
    parser.add_argument("--state-file", default=str(DEFAULT_STATE_PATH))
    parser.add_argument("--kaizen-file", default=str(DEFAULT_KAIZEN_PATH))
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name in (
        "check-discovery",
        "check-contract",
        "record-red-phase",
        "check-red-phase",
        "check-tdd",
        "check-audit",
        "check-pilot",
        "check-kaizen",
        "check-outreach",
    ):
        p = sub.add_parser(cmd_name)
        p.add_argument("--slug", required=True)

    p_all = sub.add_parser("check-all")
    p_all.add_argument("--slug", required=True)
    p_all.add_argument("--up-to", default="pilot", choices=("contract", "tdd", "audit", "pilot"))
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    projects_dir = Path(args.projects_dir)
    proj_dir = projects_dir / args.slug
    state_path = Path(args.state_file)
    kaizen_path = Path(args.kaizen_file)

    cmd = args.command
    if cmd == "check-discovery":
        errs = check_discovery(args.slug, state_path=state_path)
    elif cmd == "check-contract":
        errs = check_contract(proj_dir)
    elif cmd == "record-red-phase":
        ok, errs = record_red_phase(proj_dir)
        if ok:
            print(f"PASS [record-red-phase]: Locked failing contract tests for '{args.slug}'.")
            return 0
    elif cmd == "check-red-phase":
        errs = check_red_phase(proj_dir)
    elif cmd == "check-tdd":
        errs = check_tdd(proj_dir)
    elif cmd == "check-audit":
        errs = check_audit(proj_dir)
    elif cmd == "check-pilot":
        errs = check_pilot(proj_dir)
    elif cmd == "check-kaizen":
        errs = check_kaizen(args.slug, state_path=state_path, kaizen_path=kaizen_path)
    elif cmd == "check-outreach":
        errs = check_outreach(proj_dir)
    elif cmd == "check-all":
        ok, lines = check_all(proj_dir, up_to=args.up_to, state_path=state_path, kaizen_path=kaizen_path)
        for ln in lines:
            print(ln, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    else:
        parser.error(f"Unsupported command {cmd}")
        return 2

    if errs:
        for e in errs:
            print(f"FAIL [{cmd}]: {e}", file=sys.stderr)
        return 1
    print(f"PASS [{cmd}]: {args.slug}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
