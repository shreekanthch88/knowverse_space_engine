"""Abstract interface shared by local and optional cloud render adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, ConfigDict


class AdapterStatus(BaseModel):
    """Status report for a rendering backend adapter."""

    model_config = ConfigDict(extra="forbid")

    adapter_id: str
    is_cloud: bool
    enabled: bool
    available: bool
    requires_approval: bool = False
    message: str
    details: dict[str, Any] = {}


class RenderBackendAdapter(ABC):
    """Common contract keeping local, Blender, and cloud renderers replaceable."""

    adapter_id: str
    is_cloud: bool

    @abstractmethod
    def status(self) -> AdapterStatus:
        """Report honest availability and configuration status."""

    @abstractmethod
    def execute_job(self, job: dict[str, Any]) -> dict[str, Any]:
        """Execute a validated render job payload or raise KnowverseError."""
