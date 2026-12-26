#!/usr/bin/env python3
"""Single-command CLI runner for the pashkite/blogger opaque-box E2E test suite.

Usage:
  python3 tests/e2e/run_e2e.py --tier 1|2|3|4|all
  python3 tests/e2e/run_e2e.py --list
  python3 tests/e2e/run_e2e.py --self-test --tier all
  python3 tests/e2e/run_e2e.py --target-dir /path/to/copy --tier 1
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
import traceback
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.e2e.harness import E2EHarness, REGISTRY, TestCase  # noqa: E402
from tests.e2e import mock_fixtures  # noqa: E402
from tests.e2e import test_tier1_features  # noqa: F401, E402
from tests.e2e import test_tier2_boundaries  # noqa: F401, E402
from tests.e2e import test_tier3_combinations  # noqa: F401, E402
from tests.e2e import test_tier4_journeys  # noqa: F401, E402
from tests.e2e import test_tier5_adversarial  # noqa: F401, E402
from tests.e2e import test_subway_skin  # noqa: F401, E402
from tests.e2e import test_seo_head  # noqa: F401, E402
from tests.e2e import test_fix3_regressions  # noqa: F401, E402


def _select_tests(tier_arg: str, filter_substr: str | None) -> list[TestCase]:
    if tier_arg == "all":
        selected = list(REGISTRY)
    else:
        tier_num = int(tier_arg)
        selected = [tc for tc in REGISTRY if tc.tier == tier_num]
    if filter_substr:
        q = filter_substr.lower()
        selected = [tc for tc in selected if q in tc.id.lower() or q in tc.name.lower() or q in tc.feature.lower()]
    return selected


def _print_list(tests: list[TestCase]) -> None:
    by_tier: dict[int, list[TestCase]] = defaultdict(list)
    for tc in tests:
        by_tier[tc.tier].append(tc)

    print(f"Registered E2E Tests: {len(tests)} total\n")
    for tier in sorted(by_tier):
        tlist = by_tier[tier]
        by_feat: dict[str, list[TestCase]] = defaultdict(list)
        for tc in tlist:
            by_feat[tc.feature].append(tc)
        print(f"=== Tier {tier} ({len(tlist)} tests) ===")
        for feat, flist in by_feat.items():
            print(f"  [{feat}] ({len(flist)} tests)")
            for tc in flist:
                mode = "browser" if tc.needs_browser else "static"
                print(f"    - {tc.id} ({mode}): {tc.name}")
        print()


def _run_suite(target_dir: Path, tests: list[TestCase], *, fail_fast: bool, verbose: bool) -> int:
    needs_browser = any(tc.needs_browser for tc in tests)
    harness = E2EHarness(target_dir, use_browser=needs_browser)

    missing = harness.validate_artifacts_exist()
    if missing:
        print(f"ERROR: Required target artifacts are missing under {target_dir}:", file=sys.stderr)
        for m in missing:
            print(f"  - {m}", file=sys.stderr)
        return 1

    tier_stats: dict[int, dict[str, int]] = defaultdict(lambda: {"passed": 0, "failed": 0, "errors": 0})
    total_passed = 0
    total_failed = 0
    total_errors = 0
    start_all = time.perf_counter()

    with harness:
        for tc in tests:
            t0 = time.perf_counter()
            try:
                tc.fn(harness)
                elapsed = time.perf_counter() - t0
                tier_stats[tc.tier]["passed"] += 1
                total_passed += 1
                print(f"[PASS] {tc.id} (Tier {tc.tier} / {tc.feature}): {tc.name} ({elapsed:.2f}s)")
            except AssertionError as exc:
                elapsed = time.perf_counter() - t0
                tier_stats[tc.tier]["failed"] += 1
                total_failed += 1
                print(f"[FAIL] {tc.id} (Tier {tc.tier} / {tc.feature}): {tc.name} ({elapsed:.2f}s)")
                print(f"       AssertionError: {exc}")
                if verbose:
                    traceback.print_exc()
                if fail_fast:
                    break
            except Exception as exc:  # noqa: BLE001
                elapsed = time.perf_counter() - t0
                tier_stats[tc.tier]["errors"] += 1
                total_errors += 1
                print(f"[ERROR] {tc.id} (Tier {tc.tier} / {tc.feature}): {tc.name} ({elapsed:.2f}s)")
                print(f"        {type(exc).__name__}: {exc}")
                if verbose:
                    traceback.print_exc()
                if fail_fast:
                    break

    total_elapsed = time.perf_counter() - start_all
    total_run = total_passed + total_failed + total_errors

    print("\n" + "=" * 72)
    print(f"E2E Summary (target: {target_dir})")
    print("-" * 72)
    print(f"{'Tier':<10} {'Passed':>8} {'Failed':>8} {'Errors':>8} {'Total':>8}")
    for tier in sorted(tier_stats):
        st = tier_stats[tier]
        tot = st["passed"] + st["failed"] + st["errors"]
        print(f"Tier {tier:<5} {st['passed']:>8} {st['failed']:>8} {st['errors']:>8} {tot:>8}")
    print("-" * 72)
    print(f"{'TOTAL':<10} {total_passed:>8} {total_failed:>8} {total_errors:>8} {total_run:>8}   ({total_elapsed:.2f}s)")
    print("=" * 72)

    if total_run == 0 or total_failed > 0 or total_errors > 0:
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Opaque-box E2E test runner for pashkite/blogger.")
    parser.add_argument(
        "--tier",
        choices=("1", "2", "3", "4", "5", "all"),
        default="all",
        help="Select test tier to run (default: all).",
    )
    parser.add_argument("--list", action="store_true", help="List all registered tests and exit 0.")
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run the suite against a temporary mock_fixtures target (mutually exclusive with --target-dir).",
    )
    parser.add_argument(
        "--target-dir",
        type=Path,
        default=None,
        help="Override target repository root (default: /home/antigravity/pashkite/blogger).",
    )
    parser.add_argument("--filter", type=str, default=None, help="Filter tests by substring on id/name/feature.")
    parser.add_argument("--fail-fast", action="store_true", help="Stop on first failure or error.")
    parser.add_argument("--verbose", action="store_true", help="Print full tracebacks on failure/error.")
    args = parser.parse_args(argv)

    if args.self_test and args.target_dir is not None:
        print("ERROR: --self-test and --target-dir are mutually exclusive.", file=sys.stderr)
        return 2

    tests = _select_tests(args.tier, args.filter)
    if args.list:
        _print_list(tests)
        return 0

    if not tests:
        print("ERROR: No tests matched the requested selection.", file=sys.stderr)
        return 1

    if args.self_test:
        with tempfile.TemporaryDirectory(prefix="pk_e2e_selftest_") as tmpdir:
            mock_root = mock_fixtures.create_mock_target(Path(tmpdir))
            return _run_suite(mock_root, tests, fail_fast=args.fail_fast, verbose=args.verbose)

    target_dir = args.target_dir if args.target_dir is not None else REPO_ROOT
    return _run_suite(target_dir, tests, fail_fast=args.fail_fast, verbose=args.verbose)


if __name__ == "__main__":
    raise SystemExit(main())
