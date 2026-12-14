#!/usr/bin/env python3
"""
Standalone verification script for GPT-6.3 Astra native audio via the OpenAI Responses API.

Generates a tiny 1-second 440Hz WAV clip in memory, encodes it as a base64 data URL
(`input_audio` with `audio_url`), and submits it to `gpt-6.3-astra` with low reasoning effort.
Does NOT transcribe the audio and does NOT fall back to any other model.
"""

from __future__ import annotations

import base64
import io
import math
import struct
import sys
import time
import wave
from pathlib import Path

# Allow running directly as `python scripts/verify_openai_audio.py`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import openai
from openai import OpenAI

from app.config import get_settings


def generate_test_wav_bytes(duration_sec: float = 1.0, sample_rate: int = 16000, freq_hz: float = 440.0) -> bytes:
    buf = io.BytesIO()
    n_samples = int(duration_sec * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            val = int(0.25 * 32767.0 * math.sin(2.0 * math.pi * freq_hz * i / sample_rate))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def main() -> int:
    cfg = get_settings()
    if not cfg.openai_api_key or cfg.openai_api_key == "sk-your-openai-api-key-here":
        print("ERROR: OPENAI_API_KEY is not configured in .env.")
        print("Resolution: Copy .env.example to .env and set OPENAI_API_KEY=sk-...")
        return 1

    wav_bytes = generate_test_wav_bytes()
    b64 = base64.b64encode(wav_bytes).decode("ascii")
    audio_url = f"data:audio/wav;base64,{b64}"

    print(f"Testing OpenAI Responses API native audio with model='{cfg.openai_model}', reasoning='low'...")
    client = OpenAI(api_key=cfg.openai_api_key)
    started = time.perf_counter()
    try:
        response = client.responses.create(
            model=cfg.openai_model,
            store=False,
            reasoning={"effort": "low"},
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_audio", "audio_url": audio_url},
                        {
                            "type": "input_text",
                            "text": "Briefly describe what you hear in this 1-second audio clip in one sentence.",
                        },
                    ],
                }
            ],
        )
    except openai.OpenAIError as exc:
        print(f"\nAPI CALL FAILED ({type(exc).__name__}): {exc}")
        print("\nNote: This prototype does NOT substitute a transcription model.")
        print("Verify your OPENAI_API_KEY, billing tier, and access to model:", cfg.openai_model)
        return 2

    elapsed_ms = int(round((time.perf_counter() - started) * 1000))
    print(f"\nSUCCESS in {elapsed_ms} ms")
    print(f"Response ID : {response.id}")
    print(f"Model       : {response.model}")
    print(f"Output text : {response.output_text}")
    if response.usage:
        print(f"Usage       : {response.usage.model_dump()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
