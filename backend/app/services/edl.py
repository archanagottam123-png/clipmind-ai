def generate_edl(duration: float, removals: list[dict]) -> dict:
    keep_ranges = []
    cursor = 0.0
    for removal in sorted(removals, key=lambda item: item['start']):
        start = max(cursor, float(removal['start']))
        end = max(start, float(removal['end']))
        if end <= start:
            continue
        if start > cursor:
            keep_ranges.append({'start': round(cursor, 3), 'end': round(start, 3), 'operation': 'keep'})
        cursor = max(cursor, end)
    if cursor < duration:
        keep_ranges.append({'start': round(cursor, 3), 'end': round(duration, 3), 'operation': 'keep'})
    if not keep_ranges:
        keep_ranges = [{'start': 0.0, 'end': round(duration, 3), 'operation': 'keep'}]
    return {'version': '1.0', 'duration': round(duration, 3), 'timeline': keep_ranges}


def write_srt(words: list[dict], path) -> bool:
    if not words:
        return False

    def stamp(seconds: float) -> str:
        millis = int(round(seconds * 1000))
        hours, remainder = divmod(millis, 3600000)
        minutes, remainder = divmod(remainder, 60000)
        secs, ms = divmod(remainder, 1000)
        return f'{hours:02}:{minutes:02}:{secs:02},{ms:03}'

    lines = []
    line_words = []
    line_start = 0.0
    for index, word in enumerate(words, 1):
        if not line_words:
            line_start = word['start']
        line_words.append(word['text'])
        if len(line_words) >= 8 or word == words[-1]:
            lines.extend([str(len(lines) // 4 + 1), f'{stamp(line_start)} --> {stamp(word["end"])}', ' '.join(line_words), ''])
            line_words = []
    path.write_text('\n'.join(lines), encoding='utf-8')
    return True
