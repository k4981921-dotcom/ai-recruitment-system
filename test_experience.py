"""
Unit tests for extract_experience_years + Candidate Experience Table
Run with: python -W ignore test_experience.py
"""
import sys
import os
import logging
logging.disable(logging.CRITICAL)  # Suppress all warnings

sys.path.insert(0, 'D:/ai-recruitment-system')

from web.utils import extract_experience_years, extract_candidate_name, extract_text_from_path

# ── Unit Tests ───────────────────────────────────────────────────────────────
tests = [
    ("Explicit: '5 years of experience'",         "I have 5 years of experience in networking.",             5, 5),
    ("Explicit: '3+ years experience'",           "3+ years experience in Python development.",              3, 3),
    ("Explicit: '7 yrs of experience'",           "7 yrs of experience in software engineering.",            7, 7),
    ("Date range: '2019 - 2023'",                 "Software Engineer, ABC Corp 2019 - 2023",                 4, 4),
    ("Date range: '2020 - present'",              "Network Engineer 2020 - present",                         4, 7),
    ("Date range with en-dash: '2018 - 2022'",    "Developer 2018 - 2022",                                   4, 4),
    ("Month-Year: 'Jan 2020 - Mar 2023'",         "Jan 2020 - Mar 2023 Senior Developer",                    3, 3),
    ("Month-Year: 'March 2019 - Present'",        "March 2019 - Present Network Engineer",                   5, 7),
    ("Space-separated: '13 NOV 2024 CURRENT'",    "ASSISTANT   13 NOV 2024   CURRENT",                       0, 2),
    ("Space-separated: '28 MAR 2023 30 JUN 2024'","COMPUTER OPERATOR   28 MAR 2023   30 JUN 2024",           1, 1),
    ("Underscore: '10_Oct_2023 --Current'",       "IT Officer Edenrobe /10_Oct_2023 --Current",              1, 3),
    ("Fresh graduate signal",                     "Fresh graduate seeking entry level position.",             0, 0),
    ("No experience signal",                      "No work experience, recent graduate 2024.",                0, 0),
    ("No dates at all",                           "John Smith, Software Developer. Skills: Python, Java.",    0, 0),
    ("Multiple jobs - should return max",         "Job1: 2015 - 2018. Job2: 2019 - 2023.",                   3, 4),
]

passed = 0
failed = 0

print("=" * 65)
print("  UNIT TESTS: extract_experience_years")
print("=" * 65)
print(f"{'Status':<10} {'Test Case':<45} {'Got':>5}")
print("-" * 65)

for desc, text, exp_min, exp_max in tests:
    result = extract_experience_years(text)
    ok = exp_min <= result <= exp_max
    status = "✅ PASS" if ok else "❌ FAIL"
    passed += ok
    failed += not ok
    print(f"{status:<10} {desc:<45} {result:>5.0f}")
    if not ok:
        print(f"{'':>10} Expected: {exp_min}-{exp_max} yrs")

print("-" * 65)
print(f"  Results: {passed} passed, {failed} failed out of {len(tests)} tests")
print("=" * 65)


# ── Candidate Experience Table ───────────────────────────────────────────────
CV_FOLDER = "D:/cvs/cvs"

if os.path.exists(CV_FOLDER):
    print()
    print("=" * 70)
    print("  CANDIDATE EXPERIENCE TABLE")
    print("=" * 70)
    print(f"{'#':<4} {'Candidate Name':<35} {'File':<25} {'Exp':>8}")
    print("-" * 70)

    candidates = []
    files = [
        f for f in os.listdir(CV_FOLDER)
        if f.endswith(('.pdf', '.docx'))
        and not f.startswith('~$')  # Skip temp files
    ]

    for fname in sorted(files):
        fpath = os.path.join(CV_FOLDER, fname)
        try:
            text  = extract_text_from_path(fpath)
            name  = extract_candidate_name(text, fname)
            years = extract_experience_years(text)
            # Clean up bad name extractions
            bad_signals = ["summary", "street", "objective", "experience", "education", "profile"]
            if any(b in name.lower() for b in bad_signals) or len(name) < 3:
                # Fall back to filename
                name = os.path.splitext(fname)[0].replace('_', ' ').replace('-', ' ').title()
            candidates.append((name, fname, years))
        except Exception:
            name = os.path.splitext(fname)[0][:34]
            candidates.append((name, fname, 0.0))

    # Sort by experience descending
    candidates.sort(key=lambda x: x[2], reverse=True)

    for i, (name, fname, years) in enumerate(candidates, 1):
        short_file = fname[:24]
        short_name = name[:34]
        exp_str    = f"{years:.0f} yrs" if years > 0 else "Fresh/N/A"
        print(f"{i:<4} {short_name:<35} {short_file:<25} {exp_str:>8}")

    print("-" * 70)
    total        = len(candidates)
    experienced  = sum(1 for _, _, y in candidates if y >= 3)
    mid          = sum(1 for _, _, y in candidates if 1 <= y < 3)
    fresh        = sum(1 for _, _, y in candidates if y == 0)
    avg_exp      = sum(y for _, _, y in candidates) / total if total else 0

    print(f"  Total candidates : {total}")
    print(f"  3+ years exp     : {experienced}")
    print(f"  1-2 years exp    : {mid}")
    print(f"  Fresh/No data    : {fresh}")
    print(f"  Average exp      : {avg_exp:.1f} years")
    print("=" * 70)
else:
    print(f"\nCV folder not found: {CV_FOLDER}")