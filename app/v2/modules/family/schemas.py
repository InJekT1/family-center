from pydantic import BaseModel, ConfigDict, Field, field_validator


class FamilyAdminTransfer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    member_id: int = Field(gt=0)



class FamilyPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=160)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Название семьи не может быть пустым")
        return value


class JoinFamilyPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invite_code: str = Field(min_length=4, max_length=80)
