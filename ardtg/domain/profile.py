from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import logging

DEFAULT_PROFILE = sentinel("DEFAULT_PROFILE")

ProfileName = str


class ListProfileError(Exception):
    pass


class ProfileNotExistError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Profile:
    name: ProfileName | DEFAULT_PROFILE
    description: str


class ProfileRepo(ABC):
    @abstractmethod
    def load_profiles(self) -> list[Profile]:
        pass


def _built_default_profile() -> Profile:
    return Profile(
        name=DEFAULT_PROFILE,
        description="default profile",
    )


class ProfileService:
    _selected_profile: ProfileName | DEFAULT_PROFILE
    _profile_repo: ProfileRepo
    _logger: logging.Logger

    def __init__(self, profile_repo: ProfileRepo, logger: logging.Logger) -> None:
        self._profile_repo = profile_repo
        self._selected_profile = DEFAULT_PROFILE
        self._logger = logger.getChild("Profile")

    def get_selected_profile(self) -> str | DEFAULT_PROFILE:
        return self._selected_profile

    def all_profiles(self) -> list[Profile]:
        try:
            profiles = self._profile_repo.load_profiles()
            profiles.append(_built_default_profile())
        except Exception as err:
            self._logger.error("can't load profile. cause: %s", err)
            raise ListProfileError from err

        return profiles

    def set_profile(self, profile_name: ProfileName | DEFAULT_PROFILE) -> None:
        # selected default profile, thats ok, no need to validate
        if profile_name == DEFAULT_PROFILE:
            self._selected_profile = DEFAULT_PROFILE
            return

        found = False
        for profile in self.all_profiles():
            if profile.name == profile_name:
                found = True
                break

        if not found:
            raise ProfileNotExistError("profile does not exist")

        self._selected_profile = profile_name
        self._logger.info("profile changed: %s", profile_name)
