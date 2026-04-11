from typing import TypedDict, Optional


class AgentState(TypedDict):
    email_subject: str = ""
    email_content: str = ""
    has_attachment: bool = False
    is_relevant: bool = False
    attachment_path: Optional[str] = None
    extracted_data: Optional[dict] = None