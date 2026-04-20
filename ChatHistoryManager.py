import json
import os
import uuid
from datetime import datetime
from threading import Lock
from typing import List, Dict, Optional
from typing import Optional, Dict, Any


class ChatHistoryManager:
    """
    Manages chat history stored in a JSON file. Each entry has:
        {
            "id": chat_id,
            "user_email": user_email,
            "title": title,
            "pdf_text": pdf_text,
            "pdf_filename": pdf_filename,
            "timestamp": ISO timestamp,
            "messages": [ {role, content}, ... ]
        }
    """
    CHAT_HISTORY_FILE = "data/chat_history.json"

    def __init__(self, file_path: str = CHAT_HISTORY_FILE):
        self.file_path = file_path
        self._lock = Lock()  # Ensures thread-safe file writes

    def _load(self) -> List[Dict]:
        if not os.path.exists(self.file_path):
            return []
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, IOError):
            return []

    def _save(self, entries: List[Dict]) -> None:
        with self._lock:
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump(entries, f, indent=4)

    def add_entry(self, chat_id: str, messages: List[Dict]) -> None:
        """
        Append new message dicts to the 'messages' list of the given chat_id.
        Raises ValueError if chat_id is not found.
        """
        entries = self._load()
        for entry in entries:
            if entry.get("id") == chat_id:
                entry.setdefault("messages", []).extend(messages)
                self._save(entries)
                return
        raise ValueError(f"No chat entry found with id={chat_id}")

    def search_chat_id(self, user_email: str, pdf_filename: str) -> Optional[str]:
        """
        Return the chat_id matching user_email and pdf_filename, or None.
        """
        for entry in self._load():
            if (entry.get("user_email") == user_email
               and entry.get("pdf_filename") == pdf_filename):
                return entry["id"]
        return None

    def create_entry(
        self, user_email: str, pdf_text: str, pdf_filename: str
    ) -> str:
        """
        Create a new chat record and return its uuid4() chat_id.
        """
        entries = self._load()
        chat_id = str(uuid.uuid4())
        # Remove '.pdf' from the end of pdf_filename for the title, if present
        title = pdf_filename[:-4] if pdf_filename.lower().endswith('.pdf') else pdf_filename
        new = {
            "id": chat_id,
            "user_email": user_email,
            "title": title,
            "pdf_text": pdf_text,
            "pdf_filename": pdf_filename,
            "timestamp": datetime.utcnow().isoformat(),
            "messages": [],
        }
        entries.append(new)
        self._save(entries)
        return chat_id

    def get_entry(self, user_email: str, chat_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a chat entry by its chat_id.
        Returns the entry dict if found, or None if no matching entry exists.
        """
        for entry in self._load():
            if entry.get("id") == chat_id and entry.get("user_email") == user_email:
                return entry
        print(f"Chat entry not found for user_email={user_email}, chat_id={chat_id}")
        return None

    def get_user_history_grouped(self, user_email: str) -> Dict[str, List[Dict]]:
        """ Return user's chat list grouped by pdf_filename """
        result = {}
        for entry in self._load():
            if entry.get("user_email") != user_email:
                continue
            pdf_filename = entry.get("pdf_filename", "Unknown PDF")
            result.setdefault(pdf_filename, []).append({
                "chat_id": entry["id"],
                "title": entry["title"],
                "pdf_filename": entry["pdf_filename"],
                "timestamp": entry["timestamp"],
            })
        return result

    def rename_title(self, chat_id: str, new_title: str) -> bool:
        """ Rename a chat title by chat_id and pdf_filename """
        print(f"rename_title called with chat_id={chat_id}, new_title={new_title}")
        entries = self._load()
        for entry in entries:
            if entry.get("id") == chat_id:
                entry["title"] = new_title
                self._save(entries)
                return True
        return False
