from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ardtg.domain.error import ARDTGBuisnessLogicError, ARDTGError

if TYPE_CHECKING:
    import logging

# sentinel to explicitly define Default is is not selectable profile
DEFAULT_PROFILE = sentinel("DEFAULT_PROFILE")


ProfileName = str

# Names requred for search in agent returned result
# Cause in should not exist in ard-tg domain as is
GLOBAL_PROFILE_STRING_NAME: ProfileName = "global"
DEFAULT_PROFILE_STRING_NAME: ProfileName = "default"


class ProfileError(ARDTGError):
    def __init__(self, *causes: str) -> None:
        super().__init__("Profile:", *causes)


class ProfileListError(ProfileError):
    def __init__(self, exception: Exception) -> None:
        super().__init__("can't get list of profile:", str(exception))


class ProfileNotExistError(ProfileError, ARDTGBuisnessLogicError, ValueError):
    def __init__(self, profile_name: ProfileName) -> None:
        super().__init__("profile is not exist", profile_name)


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
        """get_selected_profile.

        Return actual selected profile
        """
        return self._selected_profile

    def all_profiles(self) -> list[Profile]:
        """all_profiles.

        Return list of selectable profiles with no global profile but with default

        Raises:
            ProfileListError: on relpo load error
        """
        try:
            profiles = self._profile_repo.load_profiles()
        except Exception as err:
            raise ProfileListError(err) from err

        profiles = with_no_(profiles, GLOBAL_PROFILE_STRING_NAME, DEFAULT_PROFILE_STRING_NAME)
        profiles.append(_built_default_profile())

        return profiles

    def set_profile(self, profile_name: ProfileName | DEFAULT_PROFILE) -> None:
        """set_profile.

        Set defuned profile as actually selected
        """
        self._logger.info(
            "set profile to: %s", "default" if profile_name is DEFAULT_PROFILE else profile_name
        )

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


def with_no_(profiles: list[Profile], *names: ProfileName) -> list[Profile]:
    return [p for p in profiles if p.name not in names]
