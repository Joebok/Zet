"""Bounded multipart forms for image authoring."""
from email import policy
from email.parser import BytesParser
from typing import Any

MAX_IMAGE_FORM_BYTES = 80 * 1024 * 1024


def parse_image_multipart(content_type: str, body: bytes, *, reject_duplicates=False) -> dict[str, Any]:
    """Read a bounded multipart form without an optional parser package."""
    if len(body) > MAX_IMAGE_FORM_BYTES:
        raise ValueError("Image uploads must total less than 80 MB.")
    message = BytesParser(policy=policy.default).parsebytes(
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("ascii", "strict") + body
    )
    if not message.is_multipart() or message.get_content_type() != "multipart/form-data":
        raise ValueError("Expected a multipart image form.")
    fields: dict[str, Any] = {}
    for part in message.iter_parts():
        if part.get_content_disposition() != "form-data":
            continue
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        if reject_duplicates and name in fields:
            raise ValueError("Repeated image form field.")
        filename = part.get_filename()
        if filename is not None:
            fields[name] = {"filename": filename, "contents": part.get_payload(decode=True) or b""}
        else:
            fields[name] = part.get_content()
    return fields
