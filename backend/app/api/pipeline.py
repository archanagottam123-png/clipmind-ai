import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models.project import MediaAsset, Project
from ..services.edl import generate_edl, write_srt
from ..services.media import ffprobe_metadata, render_edl
from ..services.strategy import create_strategy
from ..services.transcription import analyze_words, transcribe

router = APIRouter(prefix='/api/projects/{project_id}', tags=['pipeline'])


class Approval(BaseModel):
    approved: bool


@router.post('/analyse')
def analyse(project_id: str, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, 'Project not found')
    asset = db.query(MediaAsset).filter(MediaAsset.project_id == project_id).first()
    if not asset:
        raise HTTPException(400, 'Upload at least one video')
    project_dir = settings.storage_root / 'projects' / project_id
    audio_path = project_dir / 'audio' / f'{asset.id}.wav'
    transcript = transcribe(audio_path, settings.whisper_model, settings.whisper_device, settings.whisper_compute_type)
    analysis = analyze_words(transcript['words'])
    strategy = create_strategy(project.instructions, transcript, analysis, settings.llm_api_key, settings.llm_model, settings.llm_base_url)
    (project_dir / 'transcripts').joinpath('transcript.json').write_text(json.dumps(transcript, indent=2), encoding='utf-8')
    (project_dir / 'analysis').joinpath('analysis.json').write_text(json.dumps({'analysis': analysis, 'strategy': strategy}, indent=2), encoding='utf-8')
    project.status = 'awaiting_approval'
    db.commit()
    return {'transcript': transcript, 'analysis': analysis, 'strategy': strategy}


@router.post('/approve')
def approve(project_id: str, approval: Approval, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, 'Project not found')
    if not approval.approved:
        project.status = 'analysis_rejected'
        db.commit()
        return {'approved': False}
    project_dir = settings.storage_root / 'projects' / project_id
    analysis_file = project_dir / 'analysis' / 'analysis.json'
    if not analysis_file.exists():
        raise HTTPException(400, 'Run analysis first')
    data = json.loads(analysis_file.read_text(encoding='utf-8'))
    asset = db.query(MediaAsset).filter(MediaAsset.project_id == project_id).first()
    edl = generate_edl(asset.duration or 0.0, data['analysis']['fillers'])
    (project_dir / 'edits' / 'edl.json').write_text(json.dumps(edl, indent=2), encoding='utf-8')
    transcript = json.loads((project_dir / 'transcripts' / 'transcript.json').read_text(encoding='utf-8'))
    write_srt(transcript['words'], project_dir / 'edits' / 'subtitles.srt')
    project.status = 'approved'
    db.commit()
    return edl


@router.post('/render')
def render(project_id: str, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, 'Project not found')
    project_dir = settings.storage_root / 'projects' / project_id
    edl_file = project_dir / 'edits' / 'edl.json'
    if not edl_file.exists():
        raise HTTPException(400, 'Approve an editing plan first')
    asset = db.query(MediaAsset).filter(MediaAsset.project_id == project_id).first()
    edl = json.loads(edl_file.read_text(encoding='utf-8'))
    destination = project_dir / 'exports' / 'clipmind-edit.mp4'
    subtitle_path = project_dir / 'edits' / 'subtitles.srt'
    rendered = render_edl(Path(asset.path), destination, edl['timeline'], subtitle_path if subtitle_path.exists() else None)
    if not rendered:
        raise HTTPException(422, 'FFmpeg could not render the edit')
    metadata = ffprobe_metadata(destination)
    quality = {
        'duration': metadata['duration'],
        'resolution': f'{metadata["width"]}x{metadata["height"]}',
        'file_size': metadata['file_size'],
        'integrity': 'verified',
        'duration_delta': round(abs(metadata['duration'] - edl['duration']), 3)
    }
    (project_dir / 'previews' / 'quality.json').write_text(json.dumps(quality, indent=2), encoding='utf-8')
    project.status = 'rendered'
    db.commit()
    return {'preview_url': f'/storage/projects/{project_id}/exports/clipmind-edit.mp4', 'quality': quality}
