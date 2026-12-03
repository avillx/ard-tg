import json
from typing import TYPE_CHECKING, Any, cast, override

from ardtg.domain.contacts import Contact, ContactRepo

if TYPE_CHECKING:
    from ardtg.storage.filestorage import Storage

_CONTACTS_FILE = "contacts.json"


class ContactJSONStorage(ContactRepo):
    _storage: Storage

    def __init__(self, _storage: Storage) -> None:
        super().__init__()
        self._storage = _storage

    @override
    def load_contacts(self) -> list[Contact]:
        try:
            data = self._storage.get(_CONTACTS_FILE)
            contacts_raw = json.loads(data)  # pyright: ignore[reportAny]
            contacts_list: list[Contact] = _parse_contacts(contacts_raw)
        except ValueError as err:
            raise ValueError("broken contact file syntax") from err
        except FileNotFoundError:
            return []

        return contacts_list

    @override
    def save_contacts(self, contacts: list[Contact]) -> None:
        serialized = [c.to_dict() for c in contacts]
        encoded_contacts = json.dumps(serialized).encode("utf-8")
        self._storage.save(_CONTACTS_FILE, encoded_contacts)


def _parse_contact(raw: object) -> Contact:
    if not isinstance(raw, dict):
        raise TypeError(f"contact must be object, got {type(raw).__name__}")

    item: dict[str, object] = cast("dict[str, object]", raw)
    chat_id = item.get("chat_id")
    name = item.get("name")

    if not isinstance(chat_id, int) or isinstance(chat_id, bool):
        raise TypeError(f"contact.chat_id must be int, got {chat_id!r}")
    if not isinstance(name, str):
        raise TypeError(f"contact.name must be str, got {name!r}")

    return Contact(chat_id=chat_id, name=name)


def _parse_contacts(raw: Any) -> list[Contact]:  # noqa: ANN401 - cause accept json
    if not isinstance(raw, list):
        raise TypeError(f"contacts must be array, got {type(raw).__name__}")

    return [_parse_contact(item) for item in cast("list[object]", raw)]
