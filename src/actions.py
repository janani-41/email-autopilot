import csv
from datetime import datetime
import json
import os
import re
import time
from typing import List

from src.config import Settings
from src.extractor import EmailDigest


class ActionRouter:
    def __init__(self) -> None:
        os.makedirs(Settings.OUTPUT_DIR, exist_ok=True)
        os.makedirs(Settings.CALENDAR_DIR, exist_ok=True)
        self._ensure_csv_exists()

    def _ensure_csv_exists(self) -> None:
        if os.path.exists(Settings.CSV_FILE):
            return

        with open(Settings.CSV_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Timestamp",
                "Sender Name",
                "Category",
                "Subject",
                "Summary",
                "Important Dates",
                "Urgent",
            ])

    def execute(self, digest: EmailDigest, subject: str, latency_ms: int) -> List[str]:
        """Executes concrete actions and returns a list of actions taken for the audit log."""
        actions_taken: List[str] = []

        self._append_csv(digest, subject)
        actions_taken.append(f"Appended row to {Settings.CSV_FILE}")

        ics_files = self._create_calendar_invites(digest)
        for path in ics_files:
            actions_taken.append(f"Generated calendar invite: {path}")

        if digest.is_urgent:
            actions_taken.append("Flagged URGENT priority in tracker")

        self._write_audit_log(digest, subject, latency_ms, actions_taken)
        self._print_console_card(digest, subject, latency_ms, actions_taken)
        return actions_taken

    def _append_csv(self, digest: EmailDigest, subject: str) -> None:
        file_exists = os.path.exists(Settings.CSV_FILE)
        dates_str = (
            "; ".join(f"{d.date} - {d.event}" for d in digest.important_dates)
            if digest.important_dates
            else "None"
        )

        with open(Settings.CSV_FILE, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow([
                    "Timestamp",
                    "Sender Name",
                    "Category",
                    "Subject",
                    "Summary",
                    "Important Dates",
                    "Urgent",
                ])
            writer.writerow([
                time.strftime("%Y-%m-%d %H:%M:%S"),
                digest.sender_name,
                digest.category,
                subject,
                digest.summary,
                dates_str,
                "YES" if digest.is_urgent else "NO",
            ])

    def _create_calendar_invites(self, digest: EmailDigest) -> List[str]:
        """Creates double-clickable .ics calendar files for any YYYY-MM-DD date found."""
        created: List[str] = []
        for item in digest.important_dates:
            match = re.search(r"(\d{4})-(\d{2})-(\d{2})", item.date)
            if not match:
                continue

            ymd = f"{match.group(1)}{match.group(2)}{match.group(3)}"
            safe_title = re.sub(r"[^a-zA-Z0-9]+", "_", item.event)[:30].strip("_")
            filename = f"{ymd}_{safe_title or 'event'}.ics"
            filepath = os.path.join(Settings.CALENDAR_DIR, filename)

            ics_content = (
                "BEGIN:VCALENDAR\n"
                "VERSION:2.0\n"
                "PRODID:-//EmailAutopilot//Hackathon//EN\n"
                "BEGIN:VEVENT\n"
                f"UID:{ymd}-{safe_title}@emailautopilot\n"
                f"DTSTAMP:{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}\n"
                f"DTSTART;VALUE=DATE:{ymd}\n"
                f"SUMMARY:{item.event} (From: {digest.sender_name})\n"
                f"DESCRIPTION:{digest.summary}\n"
                "END:VEVENT\n"
                "END:VCALENDAR\n"
            )
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(ics_content)
            created.append(filepath)

        return created

    def _write_audit_log(
        self,
        digest: EmailDigest,
        subject: str,
        latency_ms: int,
        actions_taken: List[str],
    ) -> None:
        logs = []
        if os.path.exists(Settings.AUDIT_LOG_FILE):
            with open(Settings.AUDIT_LOG_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)

        logs.append({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "processing_latency_ms": latency_ms,
            "estimated_manual_seconds_saved": 120,
            "subject": subject,
            "extracted": digest.model_dump(),
            "actions_taken": actions_taken,
        })

        with open(Settings.AUDIT_LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)

    def _print_console_card(
        self,
        digest: EmailDigest,
        subject: str,
        latency_ms: int,
        actions_taken: List[str],
    ) -> None:
        print("=" * 60)
        print(f"SENDER  : {digest.sender_name} [{digest.category}]")
        print(f"SUBJECT : {subject}")
        print(f"SUMMARY : {digest.summary}")
        if digest.important_dates:
            print("DATES   :")
            for d in digest.important_dates:
                print(f"          - {d.date}: {d.event}")
        else:
            print("DATES   : None mentioned")
        print(f"SPEED   : Processed in {latency_ms} ms")
        for act in actions_taken:
            print(f"ACTION  : {act}")
        print("=" * 60)