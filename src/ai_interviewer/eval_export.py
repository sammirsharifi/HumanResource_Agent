"""Create a downloadable PNG summary of one evaluation case and its agent actions."""

from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, features


def _font(size: int, bold: bool = False):
    candidates = (
        [r"C:\Windows\Fonts\seguisb.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _is_rtl(text: str) -> bool:
    return any("\u0590" <= char <= "\u08ff" for char in text) and features.check("raqm")


def _text_width(draw: ImageDraw.ImageDraw, text: str, font, rtl: bool) -> float:
    kwargs = {"direction": "rtl"} if rtl else {}
    return draw.textlength(text, font=font, **kwargs)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    result: list[str] = []
    for paragraph in str(text).splitlines() or [""]:
        words = paragraph.split()
        if not words:
            result.append("")
            continue
        line = words[0]
        for word in words[1:]:
            candidate = f"{line} {word}"
            if _text_width(draw, candidate, font, _is_rtl(candidate)) <= width:
                line = candidate
            else:
                result.append(line)
                line = word
        result.append(line)
    return result


def _draw_wrapped(draw, xy, text, font, fill, width, gap=7) -> int:
    x, y = xy
    lines = _wrap(draw, text, font, width)
    for line in lines:
        rtl = _is_rtl(line)
        kwargs = {"direction": "rtl"} if rtl else {}
        draw.text((x, y), line, font=font, fill=fill, **kwargs)
        y += font.size + gap
    return y


def _tool_result_summary(value: Any) -> str:
    try:
        parsed = json.loads(value) if isinstance(value, str) else value
    except (TypeError, json.JSONDecodeError):
        parsed = value
    if isinstance(parsed, dict):
        details = [
            f"{key}: {parsed[key]}"
            for key in ("decision", "terminal", "reason", "next_focus")
            if key in parsed
        ]
        return "\n".join(details) if details else f"Structured result with {len(parsed)} fields."
    text = str(parsed).strip()
    return text[:360] + ("…" if len(text) > 360 else "")


def _timeline(events: list[dict]) -> list[dict]:
    items: list[dict] = []
    pending_tool = None
    pending_assessment = None
    for event in events:
        kind = event.get("type")
        if kind == "agent_start":
            items.append({"title": f"Agent turn · {event.get('turn', '')}", "detail": "Agent starts this turn.", "state": "done"})
        elif kind == "tool_start":
            args = json.dumps(event.get("arguments", {}), ensure_ascii=False)
            pending_tool = {"title": f"Tool call · {event.get('name', 'unknown')}", "detail": f"Input: {args}", "state": "active"}
            items.append(pending_tool)
        elif kind in {"tool_end", "tool_error"} and pending_tool:
            if kind == "tool_error":
                pending_tool["detail"] += f"\nError: {event.get('error', '')}"
                pending_tool["state"] = "error"
            else:
                pending_tool["detail"] += f"\nResult: {_tool_result_summary(event.get('result', ''))}"
                pending_tool["state"] = "done"
            pending_tool = None
        elif kind == "agent_response":
            items.append({"title": "Agent response", "detail": event.get("text", ""), "state": "done"})
        elif kind == "candidate_answer":
            items.append({"title": "Candidate answer", "detail": event.get("text", ""), "state": "done"})
        elif kind == "assessment_start":
            pending_assessment = {"title": f"Fit assessment · {event.get('stage', '')}", "detail": "Reviewing resume, job description, and interview history.", "state": "active"}
            items.append(pending_assessment)
        elif kind == "assessment_end" and pending_assessment:
            assessment = event.get("result", {})
            pending_assessment["detail"] = (
                f"Decision: {assessment.get('decision', '')}\n"
                f"Reason: {assessment.get('reason', '')}\n"
                f"Next focus: {', '.join(assessment.get('next_focus', []))}"
            )
            pending_assessment["state"] = "done"
            pending_assessment = None
    return items


def render_case_run_png(case: dict, result: dict, events: list[dict]) -> bytes:
    """Render case metadata, source inputs, checks, response, and action timeline."""
    width, initial_height = 1800, 9000
    image = Image.new("RGB", (width, initial_height), "#f3f6fb")
    draw = ImageDraw.Draw(image)
    margin = 78
    content_width = width - margin * 2
    current = result["current"]
    passed = current["passed"]
    title_font = _font(48, True)
    heading_font = _font(30, True)
    body_font = _font(23)
    small_font = _font(18)
    chip_font = _font(20, True)

    def card(x, y, w, h, fill="#ffffff", outline="#d9e1ec", radius=20):
        draw.rounded_rectangle((x, y, x + w, y + h), radius=radius, fill=fill, outline=outline, width=2)

    def section_header(y, title):
        draw.text((margin, y), title, font=heading_font, fill="#18324d")
        return y + 52

    # Header with overall result.
    draw.rounded_rectangle((0, 0, width, 185), radius=0, fill="#102a43")
    draw.text((margin, 34), f"Evaluation run · {case['id']}", font=title_font, fill="#ffffff")
    draw.text((margin, 105), case["category"].replace("_", " ").title(), font=body_font, fill="#cbd5e1")
    badge_color = "#15803d" if passed else "#b91c1c"
    badge_text = "PASS" if passed else "FAIL"
    draw.rounded_rectangle((width - 300, 58, width - margin, 125), radius=22, fill=badge_color)
    draw.text((width - 250, 76), badge_text, font=chip_font, fill="#ffffff")

    y = 220
    meta = [
        ("Language", case.get("language", "")),
        ("Seniority", case.get("seniority", "")),
        ("Tool calls", str(current.get("tool_call_count", 0))),
        ("Result", badge_text),
    ]
    gap = 18
    box_w = (content_width - gap * (len(meta) - 1)) // len(meta)
    for index, (label, value) in enumerate(meta):
        x = margin + index * (box_w + gap)
        card(x, y, box_w, 105)
        draw.text((x + 20, y + 16), label.upper(), font=small_font, fill="#64748b")
        draw.text((x + 20, y + 49), value, font=chip_font, fill="#18324d")
    y += 137

    y = section_header(y, "Evaluation target")
    condition = case.get("pass_condition", "")
    lines = _wrap(draw, condition, body_font, content_width - 44)
    height = 35 + len(lines) * (body_font.size + 8)
    card(margin, y, content_width, height)
    _draw_wrapped(draw, (margin + 22, y + 18), condition, body_font, "#26384a", content_width - 44)
    y += height + 24

    y = section_header(y, "Automated checks")
    checks = case.get("checks", [])
    check_h = max(100, 54 * len(checks) + 35)
    card(margin, y, content_width, check_h)
    row_y = y + 17
    for check_index, check in enumerate(checks):
        check_name = check.get("type", "check").replace("_", " ")
        if "values" in check:
            check_name += ": " + ", ".join(str(item) for item in check["values"])
        elif "value" in check:
            check_name += f": {check['value']}"
        check_result = current.get("checks", [])[check_index] if check_index < len(current.get("checks", [])) else {}
        detail = check_result.get("detail", "")
        state = check_result.get("passed", False)
        marker = "PASS" if state else "FAIL"
        draw.text((margin + 22, row_y), f"{marker}  {check_name}  {detail}", font=small_font, fill="#166534" if state else "#b91c1c")
        row_y += 52
    y += check_h + 24

    y = section_header(y, "Case information")
    columns = [
        ("Resume", case.get("resume_text", "")),
        ("Job description", case.get("job_description", "")),
    ]
    col_gap = 20
    col_w = (content_width - col_gap) // 2
    col_heights = []
    for label, text in columns:
        lines = _wrap(draw, text or "(empty)", small_font, col_w - 44)
        col_heights.append(54 + len(lines) * (small_font.size + 7))
    panel_h = max(150, max(col_heights))
    for index, (label, text) in enumerate(columns):
        x = margin + index * (col_w + col_gap)
        card(x, y, col_w, panel_h)
        draw.text((x + 22, y + 18), label, font=chip_font, fill="#18324d")
        _draw_wrapped(draw, (x + 22, y + 59), text or "(empty)", small_font, "#26384a", col_w - 44, gap=7)
    y += panel_h + 20

    if case.get("candidate_answer"):
        answer = case["candidate_answer"]
        answer_lines = _wrap(draw, answer, small_font, content_width - 44)
        answer_h = 58 + len(answer_lines) * (small_font.size + 7)
        card(margin, y, content_width, answer_h)
        draw.text((margin + 22, y + 18), "Candidate answer used by this case", font=chip_font, fill="#18324d")
        _draw_wrapped(draw, (margin + 22, y + 58), answer, small_font, "#26384a", content_width - 44)
        y += answer_h + 24

    y = section_header(y, "Agent action timeline")
    timeline = _timeline(events)
    state_colors = {"done": "#dcfce7", "active": "#fef3c7", "error": "#fee2e2"}
    state_text = {"done": "#166534", "active": "#92400e", "error": "#b91c1c"}
    for index, item in enumerate(timeline, start=1):
        detail_lines = _wrap(draw, item["detail"] or "(no details)", small_font, content_width - 112)
        card_h = max(112, 62 + len(detail_lines) * (small_font.size + 7))
        card(margin, y, content_width, card_h, fill=state_colors.get(item["state"], "#ffffff"))
        draw.ellipse((margin + 22, y + 24, margin + 66, y + 68), fill="#1d4ed8" if item["state"] == "active" else state_text.get(item["state"], "#334155"))
        draw.text((margin + 34, y + 32), str(index), font=small_font, fill="#ffffff")
        draw.text((margin + 88, y + 17), item["title"], font=chip_font, fill="#18324d")
        _draw_wrapped(draw, (margin + 88, y + 55), item["detail"] or "(no details)", small_font, "#334155", content_width - 112)
        y += card_h + 14

    y = section_header(y + 8, "Final agent response")
    response = current.get("response", "")
    response_lines = _wrap(draw, response, body_font, content_width - 44)
    response_h = 45 + len(response_lines) * (body_font.size + 9)
    card(margin, y, content_width, response_h)
    _draw_wrapped(draw, (margin + 22, y + 20), response, body_font, "#26384a", content_width - 44, gap=9)
    y += response_h + 60

    image = image.crop((0, 0, width, min(y, initial_height)))
    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()
