from pydantic import BaseModel, ConfigDict, Field


class FamilyPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=160)


class JoinFamilyPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invite_code: str = Field(min_length=4, max_length=80)
