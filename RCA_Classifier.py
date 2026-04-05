"""
RCA Category Classifier
========================
Reads RCA definitions from a .docx file and classifies
any issue description into the correct RCA category using
Groq API (free, unlimited, fast — Llama 3.3 70B).

Usage:
    python rca_classifier.py

Requirements:
    pip install python-docx groq python-dotenv
"""

import os
import re
import sys
import json

# ─── Load API key from .env ────────────────────────────────────
from config import GROQ_API_KEY

# ─── Try importing required packages ──────────────────────────
try:
    from docx import Document
except ImportError:
    print("[ERROR] Missing package: python-docx")
    print("        Run: pip install python-docx")
    sys.exit(1)

try:
    from groq import Groq
except ImportError:
    print("[ERROR] Missing package: groq")
    print("        Run: pip install groq")
    sys.exit(1)


# ══════════════════════════════════════════════════════════════
#  STEP 1 — Parse RCA definitions from the .docx file
# ══════════════════════════════════════════════════════════════

def extract_rca_definitions(docx_path: str) -> list[dict]:
    """
    Reads the RCA Word document and extracts all RCA entries
    from the table into a list of dicts:
      { "sr_no", "rca_category", "rca_field", "usage" }
    """
    doc = Document(docx_path)
    rca_entries = []

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]

            # Skip header rows
            if not cells or cells[0].lower() in ("", "sr. no.", "s r . > > > n o ."):
                continue
            # Skip rows where first cell isn't a number
            sr_text = cells[0].replace(">", "").replace("\n", "").strip()
            if not re.match(r"^\d+$", sr_text):
                continue

            sr_no       = sr_text
            rca_category = cells[1].replace(">", "").replace("\n", " ").strip() if len(cells) > 1 else ""
            rca_field    = cells[2].replace(">", "").replace("\n", " ").strip() if len(cells) > 2 else ""
            usage        = cells[3].replace(">", "").replace("\n", " ").strip() if len(cells) > 3 else ""

            # Clean up extra whitespace
            rca_category = re.sub(r"\s+", " ", rca_category)
            rca_field    = re.sub(r"\s+", " ", rca_field)
            usage        = re.sub(r"\s+", " ", usage)

            if rca_field:  # only add valid rows
                rca_entries.append({
                    "sr_no":        sr_no,
                    "rca_category": rca_category,
                    "rca_field":    rca_field,
                    "usage":        usage,
                })

    return rca_entries


def build_rca_reference_text(rca_entries: list[dict]) -> str:
    """Formats RCA entries into clean text for the LLM prompt."""
    lines = []
    for e in rca_entries:
        lines.append(
            f"Sr.{e['sr_no']}. [{e['rca_category']}] → {e['rca_field']}\n"
            f"   Usage: {e['usage']}"
        )
    return "\n\n".join(lines)


# ══════════════════════════════════════════════════════════════
#  STEP 2 — Classify using Groq (free LLM, no daily limit)
# ══════════════════════════════════════════════════════════════

SYSTEM_PROMPT_TEMPLATE = """You are an expert RCA (Root Cause Analysis) classifier for a CRM support team.

Your job is to read an issue description and/or its solution, then classify it into the correct RCA category from the reference table below.

══════════════════════════════════════
RCA REFERENCE TABLE (from official doc)
══════════════════════════════════════
{rca_reference}
══════════════════════════════════════

RULES:
1. You MUST choose ONLY from the RCA Field values listed above.
2. Analyze both the issue AND the solution/fix to determine the root cause.
3. Be precise — pick the single best-matching RCA Field.
4. If the fix was a code/DLL/DB change → Application Defect
5. If the fix was a config change → Incorrect Configuration
6. If caused by user mistake → User Error
7. If it's a new feature request → New Requirement
8. If environment/infra issue → pick the matching Environment sub-type

OUTPUT FORMAT (JSON only, no extra text):
{{
  "rca_field": "<exact RCA Field name from the table>",
  "rca_category": "<exact RCA Category from the table>",
  "sr_no": "<Sr. number>",
  "confidence": "<High / Medium / Low>",
  "reasoning": "<1-2 sentence explanation of why this category was chosen>"
}}
"""


