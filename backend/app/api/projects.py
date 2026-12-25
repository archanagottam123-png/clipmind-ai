import json
import shutil
import subprocess
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models.project import MediaAsset, Project
from ..services.media import extract_audio, ffprobe_metadata

router = APIRouter(prefix='/api/projects', tags=['projects'])
ALLOWED_EXTENSIONS = {'.mp4', '.mov', '.mkv', '.webm'}


@router.post('', status_code=201)
async def create_project(name: str = Form(...), instructions: str = Form(''), db: Session = Depends(get_db)):
    project_id = str(uuid.uuid4())
    project_dir = settings.storage_root / 'projects' / project_id
    for directory in ('originals', 'audio', 'transcripts', 'analysis', 'edits', 'previews', 'exports'):
        (project_dir / directory).mkdir(parents=True, exist_ok=True)
    project = Project(id=project_id, name=name, instructions=instructions)
    db.add(project)
    db.commit()
    return {'id': project_id, 'name': name, 'instructions': instructions, 'status': 'created', 'assets': []}


@router.post('/{project_id}/videos')
async def upload_videos(project_id: str, files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, 'Project not found')
    originals = settings.storage_root / 'projects' / project_id / 'originals'
    originals.mkdir(parents=True, exist_ok=True)
    assets = []
    for upload in files:
        suffix = Path(upload.filename or '').suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            raise HTTPException(400, f'Unsupported file type: {suffix}')
        stored_name = f'{uuid.uuid4().hex}{suffix}'
        destination = originals / stored_name
        with destination.open('wb') as output:
            shutil.copyfileobj(upload.file, output)
        if destination.stat().st_size > 10 * 1024 * 1024 * 1024:
            destination.unlink()
            raise HTTPException(413, 'Video exceeds 10 GB limit')
        try:
            metadata = ffprobe_metadata(destination)
        except (subprocess.SubprocessError, json.JSONDecodeError, FileNotFoundError):
            destination.unlink()
            raise HTTPException(422, f'Could not inspect {upload.filename}')
        asset = MediaAsset(project_id=project_id, filename=upload.filename or stored_name, path=str(destination), duration=metadata['duration'], width=metadata['width'], height=metadata['height'], frame_rate=metadata['frame_rate'], file_size=metadata['file_size'])
        db.add(asset)
        db.flush()
        audio_path = settings.storage_root / 'projects' / project_id / 'audio' / f'{asset.id}.wav'
        extract_audio(destination, audio_path)
        assets.append({'id': asset.id, 'filename': asset.filename, 'duration': asset.duration, 'width': asset.width, 'height': asset.height, 'frame_rate': asset.frame_rate, 'file_size': asset.file_size})
    project.status = 'uploaded'
    db.commit()
    return {'project_id': project_id, 'assets': assets}


@router.get('/{project_id}')
def get_project(project_id: str, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, 'Project not found')
    assets = db.query(MediaAsset).filter(MediaAsset.project_id == project_id).all()
    return {'id': project.id, 'name': project.name, 'instructions': project.instructions, 'status': project.status, 'assets': [{'id': a.id, 'filename': a.filename, 'duration': a.duration, 'width': a.width, 'height': a.height, 'frame_rate': a.frame_rate, 'file_size': a.file_size} for a in assets]}


@router.get('')
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return [{'id': p.id, 'name': p.name, 'instructions': p.instructions, 'status': p.status, 'created_at': p.created_at} for p in projects]
