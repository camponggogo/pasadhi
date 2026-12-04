"""Command-line entry point for PASADHI's local work tools."""
import argparse
from pathlib import Path
import subprocess
import sys

from pasadhi.app import DESKTOP_VERSION, shared_ai, work_agent, work_media


def approve(path, diff):
    print(diff)
    if not sys.stdin.isatty():
        print(f'Edit skipped for {path}. Approval requires a terminal.', file=sys.stderr)
        return False
    return input(f'Apply {path}? [y/N] ').strip().lower() == 'y'


def main(argv=None):
    parser = argparse.ArgumentParser(prog='pasadhi-cli')
    parser.add_argument('--version', action='version', version=DESKTOP_VERSION)
    commands = parser.add_subparsers(dest='command', required=True)
    chat = commands.add_parser('chat', help='ask a local model or propose workspace edits')
    chat.add_argument('prompt')
    chat.add_argument('--model', required=True)
    chat.add_argument('--workspace', type=Path, default=Path.cwd())
    chat.add_argument('--image', type=Path, action='append', default=[])
    camera = commands.add_parser('camera', help='capture a camera frame')
    camera.add_argument('--device', required=True)
    camera.add_argument('output', type=Path)
    mic = commands.add_parser('record', help='record microphone audio as WAV')
    mic.add_argument('--device', required=True)
    mic.add_argument('--seconds', type=int, default=8)
    mic.add_argument('output', type=Path)
    speech = commands.add_parser('transcribe', help='transcribe audio locally')
    speech.add_argument('audio', type=Path)
    speech.add_argument('--model', type=Path, required=True)
    speech.add_argument('--whisper', default='whisper-cli')
    speech.add_argument('--language', default='auto')
    generate = commands.add_parser('generate', help='run a local ComfyUI image or video workflow')
    generate.add_argument('prompt')
    generate.add_argument('--workflow', type=Path, required=True)
    generate.add_argument('output', type=Path)
    clip = commands.add_parser('clip', help='encode a still image as a short MP4')
    clip.add_argument('image', type=Path)
    clip.add_argument('output', type=Path)
    clip.add_argument('--seconds', type=int, default=8)
    args = parser.parse_args(argv)
    try:
        if args.command == 'chat':
            result = shared_ai.run('ollama', lambda port: work_agent.chat(
                args.prompt, args.model, args.workspace, approve, images=args.image, port=port))
        elif args.command == 'camera':
            result = work_media.capture('camera', args.device, args.output)
        elif args.command == 'record':
            if args.output.suffix.lower() != '.wav':
                raise ValueError('Microphone output must use .wav')
            result = work_media.capture('mic', args.device, args.output, args.seconds)
        elif args.command == 'transcribe':
            result = work_media.transcribe(args.audio, args.model, args.whisper, args.language)
        elif args.command == 'generate':
            result = shared_ai.run('comfy', lambda port: work_media.generation(
                args.prompt, args.workflow, args.output, port))
        else:
            result = work_media.clip(args.image, args.output, args.seconds)
        print(result)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, subprocess.TimeoutExpired) as error:
        print(f'pasadhi-cli: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
