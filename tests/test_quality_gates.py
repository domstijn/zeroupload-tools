#!/usr/bin/env python3
"""End-to-end verification suite for the 5-Layer Quality Protocol & enforcement gates."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"


def run_script(script_name: str, args: list[str], expect_ok: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / script_name), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    if expect_ok and proc.returncode != 0:
        raise AssertionError(
            f"Expected {script_name} {' '.join(args)} to pass, got {proc.returncode}:\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    if not expect_ok and proc.returncode == 0:
        raise AssertionError(
            f"Expected {script_name} {' '.join(args)} to FAIL, but it passed:\nSTDOUT:\n{proc.stdout}"
        )
    return proc


def test_full_5_layer_enforcement() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        projects_dir = root / "projects"
        projects_dir.mkdir()
        state_file = root / "state.json"
        kaizen_file = root / "kaizen.json"

        state_file.write_text(
            json.dumps(
                {
                    "current_stage": "STAGE_1_DISCOVERY",
                    "mode": "lean_gatekeeper",
                    "active_project": None,
                    "gates": {
                        "gate_1_idea_and_spec_approved": False,
                        "gate_2_launch_approved": False,
                    },
                    "opportunities": [],
                    "projects": {},
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        kaizen_file.write_text(json.dumps({"kaizen_log": []}, indent=2), encoding="utf-8")

        # 1. Layer 1 kill switches: stateless-converter and missing marketplace/oracle MUST return NO-GO
        bad_conv = run_script(
            "score_opportunity.py",
            [
                "--id", "bad-conv", "--title", "Bad Converter", "--ecosystem", "saas-addon",
                "--target-software", "Stripe", "--workflow-type", "stateless-converter",
                "--marketplace-audit", "Checked marketplace.stripe.com: empty",
                "--oracle-source", "https://docs.stripe.com/api",
                "--pain-severity", "9", "--willingness-to-pay", "9",
                "--existing-alternative-saturation", "9", "--diy-resistance", "9",
                "--solution-effectiveness", "9", "--build-speed", "9",
                "--distribution-clarity", "9", "--platform-safety", "9",
                "--save", "--state-file", str(state_file), "--format", "json",
            ],
        )
        assert "NO-GO" in json.loads(bad_conv.stdout)["verdict"]

        no_audit = run_script(
            "score_opportunity.py",
            [
                "--id", "no-audit", "--title", "No Marketplace Audit", "--ecosystem", "saas-addon",
                "--target-software", "Exact Online", "--workflow-type", "recurring-workflow",
                "--oracle-source", "https://start.exactonline.nl/docs",
                "--pain-severity", "9", "--willingness-to-pay", "9",
                "--existing-alternative-saturation", "9", "--diy-resistance", "9",
                "--solution-effectiveness", "9", "--build-speed", "9",
                "--distribution-clarity", "9", "--platform-safety", "9",
                "--save", "--state-file", str(state_file), "--format", "json",
            ],
        )
        assert "NO-GO" in json.loads(no_audit.stdout)["verdict"]

        # select-idea MUST reject NO-GO
        run_script(
            "pipeline_ctl.py",
            ["--state-file", str(state_file), "select-idea", "--id", "bad-conv"],
            expect_ok=False,
        )

        # Valid Layer 1 candidate -> GO
        slug = "be-syndic-split-engine"
        good_out = run_script(
            "score_opportunity.py",
            [
                "--id", slug, "--title", "SyndicSplit: Belgian Co-Ownership Quota Engine",
                "--ecosystem", "saas-addon", "--target-software", "Exact Online BE",
                "--workflow-type", "recurring-workflow",
                "--pain", "Belgian syndics reconcile quota allocations manually per building.",
                "--solution", "Deterministic integer-cent millieme allocation engine + API sync.",
                "--existing-alternatives", "Legacy desktop syndic ERPs lack automated Exact API splits.",
                "--free-escape-hatch", "Excel breaks integer-cent remainder distribution on milliemes.",
                "--marketplace-audit", "Checked apps.exactonline.com/be: zero millieme remainder splitters.",
                "--oracle-source", "https://start.exactonline.nl/docs + practitioner fixture",
                "--validation-plan", "10 Belgian syndic offices contacted; >=3 shadow pilots committed.",
                "--buyer-persona", "b2b-operator",
                "--pain-severity", "9", "--willingness-to-pay", "9",
                "--existing-alternative-saturation", "9", "--diy-resistance", "9",
                "--solution-effectiveness", "9", "--build-speed", "8",
                "--distribution-clarity", "8", "--platform-safety", "9",
                "--save", "--state-file", str(state_file), "--format", "json",
            ],
        )
        assert json.loads(good_out.stdout)["verdict"] == "GO"

        # 2. Select idea & scaffold v2 workspace
        run_script("pipeline_ctl.py", ["--state-file", str(state_file), "select-idea", "--id", slug])
        run_script(
            "scaffold_project.py",
            [
                "--slug", slug, "--title", "SyndicSplit",
                "--ecosystem", "saas-addon", "--provider", "polar",
                "--host-software", "Exact Online BE",
                "--projects-dir", str(projects_dir),
            ],
        )
        proj_dir = projects_dir / slug

        # STAGE_3_BUILD must be BLOCKED immediately (placeholders + [UNVERIFIED + no Red lock)
        run_script(
            "pipeline_ctl.py",
            [
                "--state-file", str(state_file),
                "--projects-dir", str(projects_dir),
                "--kaizen-file", str(kaizen_file),
                "set-stage", "--stage", "STAGE_3_BUILD",
            ],
            expect_ok=False,
        )

        # --force-legacy MUST be rejected when DOMAIN_CONTRACT.md exists
        run_script(
            "pipeline_ctl.py",
            [
                "--state-file", str(state_file),
                "--projects-dir", str(projects_dir),
                "--kaizen-file", str(kaizen_file),
                "set-stage", "--stage", "STAGE_3_BUILD", "--force-legacy",
            ],
            expect_ok=False,
        )

        # Fill SPEC, LAUNCH_KIT, landing.html, DOMAIN_CONTRACT (with leftover [UNVERIFIED first!)
        (proj_dir / "SPEC.md").write_text(
            "# Spec: SyndicSplit\nReal spec grounded in https://start.exactonline.nl/docs\n",
            encoding="utf-8",
        )
        (proj_dir / "launch" / "landing.html").write_text(
            "<html><body><h1>SyndicSplit</h1><p>Flat fee €39/mo</p></body></html>\n",
            encoding="utf-8",
        )
        (proj_dir / "launch" / "LAUNCH_KIT.md").write_text(
            "# Launch Kit: SyndicSplit\nReady for Polar checkout.\n",
            encoding="utf-8",
        )

        contract_with_unverified = """# Domain Contract: SyndicSplit
