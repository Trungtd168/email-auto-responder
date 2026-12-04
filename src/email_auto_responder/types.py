from pydantic import BaseModel, Field


class Email(BaseModel):
    id: str
    threadId: str
    snippet: str
    sender: str


class EmailFilterDecision(BaseModel):
    email_id: str
    is_human: bool


class EmailFilterDecisionList(BaseModel):
    decisions: list[EmailFilterDecision] = Field(default_factory=list)

class EmailDecision(BaseModel):
    email_id: str
    thread_id: str
    should_reply: bool