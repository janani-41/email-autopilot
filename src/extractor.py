from typing import List
from groq import Groq
from pydantic import BaseModel, Field


class ImportantDate(BaseModel):
    date: str = Field(description="Date in YYYY-MM-DD format if known, otherwise clear date text")
    event: str = Field(description="Short title of the deadline, exam, interview, or event")


class EmailDigest(BaseModel):
    sender_name: str = Field(description="Clean name of the sender or organization")
    summary: str = Field(description="Clear 2-3 sentence summary of the email")
    important_dates: List[ImportantDate] = Field(
        description="Important dates or deadlines mentioned; empty list if none"
    )
    category: str = Field(
        description="One of: Academic, Opportunity, Finance, Personal, General"
    )
    is_urgent: bool = Field(
        description="True if action is required within 48 hours or a deadline is near"
    )


class GroqExtractor:
    def __init__(self, api_key: str, model: str = "openai/gpt-oss-120b") -> None:
        self.client = Groq(api_key=api_key)
        self.model = model

    def extract(self, sender_raw: str, subject: str, body: str) -> EmailDigest:
        prompt = (
            "Analyze the email below and extract:\n"
            "1. sender_name: Clean human or organization name.\n"
            "2. summary: Concise 2-3 sentence summary.\n"
            "3. important_dates: All deadlines, meetings, exams, or event dates mentioned.\n"
            "4. category: Best matching category.\n"
            "5. is_urgent: Whether immediate action is required.\n\n"
            f"From: {sender_raw}\n"
            f"Subject: {subject}\n"
            f"Body:\n{body[:6000]}"
        )

        completion = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a precise email extraction agent. Extract only facts present in the email.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "email_digest",
                    "strict": False,
                    "schema": EmailDigest.model_json_schema(),
                },
            },
            temperature=0.1,
        )

        content = completion.choices[0].message.content or "{}"
        return EmailDigest.model_validate_json(content)