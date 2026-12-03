from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Protocol

from ardtg.domain.error import ARDTGBuisnessLogicError, ARDTGError

if TYPE_CHECKING:
    import logging


@dataclass(frozen=True, slots=True)
class Contact:
    chat_id: int
    name: str

    def to_dict(self) -> dict[str, int | str]:
        return asdict(self)


class ContactsError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("Contacts:", *causes)


class ContactAlreadyExistError(ContactsError, ARDTGBuisnessLogicError, ValueError):
    def __init__(self, chat_id: int) -> None:
        super().__init__("contact already exist.", f"chat_id: {chat_id}.")


class ContactsGetError(ContactsError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("can't get contacts.", str(exception))


class ContactsSaveError(ContactsError):
    def __init__(self, chat_id: int, exception: Exception) -> None:
        super().__init__("contact is not saved.", f"chat_id: {chat_id}.", str(exception))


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
            raise ContactsGetError(err) from err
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
            raise ContactAlreadyExistError(chat_id)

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
            raise ContactsSaveError(chat_id, err) from err

        self._logger.warning("added %s:%s", name, chat_id)


def _is_contact_is_list(chat_id: int, contacts: list[Contact]) -> bool:
    found = False
    for contact in contacts:
        if contact.chat_id == chat_id:
            found = True
            break
    return found
