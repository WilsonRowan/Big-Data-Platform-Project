from functools import wraps
from time import sleep
from typing import Callable, TypeVar, Any
from app.utils.logger import logger

F = TypeVar("F", bound=Callable[..., Any])

def retry(times: int = 3, delay: int = 2) -> Callable[[F], F]:
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as error:
                    logger.error(
                        f"Attempt {attempt} failed for {func.__name__}: {error}"
                    )
                    if attempt == times:
                        raise
                    sleep(delay)
        return wrapper  # type: ignore
    return decorator