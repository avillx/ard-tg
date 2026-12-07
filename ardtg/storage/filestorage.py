from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, override

from ardtg.domain.error import ARDTGError

if TYPE_CHECKING:
    import logging


README_FILE_NAME = "README.md"
README_FOR_AGENT = """## ARD-TG

This folder used for serve gateway internal files.
Data do not edit it if you not sure what are you doing."""


class FileStorageError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("FileStorage error:", *causes)


class FileStorageNotFoundError(FileStorageError):
    def __init__(self, path: str) -> None:
        super().__init__("file not found.", f"path: '{path}'")


class Storage(ABC):
    @abstractmethod
    def save(self, file_path: str, data: bytes) -> None:
        pass

    @abstractmethod
    def get(self, file_path: str) -> bytes:
        pass


class FileStorage(Storage):
    _storage_path: str
    _logger: logging.Logger

    def __init__(
        self,
        storage_path: str,
        logger: logging.Logger,
    ) -> None:
        super().__init__()
        self._storage_path = storage_path
        self._logger = logger.getChild("FileStorage")

    @override
    def save(self, file_path: str, data: bytes) -> None:

        try:
            path = Path(self._storage_path) / file_path
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("wb") as f:
                _ = f.write(data)
        except Exception as err:
            raise FileStorageError(f"not saved: {err}") from err

        self._logger.info("saved %s", path)

    @override
    def get(self, file_path: str) -> bytes:
        try:
            path = Path(self._storage_path) / file_path
            with path.open("rb") as f:
                data = f.read()
        except FileNotFoundError as err:
            raise FileStorageNotFoundError(str(path)) from err
        except Exception as err:
            raise FileStorageError(f"not readed: {err}") from err

        self._logger.info("readed %s", path)
        return data


def resolve_repo_folder_path(agent_folder: str) -> str:
    return str(Path(agent_folder) / "repos" / "telegram")


def resolve_tmp_path(agent_folder: str) -> str:
    return str(Path(agent_folder) / "tmp")


def create_readme_in_storage(file_storage: FileStorage) -> None:
    file_storage.save(
        file_path=README_FILE_NAME,
        data=README_FOR_AGENT.encode(),
    )