## Primary Sources & Domain Oracles
1. Official API docs: https://start.exactonline.nl/docs
2. Practitioner fixture: tests/fixtures/sample_building.json

## State Machine & Flows
| Flow | Trigger | Next | Idempotency |
| :--- | :--- | :--- | :--- |
| Allocate | Invoice | Posted | SHA256 invoice_id |

## Mathematical & Structural Invariants
1. Exact integer cents, largest-remainder tie-break on smallest unit ID.
2. Conservation law: sum(unit_shares) == total_cents always.

## Failure Modes & Honest Errors
| Condition | Behavior | Test |
| :--- | :--- | :--- |
| Zero millieme sum | Explicit ValueError mentioning millieme sum | TC-003 |

## Open Unverified Items
- [UNVERIFIED — NEEDS ORACLE]: Still guessing rounding rule!
"""
        (proj_dir / "DOMAIN_CONTRACT.md").write_text(contract_with_unverified, encoding="utf-8")
        (proj_dir / "TEST_MATRIX.md").write_text(
            """# Test Matrix: SyndicSplit
| Test ID | Category | Scenario | Oracle | Expected |
| :--- | :--- | :--- | :--- | :--- |
| `TC-001` | `happy-path` | Allocate 10000 cents across 300/700 | `tests/fixtures/sample_building.json` | `[3000, 7000]` |
| `TC-002` | `boundary-math` | Remainder split conservation | Largest remainder | Sum equals total |
| `TC-003` | `malformed-input` | Zero total milliemes raises ValueError | Spec | Explicit error |
| `TC-004` | `state-recovery` | Retry with same key is idempotent | Spec | Same hash |
| `TC-005` | `security-injection` | Formula prefix sanitized | OWASP | Prefixed quote |
| `TC-006` | `oracle-parity` | Exact parity with fixture total | `tests/fixtures/sample_building.json` | 100% match |
""",
            encoding="utf-8",
        )

        # Contract with [UNVERIFIED] must FAIL check-contract!
        run_script(
            "quality_gate.py",
            ["--projects-dir", str(projects_dir), "check-contract", "--slug", slug],
            expect_ok=False,
        )

        # Resolve [UNVERIFIED] -> check-contract MUST PASS!
        clean_contract = contract_with_unverified.replace(
            "- [UNVERIFIED — NEEDS ORACLE]: Still guessing rounding rule!",
            "- None (all rules verified against https://start.exactonline.nl/docs).",
        )
        (proj_dir / "DOMAIN_CONTRACT.md").write_text(clean_contract, encoding="utf-8")
        run_script("quality_gate.py", ["--projects-dir", str(projects_dir), "check-contract", "--slug", slug])

        # Write real fixture + contract tests BEFORE implementation (Red phase)
        (proj_dir / "tests" / "fixtures" / "sample_building.json").write_text(
            json.dumps({"total_cents": 10000, "milliemes": [300, 700], "expected": [3000, 7000]}),
            encoding="utf-8",
        )
        contract_test_code = '''import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from addon import allocate_cents, sanitize_cell

TC_IDS = ["TC-001", "TC-002", "TC-003", "TC-004", "TC-005", "TC-006"]

def test_contract():
    fx = json.loads((Path(__file__).resolve().parent / "fixtures" / "sample_building.json").read_text())
    assert allocate_cents(fx["total_cents"], fx["milliemes"]) == fx["expected"]  # TC-001 TC-006
    split = allocate_cents(100, [1, 1, 1])
    assert sum(split) == 100 and split == [34, 33, 33]  # TC-002
    try:
        allocate_cents(100, [0, 0])
        raise AssertionError("Expected ValueError on zero milliemes")
    except ValueError as exc:
        assert "millieme" in str(exc).lower()  # TC-003
    assert allocate_cents(100, [1, 1]) == allocate_cents(100, [1, 1])  # TC-004
    assert sanitize_cell("=SUM(A1:A2)").startswith("'")  # TC-005

if __name__ == "__main__":
    test_contract()
    print("OK: contract passed")
'''
        prop_test_code = '''import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from addon import allocate_cents

PROPERTY_TEST_CASES = 100

def test_properties():
    rng = random.Random(42)
    for _ in range(PROPERTY_TEST_CASES):
        total = rng.randint(0, 500000)
        weights = [rng.randint(1, 500) for _ in range(rng.randint(2, 12))]
        res = allocate_cents(total, weights)
        assert sum(res) == total
        assert all(v >= 0 for v in res)

if __name__ == "__main__":
    test_properties()
    print("OK: properties passed")
'''
        (proj_dir / "tests" / "test_contract.py").write_text(contract_test_code, encoding="utf-8")
        (proj_dir / "tests" / "test_properties.py").write_text(prop_test_code, encoding="utf-8")

        # Put stub NotImplementedError in src/addon.py so Red phase legitimately fails!
        (proj_dir / "src" / "addon.py").write_text(
            "from license_client import require_pro_feature\n"
            "def handle_event(payload: dict) -> dict:\n"
            "    return {'status': 'ok', 'items': len(payload.get('items', []))}\n"
            "def check_pro_gate() -> dict:\n"
            "    return require_pro_feature('batch_sync', app_slug='__nonexistent__')\n"
            "def allocate_cents(total_cents: int, weights: list[int]) -> list[int]:\n"
            "    raise NotImplementedError('Red phase stub')\n"
            "def sanitize_cell(val: str) -> str:\n"
            "    raise NotImplementedError('Red phase stub')\n",
            encoding="utf-8",
        )
        run_script("quality_gate.py", ["--projects-dir", str(projects_dir), "record-red-phase", "--slug", slug])

        # Also prove record-red-phase REJECTS already-passing tests in a clean check
        (proj_dir / "src" / "addon.py").write_text(
            "from license_client import require_pro_feature\n"
            "def handle_event(payload: dict) -> dict:\n"
            "    return {'status': 'ok', 'items': len(payload.get('items', []))}\n"
            "def check_pro_gate() -> dict:\n"
            "    return require_pro_feature('batch_sync', app_slug='__nonexistent__')\n"
            "def allocate_cents(total_cents: int, weights: list[int]) -> list[int]:\n"
            "    wsum = sum(weights)\n"
            "    if wsum <= 0: raise ValueError('Total millieme weight must be > 0')\n"
            "    raw = [(total_cents * w, i) for i, w in enumerate(weights)]\n"
            "    base = [num // wsum for num, _ in raw]\n"
            "    rem = total_cents - sum(base)\n"
            "    order = sorted(range(len(weights)), key=lambda i: (-(raw[i][0] % wsum), i))\n"
            "    for idx in order[:rem]: base[idx] += 1\n"
            "    return base\n"
            "def sanitize_cell(val: str) -> str:\n"
            "    return \"'\" + val if val.startswith(('=', '+', '-', '@')) else val\n",
            encoding="utf-8",
        )
        # Keep existing red lock intact; verify entering STAGE_3_BUILD now SUCCEEDS
        run_script(
            "pipeline_ctl.py",
            [
                "--state-file", str(state_file),
                "--projects-dir", str(projects_dir),
                "--kaizen-file", str(kaizen_file),
                "set-stage", "--stage", "STAGE_3_BUILD",
            ],
        )

        # Verify record-red-phase refuses when tests are already passing!
        lock_file = proj_dir / ".quality" / "contract_tests.lock.json"
        saved_lock = lock_file.read_text(encoding="utf-8")
        lock_file.unlink()
        run_script(
            "quality_gate.py",
            ["--projects-dir", str(projects_dir), "record-red-phase", "--slug", slug],
            expect_ok=False,
        )
        lock_file.write_text(saved_lock, encoding="utf-8")

        # Anti-weakening guard: modifying locked test without TEST_AMENDMENT_LOG.md MUST FAIL!
        (proj_dir / "tests" / "test_contract.py").write_text(
            contract_test_code + "\n# minor edit without amendment log\n",
            encoding="utf-8",
        )
        run_script(
            "quality_gate.py",
            ["--projects-dir", str(projects_dir), "check-tdd", "--slug", slug],
            expect_ok=False,
        )
        (proj_dir / "tests" / "test_contract.py").write_text(contract_test_code, encoding="utf-8")
        run_script("quality_gate.py", ["--projects-dir", str(projects_dir), "check-tdd", "--slug", slug])

        # 4. Layer 4 Adversarial Audit Gate: block OPEN High finding or missing REG-001
        run_script(
            "pipeline_ctl.py",
            [
                "--state-file", str(state_file),
                "--projects-dir", str(projects_dir),
                "--kaizen-file", str(kaizen_file),
                "set-stage", "--stage", "STAGE_4_LAUNCH",
            ],
            expect_ok=False,
        )
        (proj_dir / "ADVERSARIAL_AUDIT.md").write_text(
            """# Adversarial QA Audit: SyndicSplit
