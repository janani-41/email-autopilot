import os
from dotenv import load_dotenv

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_DIR, ".env"))


class Settings:
    GROQ_API_KEY: str = os.environ.get("GROQ_API_KEY", "")
    EMAIL_USER: str = os.environ.get("EMAIL_USER", "")
    EMAIL_PASS: str = os.environ.get("EMAIL_PASS", "")
    IMAP_SERVER: str = os.environ.get("IMAP_SERVER", "imap.gmail.com")
    GROQ_MODEL: str = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
    POLL_INTERVAL_SEC: int = int(os.environ.get("POLL_INTERVAL_SEC", "30"))
    MARK_AS_SEEN: bool = os.environ.get("MARK_AS_SEEN", "false").lower() == "true"

    OUTPUT_DIR: str = os.path.join(PROJECT_DIR, "output")
    CSV_FILE: str = os.path.join(OUTPUT_DIR, "email_summary_tracker.csv")
    AUDIT_LOG_FILE: str = os.path.join(OUTPUT_DIR, "autopilot_audit_log.json")
    CALENDAR_DIR: str = os.path.join(OUTPUT_DIR, "calendar_invites")

    @classmethod
    def validate(cls) -> None:
        missing = [
            name
            for name, val in [
                ("GROQ_API_KEY", cls.GROQ_API_KEY),
                ("EMAIL_USER", cls.EMAIL_USER),
                ("EMAIL_PASS", cls.EMAIL_PASS),
            ]
            if not val
        ]
        if missing:
            raise ValueError(f"Missing required environment variables in .env: {', '.join(missing)}")