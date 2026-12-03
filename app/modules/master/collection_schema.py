
from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------
# COLLECTION CREATE SCHEMA
# --------------------------------------------------

class CollectionCreate(BaseModel):

    code: str = Field(
        min_length=1,
        max_length=50
    )

    name: str = Field(
        min_length=1,
        max_length=100
    )

    is_active: bool = True


# --------------------------------------------------
# COLLECTION UPDATE SCHEMA
# --------------------------------------------------

class CollectionUpdate(BaseModel):

    code: str = Field(
        min_length=1,
        max_length=50
    )

    name: str = Field(
        min_length=1,
        max_length=100
    )


# --------------------------------------------------
# COLLECTION STATUS UPDATE SCHEMA
# --------------------------------------------------

class CollectionStatusUpdate(BaseModel):

    is_active: bool


# --------------------------------------------------
# COLLECTION RESPONSE SCHEMA
# --------------------------------------------------

class CollectionResponse(BaseModel):

    id: int
    code: str
    name: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
