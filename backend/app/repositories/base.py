"""
Base repository with generic CRUD operations.

Provides a reusable base class for data access layer with common
database operations implemented using async SQLAlchemy.
"""

from typing import Any, Generic, TypeVar

from sqlalchemy import Select, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import Base

# Type variables for generic repository
ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType")
UpdateSchemaType = TypeVar("UpdateSchemaType")


class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """
    Generic repository base class for CRUD operations.

    Provides async database operations for any SQLAlchemy model.
    Subclasses can extend or override methods for specific business logic.

    Type Parameters:
        ModelType: The SQLAlchemy model class
        CreateSchemaType: Pydantic schema for create operations
        UpdateSchemaType: Pydantic schema for update operations

    Usage:
        class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
            def __init__(self, session: AsyncSession):
                super().__init__(User, session)

            async def get_by_email(self, email: str) -> User | None:
                return await self.get_by_field("email", email)
    """

    def __init__(self, model: type[ModelType], session: AsyncSession) -> None:
        """
        Initialize repository with model class and database session.

        Args:
            model: The SQLAlchemy model class for this repository.
            session: Async database session for executing queries.
        """
        self.model = model
        self.session = session

    async def get(self, id: int) -> ModelType | None:
        """
        Get a single record by primary key.

        Args:
            id: The primary key value.

        Returns:
            The model instance if found, None otherwise.
        """
        result = await self.session.execute(select(self.model).where(self.model.id == id))
        return result.scalar_one_or_none()

    async def get_by_field(self, field: str, value: Any) -> ModelType | None:
        """
        Get a single record by a specific field value.

        Args:
            field: The field/column name to filter by.
            value: The value to match.

        Returns:
            The first matching model instance, or None.
        """
        column = getattr(self.model, field, None)
        if column is None:
            raise AttributeError(f"Model {self.model.__name__} has no attribute '{field}'")

        result = await self.session.execute(select(self.model).where(column == value))
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        order_by: str | None = None,
        order_desc: bool = True,
    ) -> list[ModelType]:
        """
        Get multiple records with pagination.

        Args:
            skip: Number of records to skip (offset).
            limit: Maximum number of records to return.
            order_by: Field name to order by.
            order_desc: Whether to order descending (default True).

        Returns:
            List of model instances.
        """
        query = select(self.model)

        if order_by:
            column = getattr(self.model, order_by, None)
            if column is not None:
                query = query.order_by(column.desc() if order_desc else column.asc())

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_ids(self, ids: list[int]) -> list[ModelType]:
        """
        Get multiple records by their primary keys.

        Args:
            ids: List of primary key values.

        Returns:
            List of matching model instances.
        """
        if not ids:
            return []

        result = await self.session.execute(select(self.model).where(self.model.id.in_(ids)))
        return list(result.scalars().all())

    async def create(self, obj_in: CreateSchemaType) -> ModelType:
        """
        Create a new record.

        Args:
            obj_in: Pydantic schema with creation data.

        Returns:
            The created model instance.
        """
        if hasattr(obj_in, "model_dump"):
            obj_data = obj_in.model_dump(exclude_unset=True)
        else:
            obj_data = dict(obj_in)

        db_obj = self.model(**obj_data)
        self.session.add(db_obj)
        await self.session.flush()
        await self.session.refresh(db_obj)
        return db_obj

    async def create_with_data(self, **kwargs: Any) -> ModelType:
        """
        Create a new record with keyword arguments.

        Args:
            **kwargs: Field values for the new record.

        Returns:
            The created model instance.
        """
        db_obj = self.model(**kwargs)
        self.session.add(db_obj)
        await self.session.flush()
        await self.session.refresh(db_obj)
        return db_obj

    async def update(
        self,
        db_obj: ModelType,
        obj_in: UpdateSchemaType | dict[str, Any],
    ) -> ModelType:
        """
        Update an existing record.

        Args:
            db_obj: The existing model instance to update.
            obj_in: Pydantic schema or dict with update data.

        Returns:
            The updated model instance.
        """
        if hasattr(obj_in, "model_dump"):
            update_data = obj_in.model_dump(exclude_unset=True)
        elif isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = dict(obj_in)

        for field, value in update_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)

        self.session.add(db_obj)
        await self.session.flush()
        await self.session.refresh(db_obj)
        return db_obj

    async def update_by_id(
        self,
        id: int,
        obj_in: UpdateSchemaType | dict[str, Any],
    ) -> ModelType | None:
        """
        Update a record by primary key.

        Args:
            id: The primary key of the record to update.
            obj_in: Pydantic schema or dict with update data.

        Returns:
            The updated model instance, or None if not found.
        """
        db_obj = await self.get(id)
        if db_obj is None:
            return None
        return await self.update(db_obj, obj_in)

    async def update_many(
        self,
        filters: dict[str, Any],
        values: dict[str, Any],
    ) -> int:
        """
        Update multiple records matching filters.

        Args:
            filters: Dictionary of field-value pairs to filter by.
            values: Dictionary of field-value pairs to update.

        Returns:
            Number of records updated.
        """
        query = update(self.model)

        for field, value in filters.items():
            column = getattr(self.model, field, None)
            if column is not None:
                query = query.where(column == value)

        query = query.values(**values)
        result = await self.session.execute(query)
        return result.rowcount

    async def delete(self, id: int) -> bool:
        """
        Delete a record by primary key.

        Args:
            id: The primary key of the record to delete.

        Returns:
            True if record was deleted, False if not found.
        """
        result = await self.session.execute(delete(self.model).where(self.model.id == id))
        return result.rowcount > 0

    async def delete_obj(self, db_obj: ModelType) -> None:
        """
        Delete an existing model instance.

        Args:
            db_obj: The model instance to delete.
        """
        await self.session.delete(db_obj)
        await self.session.flush()

    async def soft_delete(self, id: int) -> ModelType | None:
        """
        Soft delete a record by setting is_deleted flag.

        Args:
            id: The primary key of the record.

        Returns:
            The updated model instance, or None if not found.

        Raises:
            AttributeError: If model doesn't have is_deleted field.
        """
        if not hasattr(self.model, "is_deleted"):
            raise AttributeError(f"Model {self.model.__name__} does not support soft delete")

        db_obj = await self.get(id)
        if db_obj is None:
            return None

        db_obj.is_deleted = True
        self.session.add(db_obj)
        await self.session.flush()
        await self.session.refresh(db_obj)
        return db_obj

    async def count(self, filters: dict[str, Any] | None = None) -> int:
        """
        Count records matching optional filters.

        Args:
            filters: Optional dictionary of field-value pairs to filter by.

        Returns:
            The count of matching records.
        """
        query = select(func.count()).select_from(self.model)

        if filters:
            for field, value in filters.items():
                column = getattr(self.model, field, None)
                if column is not None:
                    query = query.where(column == value)

        result = await self.session.execute(query)
        return result.scalar() or 0

    async def exists(self, id: int) -> bool:
        """
        Check if a record exists by primary key.

        Args:
            id: The primary key value.

        Returns:
            True if record exists, False otherwise.
        """
        result = await self.session.execute(
            select(func.count()).select_from(self.model).where(self.model.id == id)
        )
        count = result.scalar() or 0
        return count > 0

    async def exists_by_field(self, field: str, value: Any) -> bool:
        """
        Check if a record exists by field value.

        Args:
            field: The field name to check.
            value: The value to match.

        Returns:
            True if a matching record exists.
        """
        column = getattr(self.model, field, None)
        if column is None:
            raise AttributeError(f"Model {self.model.__name__} has no attribute '{field}'")

        result = await self.session.execute(
            select(func.count()).select_from(self.model).where(column == value)
        )
        count = result.scalar() or 0
        return count > 0

    def _build_query(
        self,
        base_query: Select[tuple[ModelType]],
        filters: dict[str, Any] | None = None,
        order_by: str | None = None,
        order_desc: bool = True,
    ) -> Select[tuple[ModelType]]:
        """
        Build a query with optional filters and ordering.

        Args:
            base_query: The base select query.
            filters: Optional dictionary of field-value pairs to filter by.
            order_by: Optional field name to order by.
            order_desc: Whether to order descending.

        Returns:
            The modified query.
        """
        query = base_query

        if filters:
            for field, value in filters.items():
                column = getattr(self.model, field, None)
                if column is not None:
                    if isinstance(value, list):
                        query = query.where(column.in_(value))
                    else:
                        query = query.where(column == value)

        if order_by:
            column = getattr(self.model, order_by, None)
            if column is not None:
                query = query.order_by(column.desc() if order_desc else column.asc())

        return query

    async def find_by_filters(
        self,
        filters: dict[str, Any],
        *,
        skip: int = 0,
        limit: int = 100,
        order_by: str | None = None,
        order_desc: bool = True,
    ) -> list[ModelType]:
        """
        Find records matching filter criteria.

        Args:
            filters: Dictionary of field-value pairs to filter by.
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            order_by: Optional field name to order by.
            order_desc: Whether to order descending.

        Returns:
            List of matching model instances.
        """
        query = self._build_query(
            select(self.model),
            filters=filters,
            order_by=order_by,
            order_desc=order_desc,
        )
        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def find_one_by_filters(
        self,
        filters: dict[str, Any],
    ) -> ModelType | None:
        """
        Find a single record matching filter criteria.

        Args:
            filters: Dictionary of field-value pairs to filter by.

        Returns:
            The first matching model instance, or None.
        """
        query = self._build_query(select(self.model), filters=filters)
        result = await self.session.execute(query.limit(1))
        return result.scalar_one_or_none()
