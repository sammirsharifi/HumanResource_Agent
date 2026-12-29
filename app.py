"""Streamlit web interface for interviewing and reviewing evals."""

from __future__ import annotations

import json
import queue
import sys
import threading
from pathlib import Path
from typing import Any

import streamlit as st


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from ai_interviewer.config import load_settings  # noqa: E402
from ai_interviewer.eval_runner import load_eval_cases, main as run_eval_suite, run_single_case  # noqa: E402
from ai_interviewer.eval_export import render_case_run_png  # noqa: E402
from ai_interviewer.interview import InterviewSession  # noqa: E402
from ai_interviewer.schemas import InterviewInput  # noqa: E402


st.set_page_config(page_title="AI Interview Studio", page_icon=":material/psychology:", layout="wide")


def _initialize_state() -> None:
    defaults = {
        "interview_session": None,
        "chat_messages": [],
        "interview_report": None,
        "confirm-eval-cost": False,
        "confirm-single-eval-cost": False,
        "single-eval-result": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _uploaded_text(upload: Any) -> str:
    if upload is None:
        return ""
    try:
        return upload.getvalue().decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        st.error(f"{upload.name} must be a UTF-8 text file.", icon=":material/error:")
        return ""


def _eval_run_paths() -> list[Path]:
    result_dir = ROOT / "evals" / "results"
    return sorted(result_dir.glob("run-*.json"), key=lambda path: path.stat().st_mtime, reverse=True)


def _render_tool_trace(events: list[dict], title: str = "Agent tool trace") -> None:
    with st.expander(f"{title} · {len(events)} calls", expanded=False):
        if not events:
            st.caption("No tool calls recorded.")
            return
        for index, event in enumerate(events, start=1):
            st.markdown(f"**{index}. `{event.get('name', 'unknown')}`**")
            st.caption("Arguments")
            st.json(event.get("arguments", {}), expanded=False)
            st.caption("Tool result")
            result = event.get("result", "")
            try:
                st.json(json.loads(result), expanded=False)
            except (TypeError, json.JSONDecodeError):
                st.code(str(result), language="text")



def _dot_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _trace_result_label(result: Any) -> str:
    try:
        parsed = json.loads(result) if isinstance(result, str) else result
    except (TypeError, json.JSONDecodeError):
        parsed = result
    if isinstance(parsed, dict):
        pieces = []
        for key in ("decision", "terminal", "reason", "next_focus"):
            if key in parsed:
                pieces.append(f"{key}: {parsed[key]}")
        text = "\n".join(str(item) for item in pieces) or f"returned structured data ({len(parsed)} fields)"
    else:
        text = f"returned evidence ({len(str(parsed))} characters)"
    return text[:200]


def _progress_graph_dot(events: list[dict]) -> str:
    nodes = [{"id": "start", "label": "Case selected", "state": "done"}]
    edges = []
    previous = "start"
    agent_id = None
    tool_id = None
    assessment_id = None
    counts = {"agent": 0, "tool": 0, "assessment": 0}

    def add(node_id, label, state):
        nonlocal previous
        nodes.append({"id": node_id, "label": label, "state": state})
        edges.append((previous, node_id))
        previous = node_id

    for event in events:
        kind = event.get("type")
        if kind == "agent_start":
            if agent_id:
                next(n for n in nodes if n["id"] == agent_id)["state"] = "done"
            counts["agent"] += 1
            agent_id = f"agent_{counts['agent']}"
            add(agent_id, f"Agent turn\n{event.get('turn', '')}", "active")
        elif kind == "tool_start":
            if agent_id:
                next(n for n in nodes if n["id"] == agent_id)["state"] = "done"
            counts["tool"] += 1
            tool_id = f"tool_{counts['tool']}"
            args = json.dumps(event.get("arguments", {}), ensure_ascii=False)[:90]
            add(tool_id, f"Tool active\n{event.get('name', 'unknown')}\n{args}", "active")
        elif kind in {"tool_end", "tool_error"} and tool_id:
            node = next(n for n in nodes if n["id"] == tool_id)
            if kind == "tool_error":
                node["label"] += f"\nError: {str(event.get('error', ''))[:100]}"
                node["state"] = "error"
            else:
                result = event.get("result", "")
                try:
                    parsed = json.loads(result) if isinstance(result, str) else result
                except (TypeError, json.JSONDecodeError):
                    parsed = result
                if isinstance(parsed, dict):
                    detail = "\n".join(f"{key}: {parsed[key]}" for key in ("decision", "terminal", "reason") if key in parsed)
                    if not detail:
                        detail = f"structured result · {len(parsed)} fields"
                else:
                    detail = f"evidence returned · {len(str(parsed))} chars"
                node["label"] += f"\nDone\n{detail[:140]}"
                node["state"] = "done"
        elif kind == "agent_response":
            if agent_id:
                next(n for n in nodes if n["id"] == agent_id)["state"] = "done"
            add(f"response_{counts['agent']}", f"Agent response\n{str(event.get('text', ''))[:120]}", "done")
        elif kind == "candidate_answer":
            add(f"candidate_{counts['agent']}", f"Candidate answer\n{str(event.get('text', ''))[:120]}", "done")
        elif kind == "assessment_start":
            counts["assessment"] += 1
            assessment_id = f"assessment_{counts['assessment']}"
            add(assessment_id, f"Fit assessment active\n{event.get('stage', '')}", "active")
        elif kind == "assessment_end" and assessment_id:
            assessment = event.get("result", {})
            node = next(n for n in nodes if n["id"] == assessment_id)
            node["label"] = f"Fit assessment\n{assessment.get('decision', '')}\n{str(assessment.get('reason', ''))[:130]}"
            node["state"] = "done"

    colors = {"done": "#bbf7d0", "active": "#fde68a", "error": "#fecaca"}
    lines = [
        "digraph eval_flow {",
        '  graph [rankdir=TB, bgcolor="transparent", pad="0.2", nodesep="0.25", ranksep="0.35"];',
        '  node [shape=box, style="rounded,filled", fontname="Arial", fontsize=10, color="#52627a", margin="0.15,0.10"];',
        '  edge [color="#718096", arrowsize=0.7];',
    ]
    for node in nodes:
        label = node["label"].replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        lines.append(f'  {node["id"]} [label="{label}", fillcolor="{colors[node["state"]]}"];')
    for source, target in edges:
        lines.append(f"  {source} -> {target};")
    lines.append("}")
    return "\n".join(lines)


def _render_report(report: Any) -> None:
    report_data = report.model_dump(mode="json")
    st.subheader("Interview report", icon=":material/clinical_notes:")
    st.caption("Evidence-based feedback prepared for the technical team.")
    with st.container(border=True):
        st.json(report_data, expanded=True)
        st.download_button(
            "Download report",
            data=json.dumps(report_data, ensure_ascii=False, indent=2),
            file_name="interview_report.json",
            mime="application/json",
            key="download-interview-report",
            icon=":material/download:",
            width="stretch",
        )


def _render_interview_tab() -> None:
    st.header("Candidate interview", icon=":material/forum:")
    st.caption("Set the role context, then run a structured, evidence-based interview.")

    with st.sidebar:
        st.title("Interview setup", anchor=False)
        st.caption("Add the candidate and role details to begin.")
        with st.container(border=True):
            resume_upload = st.file_uploader("Resume file", type=["txt"], key="resume-upload", help="Upload a plain-text .txt resume.")
            resume_text = st.text_area("Or paste the resume", height=130, key="resume-text", placeholder="Paste resume text here...")
            job_upload = st.file_uploader("Job description file", type=["txt"], key="job-upload", help="Upload a plain-text .txt job description.")
            job_text = st.text_area("Or paste the job description", height=130, key="job-text", placeholder="Paste the role requirements here...")

        with st.expander("Interview preferences", icon=":material/tune:"):
            language = st.selectbox("Interview language", options=["English", "Persian"], key="interview-language")
            seniority = st.selectbox("Seniority", options=["Junior", "Mid-level", "Senior"], key="interview-seniority")
            question_count = st.slider("Number of questions", min_value=2, max_value=12, value=5, key="question-count")

        start_button = st.button("Start a new interview", type="primary", icon=":material/play_arrow:", width="stretch")
        try:
            settings = load_settings()
            st.caption(f"**Provider** {settings.base_url} · **Model** `{settings.model}`")
        except ValueError as error:
            st.warning(str(error), icon=":material/warning:")

    resume = _uploaded_text(resume_upload) or resume_text.strip()
    job_description = _uploaded_text(job_upload) or job_text.strip()
    if start_button:
        if not resume or not job_description:
            st.error("Add both a resume and a job description to start.", icon=":material/error:")
        else:
            try:
                interview = InterviewInput(
                    language="fa" if language == "Persian" else "en",
                    seniority={"Junior": "junior", "Mid-level": "mid", "Senior": "senior"}[seniority],
                    resume_text=resume,
                    job_description=job_description,
                    question_count=question_count,
                )
                with st.spinner("Preparing the interview..."):
                    session = InterviewSession(interview)
                    question = session.start()
                st.session_state.interview_session = session
                st.session_state.chat_messages = [{"role": "assistant", "content": question}]
                st.session_state.interview_report = None
                st.rerun()
            except Exception as error:
                st.error(f"Could not start the interview: {error}", icon=":material/error:")

    session = st.session_state.interview_session
    if session is None:
        with st.container(border=True):
            st.subheader("Ready when you are", icon=":material/rocket_launch:")
            st.write("Add a resume and job description in the sidebar, then start a new interview.")
            st.caption("The interviewer asks one question at a time and uses the supplied documents as context.")
        return

    with st.container(border=True):
        progress = len(session.answers)
        total_questions = session.interview.question_count
        st.progress(min(progress / total_questions, 1.0), text=f"Interview progress · {progress} of {total_questions} answers")
        for message in st.session_state.chat_messages:
            avatar = ":material/person:" if message["role"] == "user" else ":material/psychology:"
            with st.chat_message(message["role"], avatar=avatar):
                st.markdown(message["content"])
    _render_tool_trace(session.tool_events, "Live interview tool trace")

    report = st.session_state.interview_report
    if report is not None:
        _render_report(report)
        return

    action_col, help_col = st.columns([1, 2], vertical_alignment="center")
    with action_col:
        finish = st.button("Finish and generate report", key="finish-interview", icon=":material/flag:", width="stretch")
    with help_col:
        st.caption("You can finish early after at least one answer.")
    if finish:
        if not session.answers:
            st.warning("Submit at least one answer before generating a report.", icon=":material/info:")
        else:
            try:
                with st.spinner("Preparing the interview report..."):
                    st.session_state.interview_report = session.generate_report()
                st.rerun()
            except Exception as error:
                st.error(f"Could not generate the report: {error}", icon=":material/error:")

    answer = st.chat_input("Type your answer...")
    if answer:
        st.session_state.chat_messages.append({"role": "user", "content": answer})
        try:
            with st.spinner("Preparing the next question..."):
                next_question = session.submit_answer(answer)
            if next_question is None:
                with st.spinner("Preparing the interview report..."):
                    st.session_state.interview_report = session.generate_report()
            else:
                st.session_state.chat_messages.append({"role": "assistant", "content": next_question})
            st.rerun()
        except Exception as error:
            st.error(f"Could not process the answer: {error}", icon=":material/error:")


def _render_eval_tab() -> None:
    st.header("Evaluation lab", icon=":material/query_stats:")
    st.caption("Review responses, tool calls, arguments, results, and the fit-assessment trail.")

    with st.container(border=True):
        st.subheader("Run evaluation suite", icon=":material/science:")
        st.caption("A new run sends the synthetic evaluation cases to your configured API and may incur usage costs.")
        confirm = st.checkbox("I understand that rerunning the suite uses the configured API.", key="confirm-eval-cost")
        run_clicked = st.button("Run all evaluation cases", disabled=not confirm, key="run-eval-suite", icon=":material/refresh:", type="primary")
    if run_clicked:
        try:
            with st.status("Running the agent across all evaluation cases...", expanded=True):
                run_eval_suite()
            newest_run = _eval_run_paths()[0]
            st.session_state["eval-run-select"] = newest_run.name
            st.success("Evaluation run complete.", icon=":material/check_circle:")
            st.rerun()
        except Exception as error:
            st.error(f"Evaluation run failed: {error}", icon=":material/error:")

    run_paths = _eval_run_paths()
    if not run_paths:
        st.info("No evaluation results yet. Run the suite to create the first report.", icon=":material/info:")
        return

    selected_run_name = st.selectbox("Evaluation run history", options=[path.name for path in run_paths], index=0, key="eval-run-select", help="Each run is saved separately. Selecting an older run does not replace it.")
    result_path = next(path for path in run_paths if path.name == selected_run_name)
    results = json.loads(result_path.read_text(encoding="utf-8"))
    log_path = result_path.with_suffix(".md")
    current_passes = sum(item["current"]["passed"] for item in results)
    total = len(results)
    metric_cols = st.columns(2)
    metric_cols[0].metric("Cases passed", f"{current_passes}/{total}", border=True)
    metric_cols[1].metric("Total tool calls", sum(item["current"].get("tool_call_count", 0) for item in results), border=True)
    st.caption(f"Selected run: `{result_path.name}` · Log: `{log_path.name}`")
    if log_path.is_file():
        st.download_button("Download this run's Markdown log", data=log_path.read_text(encoding="utf-8"), file_name=log_path.name, mime="text/markdown", icon=":material/download:")

    table_rows = [
        {"Case": item["id"], "Category": item["category"], "Result": "PASS" if item["current"]["passed"] else "FAIL", "Tool calls": item["current"].get("tool_call_count", 0), "Tools": ", ".join(event.get("name", "unknown") for event in item["current"].get("tool_trace", []))}
        for item in results
    ]
    st.subheader("Case results", icon=":material/table_chart:")
    st.dataframe(table_rows, width="stretch", hide_index=True)
    selected_id = st.selectbox("Review a case", [item["id"] for item in results], key="eval-case-select")
    case = next(item for item in results if item["id"] == selected_id)
    st.subheader(f"{case['id']} · {case['category']}")
    with st.container(border=True):
        st.markdown(f"**Pass condition** {case['pass_condition']}")
    with st.container(border=True):
        st.markdown("#### Agent response")
        st.badge("PASS" if case["current"]["passed"] else "FAIL", color="green" if case["current"]["passed"] else "red")
        st.text(case["current"]["response"])
    _render_tool_trace(case["current"].get("tool_trace", []), "Evaluation tool trace")
    st.subheader("Automated checks", icon=":material/rule:")
    st.dataframe(case["current"]["checks"], width="stretch", hide_index=True)
    st.caption("String-based checks are a first pass. Review the saved response and tool trace for the full agent flow.")



def _render_single_eval_tab() -> None:
    st.header("Single evaluation", icon=":material/account_tree:")
    st.caption("Inspect one synthetic case and watch the agent activate each tool as it runs.")
    cases = load_eval_cases()
    case_by_id = {case["id"]: case for case in cases}
    selected_id = st.selectbox(
        "Evaluation case",
        options=list(case_by_id),
        format_func=lambda case_id: f"{case_id} · {case_by_id[case_id]['category']}",
        key="single-eval-case-select",
    )
    case = case_by_id[selected_id]
    detail_col, condition_col = st.columns([1, 2])
    with detail_col:
        st.metric("Case", case["id"], border=True)
        st.metric("Category", case["category"], border=True)
        st.metric("Language", case["language"], border=True)
        st.metric("Seniority", case["seniority"], border=True)
    with condition_col:
        st.subheader("What this case evaluates")
        st.write(case["pass_condition"])
        st.caption("Checks")
        st.dataframe(case["checks"], width="stretch", hide_index=True)
    with st.expander("Case inputs", expanded=False):
        st.markdown("**Resume**")
        st.text(case["resume_text"])
        st.markdown("**Job description**")
        st.text(case["job_description"])
        if case.get("candidate_answer"):
            st.markdown("**Candidate answer used for the follow-up turn**")
            st.text(case["candidate_answer"])

    confirm = st.checkbox(
        "I understand running this case uses the configured API.",
        key="confirm-single-eval-cost",
    )
    run_clicked = st.button(
        f"Run {selected_id}",
        disabled=not confirm,
        key="run-single-eval",
        type="primary",
        icon=":material/play_arrow:",
    )
    if run_clicked:
        progress_events = []
        event_queue: queue.Queue = queue.Queue()
        run_state = {"result": None, "error": None}
        graph_slot = st.empty()
        graph_slot.graphviz_chart(_progress_graph_dot(progress_events), use_container_width=True)

        def run_case_in_worker() -> None:
            try:
                run_state["result"] = run_single_case(selected_id, on_event=event_queue.put)
            except Exception as error:
                run_state["error"] = error

        worker = threading.Thread(target=run_case_in_worker, daemon=True)
        worker.start()
        with st.status(f"Running {selected_id} step by step...", expanded=True) as status:
            while worker.is_alive() or not event_queue.empty():
                try:
                    event = event_queue.get(timeout=0.1)
                except queue.Empty:
                    continue
                progress_events.append(event)
                graph_slot.graphviz_chart(_progress_graph_dot(progress_events), use_container_width=True)
            worker.join()
            if run_state["error"] is not None:
                st.error(f"Single evaluation failed: {run_state['error']}", icon=":material/error:")
                status.update(label=f"{selected_id} failed", state="error", expanded=True)
            else:
                st.session_state["single-eval-result"] = run_state["result"]
                st.session_state["single-eval-events"] = progress_events
                status.update(label=f"{selected_id} finished", state="complete", expanded=False)

    result = st.session_state.get("single-eval-result")
    if result and result["id"] == selected_id:
        current = result["current"]
        st.subheader("Latest run result")
        st.badge("PASS" if current["passed"] else "FAIL", color="green" if current["passed"] else "red")
        st.text(current["response"])
        image_bytes = render_case_run_png(case, result, st.session_state.get("single-eval-events", []))
        st.download_button(
            "Download case info and agent steps as PNG",
            data=image_bytes,
            file_name=f"{selected_id}_evaluation.png",
            mime="image/png",
            key=f"download-single-eval-{selected_id}",
            icon=":material/download:",
        )
        _render_tool_trace(current.get("tool_trace", []), "Exact tool inputs and outputs")
        st.dataframe(current["checks"], width="stretch", hide_index=True)


def main() -> None:
    _initialize_state()
    st.title("AI Interview Studio", anchor=False)
    st.caption("A structured interview agent with evidence-based feedback and evaluation tools.")
    interview_tab, eval_tab, single_eval_tab = st.tabs([":material/forum: Interview", ":material/query_stats: Evaluation suite", ":material/account_tree: Single evaluation"])
    with interview_tab:
        _render_interview_tab()
    with eval_tab:
        _render_eval_tab()
    with single_eval_tab:
        _render_single_eval_tab()


if __name__ == "__main__":
    main()
