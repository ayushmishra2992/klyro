from datetime import datetime, timezone


def resume_document(user_id, file_name, file_url, parsed_text, storage: dict | None = None):
    """Resume document.

    Klyro uploads are private: ``storage`` describes the private file and
    ``file_url`` is None. Documents created by the original code have a public
    ``file_url`` and no ``storage``.
    """
    return {
        "user_id": user_id,
        "file_name": file_name,
        "file_url": file_url,
        "storage": storage,
        "parsed_text": parsed_text,
        "created_at": datetime.now(timezone.utc),
    }
