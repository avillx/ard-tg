from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    import logging


@dataclass(frozen=True, slots=True)
class Contact:
    chat_id: int
    name: str


class ContactAlreadyExistError(ValueError):
    pass


class ContactsGetError(Exception):
    pass


class ContactsSaveError(Exception):
    pass


class ContactRepo(Protocol):
    def load_contacts(self) -> list[Contact]: ...

    def save_contacts(self, contacts: list[Contact]) -> None: ...


class ContactService:
    _repo: ContactRepo

    def __init__(
        self,
        repo: ContactRepo,
        logger: logging.Logger,
    ) -> None:

        self._repo = repo
        self._logger: logging.Logger = logger.getChild("Contacts")

    def get_contacts(self) -> list[Contact]:
        try:
            contacts = self._repo.load_contacts()
        except Exception as err:
            self._logger.error("get contacts problem. cause: %s", err)
            raise ContactsGetError(f"can't get contacts: {err}") from err
        return contacts

    def is_contact_exist(self, chat_id: int) -> bool:
        contacts = self.get_contacts()
        return _is_contact_is_list(chat_id, contacts)

    def add_contact(self, chat_id: int, name: str) -> None:
        """Save contact to repo

        Raises:
            AlreadyExistContactError: If contact already saved
            ContactsSaveError: If is a unknown contact but can't save it
            ContactsGetError: If can't get from repo contact
        """
        contacts = self.get_contacts()

        if _is_contact_is_list(chat_id, contacts):
            raise ContactAlreadyExistError

        contacts.append(
            Contact(
                chat_id=chat_id,
                name=name,
            ),
        )

        try:
            self._repo.save_contacts(contacts)
        except Exception as err:
            self._logger.error(
                "contact %s:%s is not added. cause: %s",
                name,
                chat_id,
                err,
            )
            raise ContactsSaveError(f"new contact recieved but not saved: {err}") from err

        self._logger.warning("added %s:%s", name, chat_id)


def _is_contact_is_list(chat_id: int, contacts: list[Contact]) -> bool:
    found = False
    for contact in contacts:
        if contact.chat_id == chat_id:
            found = True
            break
    return found
