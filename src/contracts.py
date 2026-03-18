from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from datetime import datetime, timezone


@dataclass
class Discovery:
    url: str
    source_type: str
    source_name: str
    parent_url: Optional[str] = None
    status_code: Optional[int] = None
    content_type: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    discovered_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class PageArtifact:
    url: str
    source_name: str
    html: Optional[str] = None
    text: Optional[str] = None
    status_code: Optional[int] = None
    headers: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Finding:
    url: str
    finding_type: str
    content: str
    source: str
    confidence: str = "medium"
    metadata: Dict[str, Any] = field(default_factory=dict)