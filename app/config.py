
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: int
    database: str
    user: str
    password: str = field(repr=False)


def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise ValueError(
            f"Missing required environment variable: {name}"
        )

    return value


def load_database_config() -> DatabaseConfig:
    load_dotenv(
        PROJECT_ROOT / ".env",
        override=False,
        interpolate=False,
    )

    port = int(get_required_env("DB_PORT"))
    user = get_required_env("DB_USER")

    if not 1 <= port <= 65535:
        raise ValueError("Invalid database port")

    if user != "copilot_reader":
        raise ValueError(
            "The application must use the copilot_reader role"
        )

    return DatabaseConfig(
        host=get_required_env("DB_HOST"),
        port=port,
        database=get_required_env("DB_NAME"),
        user=user,
        password=get_required_env("DB_PASSWORD"),
    )
@dataclass(frozen=True)
class LLMConfig:
    model: str
    api_key: str = field(repr=False)


def load_llm_config() -> LLMConfig:
    load_dotenv(
        PROJECT_ROOT / ".env",
        override=False,
        interpolate=False,
    )

    return LLMConfig(
        model=get_required_env("LLM_MODEL"),
        api_key=get_required_env("OPENAI_API_KEY"),
    )