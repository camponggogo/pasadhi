"""Private, per-workspace lexical vector retrieval for isolated Work chat."""
from collections import Counter
from hashlib import blake2s, sha256
import json
import math
from pathlib import Path
import re
import subprocess

from . import core_runtime, identity, work_fleet


def vector(text):
    # Character trigrams work for both spaced text and Thai.
    text = re.sub(r'\s+', ' ', text.casefold().strip())
    return Counter(blake2s(text[i:i + 3].encode(), digest_size=8).hexdigest()
                   for i in range(max(0, len(text) - 2)))


def similarity(left, right):
    scale = math.sqrt(sum(x*x for x in left.values()) * sum(y*y for y in right.values()))
    return sum(value * right.get(key, 0) for key, value in left.items()) / scale if scale else 0.0


class Memory:
    def __init__(self, configuration, workspace):
        self.folder = configuration / 'private-chat-memory'
        self.folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        if self.folder.is_symlink() or getattr(self.folder, 'is_junction', lambda: False)():
            raise ValueError('Private memory directory must be local and unlinked')
        self.key = self.folder / 'recipient'
        namespace = str(workspace.resolve(strict=True))
        self.archive = self.folder / (sha256(namespace.encode()).hexdigest() + '.psdi')
        self.public = self.key.with_suffix('.public')
        self.private = self.key.with_suffix('.private')
        if any(path.is_symlink() for path in (self.public, self.private, self.archive)):
            raise ValueError('Private memory files must be unlinked')
        if not self.public.exists() and not self.private.exists() and not self.archive.exists():
            self.command('init', self.key)
            identity._harden(self.private)
        if not (self.public.is_file() and self.private.is_file()):
            raise ValueError('Private memory key pair is missing')
        self.entries = (json.loads(self.command('memory-read', self.private, '-input', self.archive))
                        if self.archive.exists() else [])

    @staticmethod
    def command(mode, key, *args, data=None):
        result = subprocess.run([work_fleet.pqc_binary(), '-vault', mode, '-key', str(key),
                                 *map(str, args)], input=data, capture_output=True, timeout=20,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode:
            raise ValueError('Private chat memory could not be opened or saved')
        return result.stdout

    def recall(self, prompt):
        if not self.entries:
            return []
        # Prefer RAM-only Rust Bit-Sliced Ternary (512-trit POPCNT) recall when available.
        try:
            candidates = [row['text'] for row in self.entries]
            trit_res = core_runtime.trit_recall(prompt, candidates, top_k=3, threshold=0.20)
            if trit_res is not None and isinstance(trit_res.get('matches'), list):
                hits = [self.entries[item['index']]['text'] for item in trit_res['matches']
                        if 0 <= item.get('index', -1) < len(self.entries)]
                if hits:
                    return hits
        except (OSError, RuntimeError, ValueError, KeyError, TypeError):
            pass
        query = vector(prompt[:3000])
        ranked = sorted(((similarity(query, row['vector']), row) for row in self.entries),
                        key=lambda item: item[0], reverse=True)
        return [row['text'] for score, row in ranked[:3] if score >= .20]

    def clear(self):
        if self.archive.exists():
            self.command('memory-write', self.public, '-input', self.archive, data=b'[]')

    def remember(self, prompt, response):
        text = f'User: {prompt[:1600]}\nAssistant: {response[:1600]}'
        # Index the prompt. Keep the index and text together under encryption.
        entry = {'vector': vector(prompt[:750]), 'text': text}
        entries = (self.entries + [entry])[-32:]
        data = json.dumps(entries, ensure_ascii=False, separators=(',', ':')).encode()
        self.command('memory-write', self.public, '-input', self.archive, data=data)
