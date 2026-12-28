from pydantic import BaseModel, ConfigDict, Field


class WorkspaceAccessCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=120)
    can_shopping: bool = False
    can_recipes: bool = False
    can_finance: bool = False
    can_tasks: bool = False
    can_auto: bool = False
    can_home: bool = False
    can_health: bool = False
    can_chat: bool = False


class WorkspaceAccessUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    can_shopping: bool
    can_recipes: bool
    can_finance: bool
    can_tasks: bool
    can_auto: bool
    can_home: bool
    can_health: bool
    can_chat: bool
