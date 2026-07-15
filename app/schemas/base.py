from typing import Generic, TypeVar, Optional, List
from pydantic import BaseModel, ConfigDict, model_serializer
from pydantic.alias_generators import to_camel

T = TypeVar("T")


class BaseResponse(BaseModel, Generic[T]):
    code: int = 200
    data: Optional[T] = None
    message: str = "success"
    description: Optional[str] = None
    error: Optional[str] = None
    total: Optional[int] = None
    skip: Optional[int] = None
    limit: Optional[int] = None

    @model_serializer
    def serialize(self):
        return {k: v for k, v in self.__dict__.items() if v is not None}


class BaseSchema(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )


class IdsRequest(BaseSchema):
    ids: List[int]
