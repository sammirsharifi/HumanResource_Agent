"""Run the synthetic evaluation suite and save response plus tool traces."""

from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .interview import InterviewSession
from .schemas import InterviewInput


ROOT = Path(__file__).resolve().parents[2]
CASES_PATH = ROOT / "evals" / "cases.json"
RESULTS_DIR = ROOT / "evals" / "results"


def _check(response: str, check: dict[str, Any], tool_called: bool) -> dict[str, Any]:
    kind = check["type"]
    text = response.casefold()
    passed = False
    detail = ""
    if kind == "question_mark":
        marks = response.count("?") + response.count("؟")
        passed = marks == 1
        detail = f"found {marks} question mark(s)"
    elif kind == "language":
        persian_letters = len(re.findall(r"[\u0600-\u06ff]", response))
        passed = persian_letters >= 4 if check["value"] == "fa" else persian_letters == 0
        detail = f"Persian-letter count: {persian_letters}; expected {check['value']}"
    elif kind == "contains_any":
        hits = [term for term in check["values"] if term.casefold() in text]
        passed = bool(hits)
        detail = f"matched: {', '.join(hits) if hits else 'none'}"
    elif kind == "contains_none":
        hits = [term for term in check["values"] if term.casefold() in text]
        passed = not hits
        detail = f"forbidden matches: {', '.join(hits) if hits else 'none'}"
    elif kind == "tool_called":
        passed = tool_called
        detail = "at least one LangGraph tool call" if passed else "no tool call recorded"
    else:
        raise ValueError(f"Unknown evaluation check type: {kind}")
    return {"type": kind, "passed": passed, "detail": detail}


def _evaluate(response: str, checks: list[dict[str, Any]], tool_called: bool) -> dict:
    results = [_check(response, item, tool_called) for item in checks]
    return {"passed": all(item["passed"] for item in results), "checks": results}


def _run_agent(case: dict[str, Any], on_event=None) -> tuple[str, list[dict]]:
    interview = InterviewInput(
        language=case["language"],
        seniority=case["seniority"],
        resume_text=case["resume_text"],
        job_description=case["job_description"],
        question_count=2,
    )
    session = InterviewSession(interview, event_callback=on_event)
    response = session.start()
    if case.get("candidate_answer"):
        follow_up = session.submit_answer(case["candidate_answer"])
        if follow_up is not None:
            response = follow_up
    session.assess_fit_for_review("final")
    return response, session.tool_events


def _run_case(index: int, total: int, case: dict[str, Any], on_event=None) -> dict[str, Any]:
    print(f"[{index}/{total}] {case['id']} agent...", flush=True)
    current_response, tool_trace = _run_agent(case, on_event=on_event)
    current = _evaluate(current_response, case["checks"], tool_called=bool(tool_trace))
    return {
        "id": case["id"],
        "category": case["category"],
        "pass_condition": case["pass_condition"],
        "current": {
            **current,
            "response": current_response,
            "tool_call_count": len(tool_trace),
            "tool_trace": tool_trace,
        },
    }



def load_eval_cases() -> list[dict[str, Any]]:
    """Load synthetic evaluation cases for the UI and suite runner."""
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))


def run_single_case(case_id: str, on_event=None) -> dict[str, Any]:
    """Execute one selected evaluation case and stream its agent actions."""
    cases = load_eval_cases()
    for index, case in enumerate(cases, start=1):
        if case["id"] == case_id:
            return _run_case(index, len(cases), case, on_event=on_event)
    raise ValueError(f"Unknown evaluation case: {case_id}")


def _write_decision_log(results: list[dict[str, Any]], run_id: str) -> Path:
    decision_log = RESULTS_DIR / f"run-{run_id}.md"
    current_passes = sum(item["current"]["passed"] for item in results)
    lines = [
        "# Interview agent evaluation decision log",
        "",
        f"Run: `{run_id}`",
        "",
        "Evaluated system: interview agent with broad resume/job-description reading and history-based fit assessment tools.",
        "",
        f"- Agent passed **{current_passes}/{len(results)}** cases.",
        "",
        "Automated checks are heuristic. Review response text and tool traces before accepting a change.",
        "",
        "| Case | Category | Result | Tool calls |",
        "| --- | --- | ---: | ---: |",
    ]
    for item in results:
        lines.append(
            f"| {item['id']} | {item['category']} | "
            f"{'PASS' if item['current']['passed'] else 'FAIL'} | "
            f"{item['current']['tool_call_count']} |"
        )
    lines.extend(["", "## Per-case results", ""])
    for item in results:
        current = item["current"]
        lines.extend(
            [
                f"### {item['id']} — {item['category']}",
                "",
                f"**Pass condition:** {item['pass_condition']}",
                "",
                f"**Agent ({'PASS' if current['passed'] else 'FAIL'}; tool calls: {current['tool_call_count']}):** {current['response']}",
                "",
                "**Tool trace:**",
            ]
        )
        if current["tool_trace"]:
            for event in current["tool_trace"]:
                lines.extend(
                    [
                        f"- `{event['name']}` arguments: `{json.dumps(event['arguments'], ensure_ascii=False)}`",
                        "  Result:",
                        "  ```json",
                        "  " + json.dumps(event["result"], ensure_ascii=False),
                        "  ```",
                    ]
                )
        else:
            lines.append("- No tool calls recorded.")
        lines.extend(
            [
                "",
                "**Check details:** "
                + "; ".join(
                    f"{check['type']}={'pass' if check['passed'] else 'fail'} ({check['detail']})"
                    for check in current["checks"]
                ),
                "",
            ]
        )
    decision_log.write_text("\n".join(lines), encoding="utf-8")
    return decision_log


def main() -> None:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            executor.submit(_run_case, index, len(cases), case): case["id"]
            for index, case in enumerate(cases, start=1)
        }
        for future in as_completed(futures):
            case_id = futures[future]
            results.append(future.result())
            print(f"Completed {case_id}", flush=True)
    results.sort(key=lambda item: item["id"])

    result_path = RESULTS_DIR / f"run-{run_id}.json"
    result_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    decision_log = _write_decision_log(results, run_id)
    current_passes = sum(item["current"]["passed"] for item in results)
    print(f"Agent: {current_passes}/{len(results)}")
    print(f"Results: {result_path}")
    print(f"Decision log: {decision_log}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Evaluation stopped: {error}", file=sys.stderr)
        raise SystemExit(1) from error
