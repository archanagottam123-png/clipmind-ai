import json
import httpx


SYSTEM_PROMPT = 'You are an independent video editing strategist. Return valid JSON only. Never invent precise word timestamps.'


def deterministic_strategy(instructions: str, transcript: dict, analysis: dict) -> dict:
    return {
        'summary': 'Review the content, remove confirmed filler words and excessive pauses, then add readable subtitles.',
        'steps': [
            'Preserve the strongest opening and closing statements.',
            'Remove suggested filler words after user approval.',
            'Review pauses longer than 1.2 seconds instead of removing them automatically.',
            'Retain essential technical explanations.',
            'Generate modern subtitles and apply a subtle video finish.'
        ],
        'instructions': instructions,
        'proposed_removals': analysis['fillers'] + analysis['pauses'],
        'mode': 'deterministic'
    }


def create_strategy(instructions: str, transcript: dict, analysis: dict, api_key: str, model: str, base_url: str) -> dict:
    if not api_key:
        return deterministic_strategy(instructions, transcript, analysis)
    prompt = json.dumps({'instructions': instructions, 'transcript': transcript, 'analysis': analysis})
    response = httpx.post(
        f'{base_url.rstrip("/")}/chat/completions',
        headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
        json={'model': model, 'response_format': {'type': 'json_object'}, 'messages': [{'role': 'system', 'content': SYSTEM_PROMPT}, {'role': 'user', 'content': prompt}]},
        timeout=60,
    )
    response.raise_for_status()
    content = response.json()['choices'][0]['message']['content']
    result = json.loads(content)
    result['mode'] = 'llm'
    return result
