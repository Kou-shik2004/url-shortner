from typing import Literal

from pydantic import BaseModel

DependencyStatus = Literal["ok", "down"]


class HealthResponse(BaseModel):
    postgres: DependencyStatus
    redis: DependencyStatus
