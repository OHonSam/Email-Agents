from agent_nodes.agent_state import AgentState
from loguru import logger
from dotenv import load_dotenv
from email.header import decode_header
import email
import os
import imaplib


load_dotenv()  # Load environment variables from .env file


def fetch_mail(state: AgentState):
    """ "
    Connect to IMAP, fetch unread email, save PDF, return updated state
    """

    GMAIL_USER = os.getenv("GMAIL_USER")
    GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

    if not GMAIL_USER or not GMAIL_APP_PASSWORD:
        logger.error(
            "GMAIL_USER or GMAIL_APP_PASSWORD environment variables are missing!"
        )
        return {
            "email_content": email_content,
            "has_attachment": has_attachment,
            "attachment_path": attachment_path,
        }

    # Default values in case of no email received or error
    email_subject = ""
    email_content = ""
    has_attachment = False
    attachment_path = None

    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(GMAIL_USER, GMAIL_APP_PASSWORD)

        mail.select("inbox")

        # logger.debug(f"mail: {mail}")

        target = "UNSEEN"
        status, messages = mail.search(None, target)

        # logger.debug(f"status: {status}\nmessages: {messages}")

        if status == "OK" and messages[0]:
            # Get the ID of the latest email
            latest_email_id = messages[0].split()[-1]
            status, msg_data = mail.fetch(latest_email_id, "(RFC822)")

            # logger.debug(f"\n\nstatus: {status}\nmsg_data: {msg_data}")

            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])

                    raw_subject = msg["Subject"]
                    for part, encoding in decode_header(raw_subject):
                        if isinstance(part, bytes):
                            email_subject += part.decode(encoding or "utf-8", errors="ignore")
                        else:
                            email_subject += str(part)

                    # Parse the email structure
                    if msg.is_multipart():
                        for part in msg.walk():
                            content_type = part.get_content_type()
                            content_disposition = str(part.get("Content-Disposition"))

                            logger.debug(
                                f"Processing part: content_type={content_type}, content_disposition={content_disposition}"
                            )

                            # Extract plain text body
                            if (
                                content_type == "text/plain"
                                and "attachment" not in content_disposition
                            ):
                                email_content = part.get_payload(decode=True).decode(
                                    "utf-8", errors="ignore"
                                )

                            # Extract attachment
                            if "attachment" in content_disposition:
                                filename = part.get_filename()
                                if filename:
                                    has_attachment = True
                                    attachment_path = os.path.join(
                                        os.getcwd(), filename
                                    )

                                    logger.debug(f"Found attachment: {attachment_path}")

                                    # Save the attachment to disk
                                    with open(attachment_path, "wb") as f:
                                        f.write(part.get_payload(decode=True))
                    else:
                        # Email is not multipart, just plain text
                        email_content = msg.get_payload(decode=True).decode(
                            "utf-8", errors="ignore"
                        )

                        logger.debug(
                            f"Email is not multipart, extracted content: {email_content}"
                        )
        mail.logout()

    except Exception as e:
        logger.error(f"Failed to fetch mail: {e}")

    return AgentState(
        {
            "email_subject": email_subject.strip(),
            "email_content": email_content.strip(),
            "has_attachment": has_attachment,
            "attachment_path": attachment_path,
        }
    )
