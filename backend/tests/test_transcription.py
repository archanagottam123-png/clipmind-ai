from app.services.transcription import analyze_words


def test_filler_and_pause_detection():
    words = [
        {'start': 0.0, 'end': 0.2, 'text': 'Hello', 'timing': 'precise'},
        {'start': 0.8, 'end': 1.0, 'text': 'umm', 'timing': 'precise'},
        {'start': 3.0, 'end': 3.4, 'text': 'world', 'timing': 'precise'},
    ]
    result = analyze_words(words, silence_threshold=1.2)
    assert len(result['fillers']) == 1
    assert len(result['pauses']) == 1