- **Reviewer Role**: Adversarial Auditor (Independent from Implementer)
- **Reviewer Session / Agent ID**: audit-subagent-01
- **Audit Timestamp**: 2026-12-14

## Live End-to-End Runtime Verification (Non-Mock)
- **Runtime / Browser Checks Run**: Ran CLI & API handler against tests/fixtures/sample_building.json
- **Console / Network Errors Observed**: None
- **Adversarial Edge Cases Tested**: Zero weights, odd remainders, formula injection

## Findings & Mandatory Regressions
| Finding ID | Severity | Description | Status | Regression Test ID |
| :--- | :--- | :--- | :---: | :--- |
| `F-001` | `High` | Rounding tie-break verified on equal remainders | `FIXED` | `REG-001` |

## Verdict
- **Status**: `PASS (0 Critical / 0 High open)`
""",
            encoding="utf-8",
        )
        # REG-001 not yet in tests/ -> check-audit MUST fail!
        run_script(
            "quality_gate.py",
            ["--projects-dir", str(projects_dir), "check-audit", "--slug", slug],
            expect_ok=False,
        )

        # Add tests/test_regressions.py with REG-001 & REG-002 -> STAGE_4_LAUNCH & ship_check MUST PASS!
        (proj_dir / "tests" / "test_regressions.py").write_text(
            """import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from addon import allocate_cents

