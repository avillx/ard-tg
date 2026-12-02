from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, override

if TYPE_CHECKING:
    import logging


class StorageError(Exception):
    pass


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
            raise StorageError from err

        self._logger.info("saved %s", path)

    @override
    def get(self, file_path: str) -> bytes:
        try:
            path = Path(self._storage_path) / file_path
            with path.open("rb") as f:
                data = f.read()

        except Exception as err:
            raise StorageError from err

        self._logger.info("readed %s", path)
        return data
