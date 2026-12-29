"""Command-line interface for the bilingual interview agent."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .interview import InterviewSession
from .model import create_chat_model
from .schemas import InterviewInput


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run an AI Engineer mock interview.")
    parser.add_argument("--resume", type=Path, help="Path to a plain-text resume file")
    parser.add_argument(
        "--job-description", type=Path, help="Path to a plain-text job description"
    )
    parser.add_argument("--language", choices=("fa", "en"), default="en")
    parser.add_argument(
        "--seniority", choices=("junior", "mid", "senior"), default="mid"
    )
    parser.add_argument("--questions", type=int, default=5)
    parser.add_argument(
        "--report", type=Path, default=Path("reports/interview_report.json")
    )
    parser.add_argument(
        "--check-api", action="store_true", help="Send a small model connectivity request"
    )
    return parser


def main() -> None:
    args = _parser().parse_args()
    try:
        if args.check_api:
            response = create_chat_model().invoke(
                "Reply with exactly: API connection works."
            )
            print(response.text)
            return

        if not args.resume or not args.job_description:
            raise ValueError("Provide both --resume and --job-description, or use --check-api.")
        if not args.resume.is_file():
            raise FileNotFoundError(f"Resume file not found: {args.resume}")
        if not args.job_description.is_file():
            raise FileNotFoundError(f"Job description file not found: {args.job_description}")

        interview = InterviewInput(
            language=args.language,
            seniority=args.seniority,
            resume_text=args.resume.read_text(encoding="utf-8"),
            job_description=args.job_description.read_text(encoding="utf-8"),
            question_count=args.questions,
        )
        session = InterviewSession(interview)
        print("\nInterviewer:", session.start())

        for question_number in range(interview.question_count):
            answer = input("\nCandidate (or /stop to finish): ").strip()
            if answer == "/stop":
                break
            if not answer:
                print("Please enter an answer or /stop.")
                continue
            next_question = session.submit_answer(answer)
            if next_question is None:
                break
            print("\nInterviewer:", next_question)

        if not session.answers:
            print("No answers were recorded; no report was generated.")
            return

        report = session.generate_report()
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        print("\nInterview report for the technical team:\n")
        print(report.model_dump_json(indent=2))
        print(f"\nSaved report to {args.report}")
    except Exception as error:
        raise SystemExit(f"Error: {error}") from error


if __name__ == "__main__":
    main()
