# InboxAutopilot — Automated Email Triage, Summarization & Deadline Router

**Hackathon:** Beyond the Chat Box (Organised by vlinder)  
**Track:** Track 1 — Autopilot  

---

## 1. The Problem
Students, club leads, and job applicants receive dozens of unstructured emails daily—internship interview invites, assignment deadlines, hackathon announcements, and general notices. Managing them manually requires opening every email, reading through walls of text, copying dates into a calendar, and logging action items into a spreadsheet.

**InboxAutopilot** removes the human from the middle. It runs continuously in the background, reads unread emails automatically, extracts structured intelligence, and takes real-world actions across files and calendar invites without manual intervention.

---

## 2. How It Works (Architecture)

```text
[ Gmail Inbox (IMAP) ]
         │  (Polls UNSEEN emails via BODY.PEEK)
         ▼
[ EmailReader (src/email_reader.py) ]
         │  (Decodes MIME headers & plain-text body)
         ▼
[ GroqExtractor (src/extractor.py) ]
         │  (Groq API + Pydantic JSON Schema enforcement)
         ▼
[ ActionRouter (src/actions.py) ]
         ├──► Appends structured row to `output/email_summary_tracker.csv`
         ├──► Generates `.ics` calendar invites in `output/calendar_invites/`
         └──► Records latency & audit trail in `output/autopilot_audit_log.json`