def test_reg_001_and_002():
    assert allocate_cents(10, [1, 1, 1]) == [4, 3, 3]  # REG-001 REG-002

if __name__ == "__main__":
    test_reg_001_and_002()
    print("OK: regressions passed")
""",
            encoding="utf-8",
        )
        run_script(
            "pipeline_ctl.py",
            [
                "--state-file", str(state_file),
                "--projects-dir", str(projects_dir),
                "--kaizen-file", str(kaizen_file),
                "set-stage", "--stage", "STAGE_4_LAUNCH",
            ],
        )
        run_script("ship_check.py", ["--projects-dir", str(projects_dir), "--slug", slug, "--package"])

        # 5. Layer 5 Pilot Shadow & Kaizen Gate before COMPLETED
        run_script(
            "pipeline_ctl.py",
            [
                "--state-file", str(state_file),
                "--projects-dir", str(projects_dir),
                "--kaizen-file", str(kaizen_file),
                "set-stage", "--stage", "COMPLETED",
            ],
            expect_ok=False,
        )
        (proj_dir / "PILOT_SHADOW_LOG.md").write_text(
            """# Pilot Shadow Log: SyndicSplit
## 1. Pre-Build Buyer Validation
| # | Company | Channel | Pain Confirmed | Pilot Committed | Notes |
| :---: | :--- | :--- | :---: | :---: | :--- |
| 1 | Syndic A | Direct | Yes | Yes | Active |
| 2 | Syndic B | Direct | Yes | Yes | Active |
| 3 | Syndic C | Direct | Yes | Yes | Active |

