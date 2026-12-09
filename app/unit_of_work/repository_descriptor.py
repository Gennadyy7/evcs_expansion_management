from collections.abc import Callable
from typing import cast, overload

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger

logger = get_logger(__name__)


class RepositoryDescriptor[T]:
    def __init__(self, repo_factory: Callable[[AsyncSession], T]) -> None:
        self.repo_factory = repo_factory
        self.public_name = ''
        self.private_name = ''

    def __set_name__(self, owner: type, name: str) -> None:
        self.public_name = name
        self.private_name = f'_{name}'

    @overload
    def __get__(self, instance: None, owner: type) -> RepositoryDescriptor[T]: ...

    @overload
    def __get__(self, instance: object, owner: type) -> T: ...

    def __get__(
        self, instance: object | None, owner: type
    ) -> T | RepositoryDescriptor[T]:
        if instance is None:
            return self

        session: AsyncSession | None = getattr(instance, '_session', None)
        if session is None:
            logger.error(
                f'Attempted to access {self.public_name} repository '
                'outside of context manager block'
            )
            raise RuntimeError(
                'UnitOfWork context is not active. '
                'Access attributes inside an "async with" block.'
            )

        cached = getattr(instance, self.private_name, None)
        if cached is not None and getattr(cached, '_session', None) is session:
            return cast(T, cached)

        if cached is not None:
            logger.debug(
                f'Invalidating stale "{self.public_name}" repository cache: '
                'session changed since the previous context entry'
            )
        repo = self.repo_factory(session)
        setattr(instance, self.private_name, repo)
        return repo
