from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    import logging


@dataclass(frozen=True, slots=True)
class Contact:
    chat_id: int
    name: str


class AlreadyExistContactError(ValueError):
    pass


class ContactsError(Exception):
    pass


class ContactRepo(Protocol):
    def load_contacts(self) -> list[Contact]:...

    def save_contacts(self, contacts: list[Contact]):...

class ContactService:
    _repo: ContactRepo

    def __init__(
        self,
        repo: ContactRepo,
        logger: logging.Logger,
    ):

        self._repo = repo
        self._logger: logging.Logger = logger.getChild("Contacts")

    def get_contacts(self) -> list[Contact]:
        try:
            contacts = self._repo.load_contacts()
        except Exception as err:
            self._logger.error("get contacts problem. cause: %s", err)
            raise ContactsError("can't get contacts") from err
        return contacts

    def add_contact(self, chat_id: int, name: str):
        contacts = self.get_contacts()
        exist = False
        for contact in contacts:
            if contact.chat_id == chat_id:
                exist = True
                break

        if exist:
            raise AlreadyExistContactError()

        contacts.append(
            Contact(
                chat_id=chat_id,
                name=name,
            )
        )

        try:
            self._repo.save_contacts(contacts)
        except Exception as err:
            self._logger.error(
                "contact %s:%s is not added. cause: %s",
                name, chat_id, err,
            )
            raise ContactsError("new contact recieved but not saved") from err

        self._logger.warning("added %s:%s", name, chat_id)
