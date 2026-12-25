"""Generate/refresh the PQC-encrypted and signed local AI Model catalog (`ai_model_list.csv`).

Sources cross-referenced:
  - https://traictory.com/model-list
  - https://benchlm.ai/
  - https://models.dev/
  - Verified pullable open-weight tags on https://ollama.com/ and https://huggingface.co/

Usage:
  python scripts/sync_ai_models.py               # Sign & seal curated + verified catalog
  python scripts/sync_ai_models.py --bump-seq    # Increment catalog_seq for GitHub push
"""
from __future__ import annotations

import argparse
import base64
import csv
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.request

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]

# Curated & live-verified open-weight local models across every major lab (no :cloud models!)
MODELS = [
    # --- PASADHI Official Flagship (Always #1) ---
    ('pasadhi/pasadhi-v1', 'PASADHI v1 (Official · 270M)', 'PASADHI / Campong Innovation', 'PASADHI', 0.27, 0.3, '292 MB', 1, 1.0, 1.5, 4, 32, False, True, False, False, 'ollama.com,models.dev', 'https://ollama.com/pasadhi/pasadhi-v1'),

    # --- Edge / Laptop (0.3 GB - 3.5 GB) ---
    ('gemma3:270m', 'Gemma 3 (270M)', 'Google', 'Edge', 0.27, 0.3, '292 MB', 1, 1.0, 1.5, 4, 32, False, False, False, False, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/gemma3:270m'),
    ('qwen3:0.6b', 'Qwen 3 (0.6B)', 'Alibaba Qwen', 'Edge', 0.6, 0.5, '523 MB', 2, 1.2, 2.0, 6, 32, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3:0.6b'),
    ('gemma3:1b', 'Gemma 3 (1B)', 'Google', 'Edge', 1.0, 0.8, '806 MB', 2, 1.5, 2.0, 8, 32, False, False, False, False, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/gemma3:1b'),
    ('deepseek-r1:1.5b', 'DeepSeek-R1 (1.5B)', 'DeepSeek', 'Edge', 1.5, 1.1, '1.1 GB', 2, 2.0, 2.5, 10, 128, False, False, True, False, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/deepseek-r1:1.5b'),
    ('qwen3:1.7b', 'Qwen 3 (1.7B)', 'Alibaba Qwen', 'Edge', 1.7, 1.4, '1.4 GB', 2, 2.2, 3.0, 12, 32, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3:1.7b'),
    ('smollm2:1.7b', 'SmolLM2 (1.7B)', 'HuggingFace', 'Edge', 1.7, 1.8, '1.8 GB', 2, 2.5, 3.0, 10, 8, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/smollm2:1.7b'),
    ('llama3.2:3b', 'Llama 3.2 (3B)', 'Meta', 'Edge', 3.2, 2.0, '2.0 GB', 2, 3.0, 4.0, 15, 128, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/llama3.2:3b'),
    ('granite4:micro', 'IBM Granite 4 Micro (3B)', 'IBM', 'Edge', 3.0, 2.1, '2.1 GB', 2, 3.0, 4.0, 15, 128, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/granite4:micro'),
    ('qwen3:4b', 'Qwen 3 (4B)', 'Alibaba Qwen', 'Edge', 4.0, 2.5, '2.5 GB', 4, 3.5, 4.0, 18, 32, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3:4b'),
    ('phi4-mini:3.8b', 'Phi-4 Mini (3.8B)', 'Microsoft', 'Edge', 3.8, 2.5, '2.5 GB', 4, 3.5, 4.0, 18, 128, False, False, True, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/phi4-mini:3.8b'),
    ('gemma3:4b', 'Gemma 3 Vision (4B)', 'Google', 'Edge', 4.0, 3.4, '3.4 GB', 4, 4.5, 6.0, 20, 128, True, False, False, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/gemma3:4b'),

    # --- Thai Sovereign & Open-Weight Ecosystem (4B - 8B) ---
    ('scb10x/typhoon2.1-gemma3-4b:latest', 'Typhoon 2.1 Gemma3 (4B)', 'SCB 10X', 'Thai', 4.0, 3.4, '4B · 3.4 GB', 4, 4.5, 6.0, 22, 128, False, True, False, True, 'models.dev,huggingface.co', 'https://ollama.com/scb10x/typhoon2.1-gemma3-4b'),
    ('openthai/openthai-1.5-7b:latest', 'OpenThaiGPT 1.5 (7B)', 'OpenThaiGPT', 'Thai', 7.0, 4.7, '7B · 4.7 GB', 4, 6.0, 8.0, 30, 32, False, True, False, False, 'huggingface.co,ollama.com', 'https://ollama.com/openthai/openthai-1.5-7b'),
    ('hf.co/openthaigpt/openthaigpt1.5-7b-instruct-GGUF:Q4_K_M', 'OpenThaiGPT 1.5 Instruct (GGUF)', 'OpenThaiGPT', 'Thai', 7.0, 4.4, '4.7 GB · 7B Q4_K_M', 4, 6.0, 8.0, 30, 32, False, True, False, False, 'huggingface.co', 'https://huggingface.co/openthaigpt/openthaigpt1.5-7b-instruct-GGUF'),
    ('scb10x/llama3.1-typhoon2-8b-instruct:latest', 'Typhoon 2 Llama3.1 (8B)', 'SCB 10X', 'Thai', 8.0, 4.9, '8B · 4.9 GB', 4, 6.5, 8.0, 35, 128, False, True, False, True, 'huggingface.co,ollama.com', 'https://ollama.com/scb10x/llama3.1-typhoon2-8b-instruct'),
    ('hf.co/nectec/pathumma-thaillm-8b-think-3.0.0-GGUF:Q4_K_M', 'Pathumma-ThaiLLM 3.0 Think (8B)', 'NECTEC / ThaiLLM', 'Thai', 8.0, 4.7, '8B Q4_K_M · 4.7 GB', 4, 6.5, 8.0, 35, 32, False, True, True, True, 'huggingface.co', 'https://huggingface.co/nectec/pathumma-thaillm-8b-think-3.0.0-GGUF'),
    ('hf.co/nectec/Pathumma-llm-text-1.0.0:Q4_K_M', 'Pathumma 1.0 Text (7B · Legacy GGUF)', 'NECTEC', 'Thai', 7.0, 4.4, '7B Q4_K_M · 4.4 GB', 4, 6.0, 8.0, 30, 32, False, True, False, False, 'huggingface.co', 'https://huggingface.co/nectec/Pathumma-llm-text-1.0.0'),
    ('hf.co/mradermacher/ThaiLLM-8B-Instruct-GGUF:Q4_K_M', 'ThaiLLM 8B Instruct', 'ThaiLLM', 'Thai', 8.0, 4.7, '8B Q4_K_M · 4.7 GB', 4, 6.5, 8.0, 35, 32, False, True, False, False, 'huggingface.co', 'https://huggingface.co/mradermacher/ThaiLLM-8B-Instruct-GGUF'),
    ('hf.co/KBTG-Labs/THaLLE-0.1-7B-fa-GGUF:Q4_K_M', 'THaLLE 0.1 Finance (7B)', 'KBTG Labs', 'Thai', 7.0, 4.4, '7B Q4_K_M · 4.4 GB', 4, 6.0, 8.0, 30, 32, False, True, False, False, 'huggingface.co', 'https://huggingface.co/KBTG-Labs/THaLLE-0.1-7B-fa-GGUF'),

    # --- Standard / Mid-Size Desktop (7B - 14B) ---
    ('mistral:7b', 'Mistral 7B v0.3', 'Mistral AI', 'Standard', 7.0, 4.4, '4.4 GB', 4, 6.0, 8.0, 30, 32, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/mistral:7b'),
    ('olmo-3:7b', 'OLMo 3 (7B Open Science)', 'AllenAI', 'Standard', 7.0, 4.5, '4.5 GB', 4, 6.0, 8.0, 30, 64, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/olmo-3:7b'),
    ('qwen3:8b', 'Qwen 3 (8B)', 'Alibaba Qwen', 'Standard', 8.0, 5.2, '5.2 GB', 4, 7.0, 8.0, 35, 32, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3:8b'),
    ('deepseek-r1:8b', 'DeepSeek-R1 (8B)', 'DeepSeek', 'Standard', 8.0, 5.2, '5.2 GB', 4, 7.0, 8.0, 35, 128, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/deepseek-r1:8b'),
    ('mistral-nemo:12b', 'Mistral Nemo (12B)', 'Mistral AI', 'Standard', 12.0, 7.1, '7.1 GB', 6, 9.0, 10.0, 42, 128, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/mistral-nemo:12b'),
    ('gemma4:e2b', 'Gemma 4 E2B (Multimodal)', 'Google', 'Standard', 5.0, 7.5, '7.5 GB', 4, 9.0, 10.0, 40, 128, True, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/gemma4:e2b'),
    ('qwen3.5:9b', 'Qwen 3.5 (9B Multimodal)', 'Alibaba Qwen', 'Standard', 9.0, 7.6, '7.6 GB', 6, 9.5, 10.0, 45, 256, True, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3.5:9b'),
    ('gemma3:12b', 'Gemma 3 Vision (12B)', 'Google', 'Standard', 12.0, 8.2, '8.2 GB', 6, 10.0, 12.0, 48, 128, True, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/gemma3:12b'),
    ('deepseek-r1:14b', 'DeepSeek-R1 (14B)', 'DeepSeek', 'Standard', 14.0, 9.0, '9.0 GB', 6, 11.0, 12.0, 52, 128, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/deepseek-r1:14b'),
    ('phi4:14b', 'Phi-4 (14B)', 'Microsoft', 'Standard', 14.0, 9.1, '9.1 GB', 6, 11.0, 12.0, 52, 16, False, False, True, False, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/phi4:14b'),
    ('qwen3:14b', 'Qwen 3 (14B)', 'Alibaba Qwen', 'Standard', 14.0, 9.3, '9.3 GB', 6, 11.5, 12.0, 55, 32, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3:14b'),
    ('gemma4:e4b', 'Gemma 4 E4B (Multimodal)', 'Google', 'Standard', 8.0, 9.5, '9.5 GB', 6, 11.5, 12.0, 55, 128, True, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/gemma4:e4b'),

    # --- Pro Workstation (20B - 35B) ---
    ('gpt-oss:20b', 'OpenAI GPT-OSS (20B)', 'OpenAI', 'Pro Workstation', 20.0, 14.0, '14 GB', 8, 16.0, 16.0, 75, 128, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/gpt-oss:20b'),
    ('devstral:24b', 'Devstral (24B Agentic Coder)', 'Mistral AI', 'Pro Workstation', 24.0, 14.0, '14 GB', 8, 16.0, 16.0, 80, 128, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/devstral:24b'),
    ('magistral:24b', 'Magistral (24B Reasoning)', 'Mistral AI', 'Pro Workstation', 24.0, 14.0, '14 GB', 8, 16.0, 16.0, 80, 128, False, False, True, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/magistral:24b'),
    ('mistral-small3.2:24b', 'Mistral Small 3.2 (24B)', 'Mistral AI', 'Pro Workstation', 24.0, 15.0, '15 GB', 8, 18.0, 20.0, 85, 128, True, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/mistral-small3.2:24b'),
    ('gemma4:26b', 'Gemma 4 MoE (26B A4B)', 'Google', 'Pro Workstation', 26.0, 16.0, '16 GB', 8, 18.0, 20.0, 90, 256, True, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/gemma4:26b'),
    ('gemma3:27b', 'Gemma 3 Vision (27B)', 'Google', 'Pro Workstation', 27.0, 17.0, '17 GB', 8, 20.0, 24.0, 95, 128, True, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/gemma3:27b'),
    ('nemotron-3-nano:30b', 'Nemotron 3 Nano (30B A3B)', 'NVIDIA', 'Pro Workstation', 30.0, 18.0, '18 GB', 8, 22.0, 24.0, 100, 1024, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/nemotron-3-nano:30b'),
    ('gemma4:31b', 'Gemma 4 Dense (31B)', 'Google', 'Pro Workstation', 31.0, 19.0, '19 GB', 8, 22.0, 24.0, 110, 256, True, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/gemma4:31b'),
    ('qwen3:30b-a3b', 'Qwen 3 MoE (30B A3B)', 'Alibaba Qwen', 'Pro Workstation', 30.0, 19.0, '19 GB', 8, 22.0, 24.0, 105, 256, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3:30b-a3b'),
    ('qwen3-coder:30b', 'Qwen 3 Coder (30B A3B)', 'Alibaba Qwen', 'Pro Workstation', 30.0, 19.0, '19 GB', 8, 22.0, 24.0, 105, 256, False, False, False, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3-coder:30b'),
    ('glm-4.7-flash', 'GLM-4.7 Flash (30B A3B)', 'Z.AI GLM', 'Pro Workstation', 30.0, 19.0, '19 GB', 8, 22.0, 24.0, 105, 196, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/glm-4.7-flash'),
    ('command-r:35b', 'Cohere Command R (35B)', 'Cohere', 'Pro Workstation', 35.0, 19.0, '19 GB', 8, 24.0, 24.0, 115, 128, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/command-r:35b'),
    ('qwen3.5:27b', 'Qwen 3.5 (27B Multimodal)', 'Alibaba Qwen', 'Pro Workstation', 27.0, 20.0, '20 GB', 8, 24.0, 24.0, 115, 256, True, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3.5:27b'),
    ('qwen3:32b', 'Qwen 3 Dense (32B)', 'Alibaba Qwen', 'Pro Workstation', 32.0, 20.0, '20 GB', 8, 24.0, 24.0, 120, 32, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3:32b'),
    ('deepseek-r1:32b', 'DeepSeek-R1 (32B)', 'DeepSeek', 'Pro Workstation', 32.0, 20.0, '20 GB', 8, 24.0, 24.0, 120, 128, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/deepseek-r1:32b'),
    ('qwen3.5:35b', 'Qwen 3.5 MoE (35B A3B)', 'Alibaba Qwen', 'Pro Workstation', 35.0, 22.0, '22 GB', 12, 26.0, 24.0, 130, 256, True, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3.5:35b'),

    # --- Enterprise Server (50B - 122B) ---
    ('glm-5:latest', 'GLM-5 High-Tier', 'Z.AI GLM', 'Enterprise', 50.0, 32.0, '32 GB', 12, 36.0, 40.0, 180, 196, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/glm-5'),
    ('llama3.3:70b', 'Llama 3.3 (70B)', 'Meta', 'Enterprise', 70.0, 43.0, '43 GB', 16, 48.0, 48.0, 220, 128, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/llama3.3:70b'),
    ('deepseek-r1:70b', 'DeepSeek-R1 (70B)', 'DeepSeek', 'Enterprise', 70.0, 43.0, '43 GB', 16, 48.0, 48.0, 220, 128, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/deepseek-r1:70b'),
    ('command-r-plus:104b', 'Cohere Command R+ (104B)', 'Cohere', 'Enterprise', 104.0, 59.0, '59 GB', 16, 64.0, 80.0, 260, 128, False, False, False, True, 'models.dev,traictory.com/model-list', 'https://ollama.com/library/command-r-plus:104b'),
    ('gpt-oss:120b', 'OpenAI GPT-OSS (120B)', 'OpenAI', 'Enterprise', 120.0, 65.0, '65 GB', 16, 72.0, 80.0, 300, 128, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/gpt-oss:120b'),
    ('llama4:scout', 'Llama 4 Scout (109B · 17B-16E)', 'Meta', 'Enterprise', 109.0, 67.0, '67 GB', 16, 76.0, 80.0, 320, 10000, True, False, False, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/llama4:scout'),
    ('qwen3.5:122b', 'Qwen 3.5 Frontier (122B A10B)', 'Alibaba Qwen', 'Enterprise', 122.0, 81.0, '81 GB', 24, 90.0, 96.0, 360, 256, True, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3.5:122b'),
    ('nemotron-3-super:120b', 'Nemotron 3 Super (120B A12B)', 'NVIDIA', 'Enterprise', 120.0, 87.0, '87 GB', 24, 96.0, 96.0, 380, 256, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/nemotron-3-super:120b'),

    # --- Cluster / Frontier Multi-GPU (235B - 671B) ---
    ('qwen3:235b', 'Qwen 3 Frontier (235B A22B)', 'Alibaba Qwen', 'Cluster Frontier', 235.0, 142.0, '142 GB', 32, 160.0, 160.0, 600, 128, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3:235b'),
    ('llama4:maverick', 'Llama 4 Maverick (400B · 17B-128E)', 'Meta', 'Cluster Frontier', 400.0, 245.0, '245 GB', 48, 256.0, 280.0, 900, 1024, True, False, False, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/llama4:maverick'),
    ('qwen3-coder:480b', 'Qwen 3 Coder Frontier (480B A35B)', 'Alibaba Qwen', 'Cluster Frontier', 480.0, 290.0, '290 GB', 64, 320.0, 320.0, 1100, 256, False, False, False, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/qwen3-coder:480b'),
    ('deepseek-v3.1:671b', 'DeepSeek V3.1 Frontier (671B)', 'DeepSeek', 'Cluster Frontier', 671.0, 404.0, '404 GB', 64, 440.0, 480.0, 1500, 128, False, False, True, True, 'models.dev,traictory.com/model-list,benchlm.ai', 'https://ollama.com/library/deepseek-v3.1:671b'),
]


def load_or_create_authority_key() -> tuple[bytes, str]:
    local_app = os.environ.get('LOCALAPPDATA') or str(Path.home() / '.local' / 'share')
    auth_dir = Path(local_app) / 'PASADHI-Authority'
    auth_dir.mkdir(parents=True, exist_ok=True)
    key_path = auth_dir / 'catalog-signing.key'
    if key_path.is_file():
        priv_bytes = base64.urlsafe_b64decode(key_path.read_text(encoding='ascii').strip() + '===')[:32]
        priv = Ed25519PrivateKey.from_private_bytes(priv_bytes)
    else:
        priv = Ed25519PrivateKey.generate()
        priv_bytes = priv.private_bytes_raw()
        key_path.write_text(base64.urlsafe_b64encode(priv_bytes).rstrip(b'=').decode('ascii'), encoding='ascii')
        try:
            os.chmod(key_path, 0o600)
        except OSError:
            pass
    pub_b64 = base64.urlsafe_b64encode(priv.public_key().public_bytes_raw()).rstrip(b'=').decode('ascii')
    return priv_bytes, pub_b64


def build_csv_text() -> str:
    spec = importlib.util.spec_from_file_location('pasadhi', ROOT / '__init__.py', submodule_search_locations=[str(ROOT)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules['pasadhi'] = mod
    spec.loader.exec_module(mod)
    from pasadhi.app import work_model_catalog

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow(work_model_catalog.CSV_COLUMNS)
    for row in MODELS:
        writer.writerow(row)
    return buf.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--seq', type=int, default=1)
    args = parser.parse_args()

    spec = importlib.util.spec_from_file_location('pasadhi', ROOT / '__init__.py', submodule_search_locations=[str(ROOT)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules['pasadhi'] = mod
    spec.loader.exec_module(mod)
    from pasadhi.app import work_model_catalog

    priv_bytes, pub_b64 = load_or_create_authority_key()
    # Update embedded public verifying key inside app/work_model_catalog.py
    cat_mod_path = ROOT / 'app' / 'work_model_catalog.py'
    src = cat_mod_path.read_text(encoding='utf-8')
    new_src = re.sub(
        r"CATALOG_VERIFY_PUB_B64 = '[^']*'",
        f"CATALOG_VERIFY_PUB_B64 = '{pub_b64}'",
        src,
        count=1,
    )
    if new_src != src:
        cat_mod_path.write_text(new_src, encoding='utf-8')
        work_model_catalog.CATALOG_VERIFY_PUB_B64 = pub_b64

    csv_text = build_csv_text()
    sealed_bytes = work_model_catalog.seal_catalog_bytes(
        csv_text,
        priv_bytes,
        catalog_seq=args.seq,
        catalog_version=time.strftime('%Y.%m.%d'),
    )
    for out_path in (ROOT / 'ai_model_list.csv', ROOT / 'app' / 'ai_model_list.csv'):
        out_path.write_bytes(sealed_bytes)

    opened = work_model_catalog.verify_and_open_catalog_bytes(sealed_bytes, verify_pub_b64=pub_b64)
    print(f'Sealed & verified {opened["meta"]["count"]} models -> ai_model_list.csv & app/ai_model_list.csv')
    print(f'Signer FP: {opened["meta"]["signer_fp"]} | Pub: {pub_b64} | Alg: {opened["meta"]["alg"]}')


if __name__ == '__main__':
    main()
