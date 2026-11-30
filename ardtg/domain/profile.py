from abc import ABC, abstractmethod
from typing import override

from attr import dataclass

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
    def all_profiles(self) -> list[Profile]:
        pass


def _built_default_profile():
    return Profile(
        name=DEFAULT_PROFILE,
        description="default profile",
    )


class ProfileService(ProfileRepo):
    _selected_profile: ProfileName | DEFAULT_PROFILE
    _profile_repo: ProfileRepo

    def __init__(self, profile_repo: ProfileRepo) -> None:
        self._profile_repo = profile_repo
        self._selected_profile = DEFAULT_PROFILE

    @override
    def all_profiles(self) -> list[Profile]:
        try:
            profiles = self._profile_repo.all_profiles()
            profiles.append(_built_default_profile())
            return profiles
        except Exception as err:
            raise ListProfileError() from err

    def set_profile(self, profile_name: ProfileName | DEFAULT_PROFILE):
        # selected default profile, thats ok, no need to validate
        if profile_name == DEFAULT_PROFILE:
            self._selected_profile = DEFAULT_PROFILE
            return

        found = False
        profiles = self.all_profiles()

        for profile in profiles:
            if profile.name == profile_name:
                found = True
                break

        if not found:
            raise ProfileNotExistError("profile does not exist")

        self._selected_profile = profile_name

    def get_selected_profile(self) -> str | DEFAULT_PROFILE:
        return self._selected_profile
