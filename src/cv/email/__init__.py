import mimetypes
import smtplib
import ssl
from email.message import EmailMessage
from os.path import expanduser
from pathlib import Path

from cv.config import Config
from cv.util import get_secret

user = ""
password = ""
host = ""
port = 0
subject = ""
full_name = ""
attachments = []

def add_attachment(msg: EmailMessage, p: str):
    path = Path(expanduser(p))
    ctype, _ = mimetypes.guess_type(path.name)
    if ctype is None:
        maintype, subtype = "application", "octet-stream"
    else:
        maintype, subtype = ctype.split("/", 1)
    msg.add_attachment(
        path.read_bytes(),
        maintype=maintype,
        subtype=subtype,
        filename=path.name,
    )

def send_email(position: str, company: str, to: str):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to
    msg.set_content(f"""
    Greetings,

    Please accept my application for {position} at {company}.

    Best regards,
    {full_name}
    {user}
    """)
    for a in attachments:
        add_attachment(msg, a)
    with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context()) as s:
        s.login(user, password)
        s.send_message(msg)

def init_mail(config: Config):
    global user, password, host, port, subject, full_name, attachments
    cfg = config.email
    user = cfg.user
    password = get_secret(cfg.pass_cmd)
    host = cfg.host
    port = cfg.port
    subject = cfg.subject
    full_name = cfg.full_name
    attachments = cfg.attachments
