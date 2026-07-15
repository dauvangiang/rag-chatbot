from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, Union, Sequence, Iterable
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy import select, BinaryExpression, ColumnElement, update
from sqlalchemy.orm import Session

from app.core.database import Base

ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class BaseService(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        """
        Base service with CRUD methods
        
        Args:
            model: The SQLAlchemy model class
        """
        self.model = model

    def get(self, db: Session, id: Any, *filters: Union[ColumnElement[bool], BinaryExpression]) -> Optional[ModelType]:
        """
        Get a record by ID
        """
        stmt = (
            select(self.model)
            .where(self.model.id == id, *filters)
        )
        return db.scalar(stmt)

    def create(self, db: Session, *, obj_in: CreateSchemaType, refresh: bool = True) -> ModelType:
        """
        Create a new record
        """
        try:
            obj_in_data = obj_in.model_dump(by_alias=False)
            db_obj = self.model(**obj_in_data)
            db.add(db_obj)
            db.flush()  # sinh id ngay tại đây
            if refresh:
                db.refresh(db_obj)

            return db_obj
        except:
            db.rollback()
            raise

    def create_multi(
            self,
            db: Session,
            *,
            objs_in: Iterable[CreateSchemaType] | List[CreateSchemaType],
            refresh: bool = False,
    ) -> List[ModelType]:
        """
        Save multiple records in one transaction
        """
        try:
            db_objs: List[ModelType] = []

            for obj_in in objs_in:
                obj_data = obj_in.model_dump(by_alias=False)
                db_obj = self.model(**obj_data)
                db.add(db_obj)
                db_objs.append(db_obj)

            db.flush()  # sinh ID cho toàn bộ object

            if refresh:
                for db_obj in db_objs:
                    db.refresh(db_obj)

            return db_objs

        except Exception:
            db.rollback()
            raise

    def update(self, db: Session, *, db_obj: ModelType, obj_in: Union[UpdateSchemaType, Dict[str, Any]], refresh: bool = False) -> ModelType:
        """
        Update a record
        """
        try:
            if isinstance(obj_in, dict):
                update_data = obj_in
            else:
                update_data = obj_in.model_dump(by_alias=False, exclude_unset=True)
            for field, value in update_data.items():
                if hasattr(db_obj, field):
                    setattr(db_obj, field, value)
            db.add(db_obj)
            db.flush()
            if refresh:
                db.refresh(db_obj)
            return db_obj
        except:
            db.rollback()
            raise

    def update_multi(
            self,
            db: Session,
            objs: Union[List[ModelType], Sequence[ModelType]],
            obj_in: Union[UpdateSchemaType, Dict[str, Any]],
            commit: bool = False, refresh: bool = False
    ) -> Any:
        """
        Update multiple records in one transaction
        """
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(by_alias=False, exclude_unset=True)

        for db_obj in objs:
            for field, value in update_data.items():
                setattr(db_obj, field, value)
            db.add(db_obj)

        if commit:
            try:
                db.commit()
            except Exception:
                db.rollback()
                raise
            if refresh:
                for db_obj in objs:
                    db.refresh(db_obj)

        return objs

    def remove(self, db: Session, *, id: int) -> ModelType:
        """
        Delete a record
        """
        obj = db.query(self.model).get(id)
        try:
            db.delete(obj)
        except:
            db.rollback()
            raise

        return obj

    def soft_delete(self, db: Session, *, filters):
        stmt = (
            update(self.model)
            .where(*filters)
            .values(deleted=True)
        )
        db.execute(stmt)