def classify_issue(
    client: Groq,
    issue_description: str,
    solution: str,
    rca_reference: str,
    model: str = "llama-3.3-70b-versatile",
) -> dict:
    """
    Sends issue + solution to Groq LLM and returns classification result.
    """
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(rca_reference=rca_reference)

    user_message = f"""Classify this issue:

ISSUE / PROBLEM:
{issue_description}

SOLUTION / FIX APPLIED:
{solution if solution.strip() else "Not provided"}

Return JSON only."""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_message},
        ],
        temperature=0.1,   # low temp for consistent classification
        max_tokens=512,
    )

    raw = response.choices[0].message.content.strip()

    # Strip markdown code fences if present
    raw = re.sub(r"^```json\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        # Fallback: try to extract JSON from the response
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            result = json.loads(match.group())
        else:
            result = {
                "rca_field":    "Undetermined",
                "rca_category": "No Issue",
                "sr_no":        "22",
                "confidence":   "Low",
                "reasoning":    f"Could not parse LLM response: {raw[:200]}",
            }

    return result


# ══════════════════════════════════════════════════════════════
#  STEP 3 — Pretty print result
# ══════════════════════════════════════════════════════════════

def print_result(result: dict, issue: str, solution: str):
    divider = "═" * 60
    print(f"\n{divider}")
    print("  📋  RCA CLASSIFICATION RESULT")
    print(divider)
    print(f"  Issue    : {issue[:80]}{'...' if len(issue) > 80 else ''}")
    print(f"  Solution : {solution[:80]}{'...' if len(solution) > 80 else ''}")
    print(divider)
    print(f"  ✅ RCA Field     : {result.get('rca_field', 'N/A')}")
    print(f"  📂 RCA Category  : {result.get('rca_category', 'N/A')}")
    print(f"  🔢 Sr. No.       : {result.get('sr_no', 'N/A')}")
    print(f"  🎯 Confidence    : {result.get('confidence', 'N/A')}")
    print(f"  💡 Reasoning     : {result.get('reasoning', 'N/A')}")
    print(divider)


# ══════════════════════════════════════════════════════════════
#  STEP 4 — Batch mode (classify multiple issues from a list)
# ══════════════════════════════════════════════════════════════

def classify_batch(
    client: Groq,
    issues: list[dict],  # each: {"issue": "...", "solution": "..."}
    rca_reference: str,
):
    """Classify multiple issues and print a summary table."""
    print("\n" + "═" * 80)
    print(f"  BATCH RCA CLASSIFICATION — {len(issues)} issues")
    print("═" * 80)
    print(f"  {'#':<4} {'RCA Field':<30} {'Category':<22} {'Confidence'}")
    print("  " + "─" * 76)

    results = []
    for i, item in enumerate(issues, 1):
        issue    = item.get("issue", "")
        solution = item.get("solution", "")
        print(f"  [{i}/{len(issues)}] Classifying... ", end="", flush=True)
        result = classify_issue(client, issue, solution, rca_reference)
        results.append(result)
        print(f"\r  {i:<4} {result.get('rca_field',''):<30} {result.get('rca_category',''):<22} {result.get('confidence','')}")

    print("═" * 80)
    return results


# ══════════════════════════════════════════════════════════════
#  MAIN — Interactive CLI
# ══════════════════════════════════════════════════════════════

def main():
    print("\n" + "═" * 60)
    print("  🔍  RCA Category Classifier")
    print("  Powered by Groq (Free · Unlimited · Fast)")
    print("═" * 60)

    # ── 1. Load RCA document ──────────────────────────────────
    docx_path = input("\n📄 Path to RCA .docx file\n   (press Enter for default: RCA_for_Incident_Layout.docx): ").strip()
    if not docx_path:
        docx_path = "RCA_for_Incident_Layout.docx"

    if not os.path.exists(docx_path):
        print(f"[ERROR] File not found: {docx_path}")
        sys.exit(1)

    print(f"\n⏳ Reading RCA definitions from: {docx_path}")
    rca_entries = extract_rca_definitions(docx_path)

    if not rca_entries:
        print("[ERROR] No RCA entries found in the document.")
        sys.exit(1)

    print(f"✅ Loaded {len(rca_entries)} RCA categories")
    rca_reference = build_rca_reference_text(rca_entries)

    # Optional: show all loaded categories
    show = input("\n📋 Show all loaded RCA categories? (y/N): ").strip().lower()
    if show == "y":
        print("\n" + "─" * 60)
        for e in rca_entries:
            print(f"  {e['sr_no']:>2}. [{e['rca_category']}] → {e['rca_field']}")
        print("─" * 60)

    # ── 2. Groq client (key loaded from .env via config.py) ───
    client = Groq(api_key=GROQ_API_KEY)
    print("✅ Groq client ready (Llama 3.3 70B)")

    # ── 3. Mode selection ─────────────────────────────────────
    print("\n📌 Mode:")
    print("   1 — Classify a single issue")
    print("   2 — Classify multiple issues (batch)")
    mode = input("Choose (1/2): ").strip()

    if mode == "2":
        # ── BATCH MODE ─────────────────────────────────────
        print("\nEnter issues one by one. Type 'done' when finished.\n")
        issues = []
        count = 1
        while True:
            print(f"── Issue #{count} ──")
            issue = input("  Issue description (or 'done'): ").strip()
            if issue.lower() == "done":
                break
            solution = input("  Solution / fix applied       : ").strip()
            issues.append({"issue": issue, "solution": solution})
            count += 1

        if issues:
            classify_batch(client, issues, rca_reference)
        else:
            print("No issues entered.")

    else:
        # ── INTERACTIVE SINGLE MODE ────────────────────────
        while True:
            print("\n" + "─" * 60)
            print("📝 Enter issue details (or type 'exit' to quit)")
            print("─" * 60)

            issue = input("\nIssue / Problem Description:\n> ").strip()
            if issue.lower() in ("exit", "quit", "q"):
                print("\n👋 Goodbye!\n")
                break
            if not issue:
                print("Please enter an issue description.")
                continue

            solution = input("\nSolution / Fix Applied (press Enter to skip):\n> ").strip()

            print("\n⏳ Classifying...")
            try:
                result = classify_issue(client, issue, solution, rca_reference)
                print_result(result, issue, solution)
            except Exception as e:
                print(f"[ERROR] {e}")

            again = input("\nClassify another? (Y/n): ").strip().lower()
            if again == "n":
                print("\n👋 Goodbye!\n")
                break


if __name__ == "__main__":
    main()
