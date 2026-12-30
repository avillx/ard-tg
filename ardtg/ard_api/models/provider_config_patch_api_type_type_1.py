from enum import StrEnum


class ProviderConfigPatchApiTypeType1(StrEnum):
    OPENAI = "openai"

    def __str__(self) -> str:
        return str(self.value)
