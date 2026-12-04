"""Capture, transcription and generation using local programs and ComfyUI."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import copy
from urllib.parse import urlencode

from pasadhi.app.work_agent import IMAGE_EXTENSIONS, local_request
from pasadhi.app import shared_ai, work_presets


VIDEO_EXTENSIONS = {'.mp4', '.webm', '.mov', '.gif'}


def run(program, *arguments, timeout=180):
    result = subprocess.run((program, *map(str, arguments)), capture_output=True,
                            stdin=subprocess.DEVNULL, text=True, encoding='utf-8',
                            errors='replace', timeout=timeout,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if result.returncode:
        raise RuntimeError(result.stderr[-3000:] or f'{program} exited {result.returncode}')
    return result


def capture(kind, device, output, seconds=8):
    if not device.strip() or not 1 <= seconds <= 60:
        raise ValueError('Enter a capture device and duration from 1 to 60 seconds')
    if kind == 'camera' and output.suffix.lower() not in {'.jpg', '.jpeg', '.png'}:
        raise ValueError('Camera output must be a JPG or PNG file')
    if sys.platform == 'win32':
        source = ('-f', 'dshow', '-i', ('audio=' if kind == 'mic' else 'video=') + device)
    elif sys.platform == 'darwin':
        source = ('-f', 'avfoundation', '-i', ':' + device if kind == 'mic' else device + ':none')
    else:
        source = ('-f', 'pulse' if kind == 'mic' else 'v4l2', '-i', device)
    settings = ('-t', seconds, '-ac', 1, '-ar', 16000, '-c:a', 'pcm_s16le') if kind == 'mic' else (
        '-frames:v', 1, '-update', 1)
    run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
        *source, *settings, output, timeout=seconds + 30)
    return output


def transcribe(audio, model, executable='whisper-cli', language='auto'):
    if not model.is_file():
        raise ValueError('Select a local whisper.cpp GGML model file')
    if not audio.is_file():
        raise ValueError('Select a local audio file')
    with tempfile.TemporaryDirectory(prefix='pasadhi-asr-') as directory:
        wav = Path(directory) / 'audio.wav'
        result = Path(directory) / 'transcript'
        run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
            '-protocol_whitelist', 'file,pipe', '-i', audio,
            '-t', 120, '-ac', 1, '-ar', 16000, '-c:a', 'pcm_s16le', wav)
        shared_ai.run_program(executable, '-m', model.resolve(), '-f', wav, '-l', language,
                              '-otxt', '-of', result, '-ng')
        return result.with_suffix('.txt').read_text(encoding='utf-8').strip()


def clip(image, output, seconds):
    if (not image.is_file() or image.suffix.lower() not in IMAGE_EXTENSIONS
            or output.suffix.lower() != '.mp4' or not 1 <= seconds <= 60):
        raise ValueError('Provide a still image, an MP4 destination and 1–60 seconds')
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(prefix='pasadhi-clip-') as directory:
        result = Path(directory) / 'clip.mp4'
        run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-loop', 1,
            '-protocol_whitelist', 'file,pipe', '-i', image,
            '-t', seconds, '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', '-r', 24, '-c:v',
            'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', result)
        with result.open('rb') as source, output.open('xb') as target:
            shutil.copyfileobj(source, target)
    return output


def generation(prompt, workflow, output, port=8188, status=print):
    if not prompt.strip() or not output.suffix.lower() in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS:
        raise ValueError('Enter a prompt and choose a supported image or video output')
    if output.exists():
        raise FileExistsError(output)
    graph = copy.deepcopy(workflow) if isinstance(workflow, dict) else json.loads(
        workflow.read_text(encoding='utf-8-sig'))
    changed = False
    for node in graph.values():
        for field, value in node['inputs'].items():
            if value == '{{PASADHI_PROMPT}}':
                node['inputs'][field] = prompt
                changed = True
    if not changed:
        raise ValueError('Set a text input in the ComfyUI API workflow to {{PASADHI_PROMPT}}')
    nodes = json.loads(local_request(port, '/object_info', timeout=30))
    if isinstance(workflow, dict):
        missing = work_presets.missing_requirements(graph, nodes)
        if missing:
            raise RuntimeError('Missing from local ComfyUI: ' + ', '.join(missing))
    if any(nodes.get(node['class_type'], {}).get('api_node') is True for node in graph.values()):
        raise ValueError('ComfyUI API nodes are disabled. Select a workflow with local nodes.')
    submitted = json.loads(local_request(port, '/prompt', {'prompt': graph}, timeout=30))
    prompt_id = str(submitted['prompt_id'])
    if not prompt_id or any(c not in '0123456789abcdef-' for c in prompt_id.lower()):
        raise RuntimeError('Invalid local ComfyUI prompt ID')
    status(f'ComfyUI queued · {prompt_id}')
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline:
        record = json.loads(local_request(port, '/history/' + prompt_id, timeout=15)).get(prompt_id)
        if record:
            if record.get('status', {}).get('status_str') == 'error':
                raise RuntimeError('ComfyUI job failed; see the local ComfyUI console')
            for node in record.get('outputs', {}).values():
                for key in ('images', 'gifs', 'videos', 'video'):
                    for item in node.get(key, []):
                        if Path(item['filename']).suffix.lower() == output.suffix.lower():
                            query = urlencode({k: item[k] for k in ('filename', 'subfolder', 'type') if k in item})
                            data = local_request(port, '/view?' + query, timeout=60, limit=256 * 1024 * 1024)
                            with output.open('xb') as handle:
                                handle.write(data)
                            return output
            raise RuntimeError('Workflow completed without a saved result matching the output extension')
        time.sleep(2)
    raise TimeoutError('ComfyUI has not returned a result after 15 minutes')
