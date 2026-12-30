from enum import StrEnum


class ProviderConfigPatchApiTypeType2Type1(StrEnum):
    OPENAI = "openai"

    def __str__(self) -> str:
        return str(self.value)
