import json
import subprocess
from pathlib import Path


def ffprobe_metadata(path: Path) -> dict:
    command = [
        'ffprobe', '-v', 'error', '-print_format', 'json', '-show_format', '-show_streams', str(path)
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    video = next((s for s in data.get('streams', []) if s.get('codec_type') == 'video'), {})
    audio = next((s for s in data.get('streams', []) if s.get('codec_type') == 'audio'), {})
    fps = 0.0
    try:
        fps_text = video.get('avg_frame_rate', '0/1')
        num, den = map(int, fps_text.split('/'))
        fps = num / den if den else 0.0
    except (ValueError, AttributeError):
        pass
    return {
        'duration': float(data.get('format', {}).get('duration', 0)),
        'width': video.get('width'),
        'height': video.get('height'),
        'frame_rate': fps,
        'video_codec': video.get('codec_name'),
        'audio_codec': audio.get('codec_name'),
        'audio_channels': audio.get('channels'),
        'sample_rate': audio.get('sample_rate'),
        'file_size': int(data.get('format', {}).get('size', path.stat().st_size)),
    }


def extract_audio(source: Path, destination: Path) -> bool:
    destination.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([
        'ffmpeg', '-y', '-i', str(source), '-map', '0:a:0?', '-vn', '-ac', '1', '-ar', '16000', str(destination)
    ], capture_output=True, text=True)
    return result.returncode == 0 and destination.exists() and destination.stat().st_size > 44


def render_edl(source: Path, destination: Path, segments: list[dict], subtitles: Path | None = None) -> bool:
    if not segments:
        return False
    filters = []
    concat_inputs = []
    for index, segment in enumerate(segments):
        start = max(0.0, float(segment['start']))
        end = max(start, float(segment['end']))
        filters.append(f'[{index}:v]trim=start={start}:end={end},setpts=PTS-STARTPTS[v{index}]')
        filters.append(f'[{index}:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{index}]')
        concat_inputs.append(f'[v{index}][a{index}]')
    filter_complex = ';'.join(filters + [f"{''.join(concat_inputs)}concat=n={len(segments)}:v=1:a=1[outv][outa]"])
    command = ['ffmpeg', '-y']
    for _ in segments:
        command.extend(['-i', str(source)])
    command.extend(['-filter_complex', filter_complex, '-map', '[outv]', '-map', '[outa]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-c:a', 'aac', '-b:a', '192k'])
    if subtitles:
        command.extend(['-vf', f"subtitles={subtitles}"])
    command.append(str(destination))
    result = subprocess.run(command, capture_output=True, text=True)
    return result.returncode == 0
