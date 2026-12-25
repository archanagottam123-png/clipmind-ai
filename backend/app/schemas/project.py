from datetime import datetime
from pydantic import BaseModel


class ProjectCreate(BaseModel):
    name: str
    instructions: str = ''


class MediaAssetOut(BaseModel):
    id: int
    filename: str
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    frame_rate: float | None = None
    file_size: int


class ProjectOut(BaseModel):
    id: str
    name: str
    instructions: str
    status: str
    created_at: datetime
    assets: list[MediaAssetOut] = []
