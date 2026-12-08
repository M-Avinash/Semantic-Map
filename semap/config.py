"""Configuration for Semap.

Supports two LLM providers:
1. Local LLM (llama.cpp, vLLM, Ollama) — OpenAI-compatible API
2. OpenAI API (GPT-4o, GPT-4, etc.)

Configuration is loaded from:
1. Environment variables (SEMAP_PROVIDER, SEMAP_MODEL, SEMAP_API_KEY, SEMAP_BASE_URL)
2. Config file (semap_config.json) in the project root
3. Defaults (local LLM on port 8080)

Priority: env vars > config file > defaults
"""

import json
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LLMConfig:
    """LLM provider configuration."""
    provider: str = "local"          # "local" or "openai"
    model: str = "qwen3.8-27b"       # Model name/ID
    api_key: str = "local-token-ignored"
    base_url: str = "http://127.0.0.1:8080/v1"
    temperature: float = 0.1
    max_tokens: int = 2000


def _load_config_file() -> dict:
    """Load config from semap_config.json if it exists."""
    config_path = Path(__file__).parent.parent / "semap_config.json"
    if config_path.exists():
        with open(config_path) as f:
            return json.load(f)
    return {}


def get_llm_config() -> LLMConfig:
    """Get the LLM configuration.
    
    Priority: env vars > config file > defaults
    """
    # Start with defaults
    config = {
        "provider": "local",
        "model": "qwen3.8-27b",
        "api_key": "local-token-ignored",
        "base_url": "http://127.0.0.1:8080/v1",
        "temperature": 0.1,
        "max_tokens": 2000,
    }
    
    # Override with config file
    file_config = _load_config_file()
    for key in config:
        if key in file_config:
            config[key] = file_config[key]
    
    # Override with env vars
    env_mappings = {
        "SEMAP_PROVIDER": "provider",
        "SEMAP_MODEL": "model",
        "SEMAP_API_KEY": "api_key",
        "SEMAP_BASE_URL": "base_url",
        "SEMAP_TEMPERATURE": "temperature",
        "SEMAP_MAX_TOKENS": "max_tokens",
    }
    for env_var, config_key in env_mappings.items():
        val = os.environ.get(env_var)
        if val is not None:
            # Convert numeric types
            if config_key in ("temperature",):
                config[config_key] = float(val)
            elif config_key in ("max_tokens",):
                config[config_key] = int(val)
            else:
                config[config_key] = val
    
    return LLMConfig(**config)


def create_client(config: LLMConfig | None = None):
    """Create an OpenAI-compatible client from the config.
    
    Works for both local LLMs (llama.cpp, vLLM, Ollama) and OpenAI API.
    """
    from openai import OpenAI
    
    if config is None:
        config = get_llm_config()
    
    return OpenAI(
        base_url=config.base_url,
        api_key=config.api_key,
    )


# Default config for the example
DEFAULT_CONFIG = LLMConfig()
