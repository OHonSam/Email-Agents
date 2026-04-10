from typing import TypedDict, Optional


class AgentState(TypedDict):
    email_content: str
    has_attachment: bool
    attachment_path: Optional[str]
    is_relevant: bool
    extracted_data: Optional[dict]