import time

from src.actions import ActionRouter
from src.config import Settings
from src.email_reader import EmailReader
from src.extractor import GroqExtractor


def main() -> None:
    Settings.validate()

    reader = EmailReader(
        imap_server=Settings.IMAP_SERVER,
        email_user=Settings.EMAIL_USER,
        email_pass=Settings.EMAIL_PASS,
    )
    extractor = GroqExtractor(
        api_key=Settings.GROQ_API_KEY,
        model=Settings.GROQ_MODEL,
    )
    router = ActionRouter()

    seen_ids: set[bytes] = set()
    print(f"Email Autopilot started for {Settings.EMAIL_USER}")
    print(f"Model: {Settings.GROQ_MODEL} | Polling every {Settings.POLL_INTERVAL_SEC}s\n")

    while True:
        try:
            unread_emails = reader.fetch_unread(mark_as_seen=Settings.MARK_AS_SEEN)
            for mail in unread_emails:
                if mail.msg_id in seen_ids:
                    continue

                start = time.perf_counter()
                digest = extractor.extract(mail.sender_raw, mail.subject, mail.body)
                latency_ms = int((time.perf_counter() - start) * 1000)

                router.execute(digest, mail.subject, latency_ms)
                seen_ids.add(mail.msg_id)

        except KeyboardInterrupt:
            print("\nAutopilot stopped by user.")
            break
        except RuntimeError as exc:
            print(f"[Configuration Error] {exc}")
            break
        except Exception as exc:
            print(f"[Error] {exc}")

        time.sleep(Settings.POLL_INTERVAL_SEC)


if __name__ == "__main__":
    main()