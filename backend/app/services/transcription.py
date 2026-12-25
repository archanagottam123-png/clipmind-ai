from pathlib import Path


def transcribe(audio_path: Path, model_name: str = 'small', device: str = 'cpu', compute_type: str = 'int8') -> dict:
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(model_name, device=device, compute_type=compute_type)
        segments, info = model.transcribe(str(audio_path), word_timestamps=True, vad_filter=True)
        words = []
        for segment in segments:
            if segment.words:
                for word in segment.words:
                    text = word.word.strip()
                    if text:
                        words.append({'start': round(word.start, 3), 'end': round(word.end, 3), 'text': text, 'timing': 'precise', 'type': 'speech'})
            else:
                words.append({'start': round(segment.start, 3), 'end': round(segment.end, 3), 'text': segment.text.strip(), 'timing': 'approximate', 'type': 'speech'})
        return {'language': info.language, 'language_probability': info.language_probability, 'words': words}
    except (ImportError, OSError) as exc:
        return {'language': 'unknown', 'language_probability': 0, 'words': [], 'warning': f'faster-whisper unavailable: {exc}'}


FILLERS = {'um', 'umm', 'uh', 'uhh', 'er', 'ah', 'you know', 'like'}


def analyze_words(words: list[dict], silence_threshold: float = 1.2) -> dict:
    filler_words = []
    pauses = []
    cleaned = []
    previous_end = None
    for word in words:
        if previous_end is not None:
            gap = word['start'] - previous_end
            if gap >= silence_threshold:
                pauses.append({'start': round(previous_end, 3), 'end': round(word['start'], 3), 'duration': round(gap, 3), 'suggested_action': 'review_pause'})
        text = word['text'].lower().strip('.,!?')
        if text in FILLERS:
            filler_words.append({**word, 'suggested_action': 'remove'})
        else:
            cleaned.append(word)
        previous_end = word['end']

    text_counts = {}
    for word in cleaned:
        text_counts[word['text'].lower()] = text_counts.get(word['text'].lower(), 0) + 1
    repeated = [word for word, count in text_counts.items() if count >= 4]
    return {'fillers': filler_words, 'pauses': pauses, 'repeated_terms': repeated, 'word_count': len(cleaned)}