## 2. Shadow / Dry-Run Execution Log
| Run ID | Pilot Profile | Date | Outcome | Discrepancies Found | Regression Test ID |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `PILOT-01` | Syndic A | 2026-12-14 | `PASS` | Equal-remainder order | `REG-002` |
| `PILOT-02` | Syndic B | 2026-12-14 | `PASS` | None | `N/A` |

## 3. Systemic Learnings & Kaizen Link
- **Kaizen Cycle ID**: `CYCLE-19`
- **Automated Rule Added**: Added tie-break check
- **Pilot Sign-Off**: APPROVED
""",
            encoding="utf-8",
        )
        # Missing kaizen entry in kaizen.json -> COMPLETED still blocked!
        run_script(
            "pipeline_ctl.py",
            [
                "--state-file", str(state_file),
                "--projects-dir", str(projects_dir),
                "--kaizen-file", str(kaizen_file),
                "set-stage", "--stage", "COMPLETED",
            ],
            expect_ok=False,
        )
        kaizen_file.write_text(
            json.dumps(
                {
                    "kaizen_log": [
                        {
                            "cycle": 19,
                            "date": "2026-12-14",
                            "friction_observed": f"{slug} tie-break check",
                            "upgrade_applied": "Added REG-002",
                            "expected_impact": "Zero remainder drift",
                        }
                    ]
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        run_script(
            "quality_gate.py",
            [
                "--projects-dir", str(projects_dir),
                "--state-file", str(state_file),
                "--kaizen-file", str(kaizen_file),
                "check-all", "--slug", slug, "--up-to", "pilot",
            ],
        )
        run_script(
            "pipeline_ctl.py",
            [
                "--state-file", str(state_file),
                "--projects-dir", str(projects_dir),
                "--kaizen-file", str(kaizen_file),
                "set-stage", "--stage", "COMPLETED",
            ],
        )

    print("PASS: All 5-Layer Quality Gate & Anti-Bypass tests passed!")


def test_optional_outreach_gate() -> None:
    def make_mailto(email: str, subject: str, body: str) -> str:
        return f"[Email](mailto:{email}?subject={quote(subject, safe='')}&body={quote(body, safe='')})"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        projects_dir = root / "projects"
        slug = "outreach-sample"
        proj_dir = projects_dir / slug
        launch_dir = proj_dir / "launch"
        launch_dir.mkdir(parents=True)

        # Missing target sheet must FAIL
        run_script(
            "quality_gate.py",
            ["--projects-dir", str(projects_dir), "check-outreach", "--slug", slug],
            expect_ok=False,
        )

        # Clean Round-5 NL + EN copy must PASS
        sheet = launch_dir / "PILOT_TARGETS.md"
        clean_nl_direct = make_mailto(
            "founder@example.be",
            "Vraag over BELSPO O&O-dossiers bij Voorbeeld",
            "Dag Brecht,\n\nIk ben softwareontwikkelaar en bekijk of het zinvol is om software te bouwen waarmee Belgische R&D-teams hun BELSPO-vrijstelling (art. 275/3) opvolgen.\n\nVerloopt die opvolging vlot, of kruipt daar intern nog veel werk in?",
        )
        clean_nl_catchall = make_mailto(
            "info@kantoor.be",
            "Vraag voor Agron of Fidan: art. 275/3",
            "Beste,\n\nZou u onderstaande korte vraag kunnen doorsturen naar Agron of Fidan?\n\nIk ben softwareontwikkelaar en bekijk of het zinvol is om software te bouwen waarmee kmo's hun art. 275/3-dossiers sluitend houden in aanvulling op het sociaal secretariaat.\n\nWaar loopt het bij klanten het vaakst mis tijdens een controle op art. 275/3?",
        )
        clean_en_cfo = make_mailto(
            "hey@deeptech.be",
            "Question for Derek: 275/3 audit files",
            "Hello,\n\nCould you please forward the question below to Derek?\n\nI'm a Belgian software developer looking into whether deep-tech R&D teams need dedicated software for 275/3 timesheets, BELSPO end dates, and diplomas.\n\nDoes your current setup already cover that, or is it still mostly manual?",
        )
        sheet.write_text(f"# Targets\n- {clean_nl_direct}\n- {clean_nl_catchall}\n- {clean_en_cfo}\n", encoding="utf-8")
        run_script("quality_gate.py", ["--projects-dir", str(projects_dir), "check-outreach", "--slug", slug])

        bad_cases = [
            make_mailto(
                "info@kantoor.be",
                "Vraag voor Sam",
                "Kan dit even door naar Sam?\n\nDag Sam,\n\nVraagje over art. 275/3.",
            ),
            make_mailto(
                "info@kantoor.be",
                "Vraag voor Sam",
                "Beste,\n\nZou u onderstaande korte vraag kunnen doorsturen naar Sam?\n\nDag Sam,\n\nVraagje over art. 275/3.",
            ),
            make_mailto(
                "founder@example.be",
                "Vraag over BELSPO",
                "Dag Brecht,\n\nKorte vraag — werkt dit vlot?",
            ),
            make_mailto(
                "founder@example.be",
                "Vraag over BELSPO",
                "Dag Brecht,\n\nWe geven 6 maanden Pro gratis als beta.",
            ),
            make_mailto(
                "founder@example.be",
                "Vraag over art. 275/3",
                "Dag Brecht,\n\nKlopt aangifte 274.20 voor BELSPO-onderzoekers?",
            ),
            make_mailto(
                "founder@example.be",
                "Overlong",
                " ".join(["woord"] * 100),
            ),
        ]
        for bad_entry in bad_cases:
            sheet.write_text(f"# Targets\n- {bad_entry}\n", encoding="utf-8")
            run_script(
                "quality_gate.py",
                ["--projects-dir", str(projects_dir), "check-outreach", "--slug", slug],
                expect_ok=False,
            )

    print("PASS: All optional direct outreach gate tests passed!")


def test_ship_check_forge_support() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        projects_dir = root / "projects"

        # Case A (PASS): Minimal zero-egress Forge app
        forge_slug = "forge-sample-app"
        forge_dir = projects_dir / forge_slug
        (forge_dir / "src" / "resolvers").mkdir(parents=True)
        (forge_dir / "src" / "frontend").mkdir(parents=True)
        (forge_dir / "launch").mkdir(parents=True)
        (forge_dir / "tests").mkdir(parents=True)

        clean_manifest = (
            "app:\n"
            "  id: ari:cloud:ecosystem::app/00000000-0000-0000-0000-000000000000\n"
            "  runtime:\n"
            "    name: nodejs24.x\n"
            "permissions:\n"
            "  scopes:\n"
            "    - storage:app\n"
            "modules:\n"
            "  function:\n"
            "    - key: main-fn\n"
            "      handler: resolvers/index.handler\n"
            "resources:\n"
            "  - key: main-ui\n"
            "    path: src/frontend/index.jsx\n"
        )
        (forge_dir / "manifest.yml").write_text(clean_manifest, encoding="utf-8")
        (forge_dir / "package.json").write_text(
            json.dumps({"name": "forge-sample", "version": "0.1.0", "type": "module", "dependencies": {"@forge/resolver": "^1.6.0"}}),
            encoding="utf-8",
        )
        (forge_dir / "SPEC.md").write_text("# Spec\nRuns on Atlassian zero-egress app.\n", encoding="utf-8")
        (forge_dir / "launch" / "landing.html").write_text("<html><body>Forge App</body></html>\n", encoding="utf-8")
        (forge_dir / "launch" / "LAUNCH_KIT.md").write_text("# Launch Kit\nReady.\n", encoding="utf-8")
        (forge_dir / "src" / "resolvers" / "index.mjs").write_text(
            "export const handler = async () => ({ ok: true });\n", encoding="utf-8"
        )
        (forge_dir / "src" / "frontend" / "index.jsx").write_text(
            "export default function App() { return null; }\n", encoding="utf-8"
        )
        (forge_dir / "tests" / "test_smoke.py").write_text("assert True\n", encoding="utf-8")

        run_script(
            "ship_check.py",
            ["--projects-dir", str(projects_dir), "--slug", forge_slug, "--package"],
        )
        zip_path = forge_dir / "dist" / f"{forge_slug}-v0.1.0.zip"
        assert zip_path.is_file()
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
        assert {"manifest.yml", "package.json", "src/resolvers/index.mjs", "src/frontend/index.jsx"} <= names
        assert not any(n.startswith("tests/") or "node_modules/" in n for n in names)

        # Case B (FAIL): external egress declared on zero-egress Runs on Atlassian app
        egress_manifest = clean_manifest.replace(
            "  scopes:\n    - storage:app\n",
            "  scopes:\n    - storage:app\n  external:\n    fetch:\n      backend:\n        - example.com\n",
        )
        (forge_dir / "manifest.yml").write_text(egress_manifest, encoding="utf-8")
        run_script(
            "ship_check.py",
            ["--projects-dir", str(projects_dir), "--slug", forge_slug],
            expect_ok=False,
        )

        # Case C (FAIL): package.json without manifest.yml and without engines.vscode still fails
        vscode_slug = "broken-vscode-app"
        vscode_dir = projects_dir / vscode_slug
        (vscode_dir / "src").mkdir(parents=True)
        (vscode_dir / "launch").mkdir(parents=True)
        (vscode_dir / "tests").mkdir(parents=True)
        (vscode_dir / "package.json").write_text(
            json.dumps({"name": "broken-ext", "version": "0.1.0"}), encoding="utf-8"
        )
        (vscode_dir / "SPEC.md").write_text("# Spec\n", encoding="utf-8")
        (vscode_dir / "launch" / "landing.html").write_text("<html></html>\n", encoding="utf-8")
        (vscode_dir / "launch" / "LAUNCH_KIT.md").write_text("# Kit\n", encoding="utf-8")
        (vscode_dir / "tests" / "test_smoke.py").write_text("assert True\n", encoding="utf-8")
        run_script(
            "ship_check.py",
            ["--projects-dir", str(projects_dir), "--slug", vscode_slug],
            expect_ok=False,
        )

        # Case D (FAIL): top-level licensing: instead of app.licensing must FAIL
        top_licensing_manifest = clean_manifest + "licensing:\n  enabled: true\n"
        (forge_dir / "manifest.yml").write_text(top_licensing_manifest, encoding="utf-8")
        run_script(
            "ship_check.py",
            ["--projects-dir", str(projects_dir), "--slug", forge_slug],
            expect_ok=False,
        )

    print("PASS: All ship_check Atlassian Forge packaging & zero-egress gate tests passed!")


if __name__ == "__main__":
    test_full_5_layer_enforcement()
    test_optional_outreach_gate()
    test_ship_check_forge_support()
