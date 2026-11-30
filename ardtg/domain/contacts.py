from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, override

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


class ContactRepo(ABC):
    @abstractmethod
    def get_contacts(self) -> list[Contact]:
        pass

    @abstractmethod
    def save_contacts(self, contacts: list[Contact]):
        pass


class ContactStore(ABC):
    @abstractmethod
    def contacts(self) -> list[Contact]:
        pass


class ContactSink(ABC):
    @abstractmethod
    def add_contact(self, chat_id: int, name: str):
        pass


class ContactService(ContactStore, ContactSink):
    _repo: ContactRepo

    def __init__(
        self,
        repo: ContactRepo,
        logger: logging.Logger,
    ):

        self._repo = repo
        self._logger: logging.Logger = logger.getChild("Contacts")

    @override
    def contacts(self) -> list[Contact]:
        try:
            contacts = self._repo.get_contacts()
        except Exception as err:
            raise ContactsError("can't get contacts") from err
        return contacts

    @override
    def add_contact(self, chat_id: int, name: str):
        contacts = self.contacts()
        exist = False
        for contact in contacts:
            if contact.chat_id == chat_id:
                exist = True
                break

        if exist:
            raise AlreadyExistContactError()

        contacts.append(Contact(chat_id=chat_id, name=name))

        try:
            self._repo.save_contacts(contacts)
        except Exception as err:
            raise ContactsError("new contact recieved but not saved") from err

        self._logger.warning("added %s:%s", name, chat_id)
