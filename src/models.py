"""Declarative agent schemas, models, and configuration builders."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

ALLOWED_BASE_MODELS = (
    "gemma-4-31b-it-qat-w4a16-ct",
    "gemma-4-12b-it-qat-w4a16-ct",
    "gemma-4-e4b-it-qat-w4a16-ct",
    "gemma-4-e2b-it-qat-w4a16-ct",
)

ALLOWED_TOOLS = (
    "run_command",
    "submit_patch",
    "get_status",
    "read_file",
    "edit_file",
    "write_file",
    "get_code_neighbors",
    "search_similar_code",
    "get_code_subgraph",
)


@dataclass
class GenerateContentConfig:
    """Generation and thinking sampling parameters for vLLM."""

    temperature: float = 0.2
    top_p: float = 0.95
    top_k: int = 40
    max_output_tokens: int = 8192
    seed: int = 42
    thinking_budget: int = 4096

    def to_dict(self) -> dict[str, Any]:
        return {
            "temperature": self.temperature,
            "top_p": self.top_p,
            "top_k": self.top_k,
            "max_output_tokens": self.max_output_tokens,
            "seed": self.seed,
            "thinking_config": {
                "thinking_budget": self.thinking_budget,
                "include_thoughts": True,
            },
        }


@dataclass
class AgentConfig:
    """Declarative ADK Agent schema matching adk-submission."""

    name: str = "coder"
    model: str = "gemma-4-31b-it-qat-w4a16-ct"
    instruction: str = "!include prompts/system.md"
    description: str = "Autonomous software engineering agent."
    tools: list[str] = field(
        default_factory=lambda: [
            "run_command",
            "submit_patch",
            "get_status",
            "read_file",
            "edit_file",
            "write_file",
            "get_code_neighbors",
            "search_similar_code",
            "get_code_subgraph",
        ]
    )
    generate_content_config: GenerateContentConfig = field(default_factory=GenerateContentConfig)
    adapter: str | None = None

    def validate(self) -> None:
        """Validate agent configuration against competition constraints."""
        clean_model = self.model.split("/")[-1].strip()
        if clean_model not in ALLOWED_BASE_MODELS:
            raise ValueError(
                f"Model '{clean_model}' is not in permitted models: {ALLOWED_BASE_MODELS}"
            )
        for tool in self.tools:
            if tool not in ALLOWED_TOOLS:
                raise ValueError(f"Tool '{tool}' is not in permitted tools: {ALLOWED_TOOLS}")

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "name": self.name,
            "model": self.model,
            "description": self.description,
            "instruction": self.instruction,
            "tools": list(self.tools),
            "generate_content_config": self.generate_content_config.to_dict(),
        }
        if self.adapter:
            data["adapter"] = self.adapter
        return data


@dataclass
class EvalBudgetConfig:
    """Per-task operational budget overrides for eval_config.yaml."""

    timeout_seconds: int = 240
    max_tool_calls: int = 28
    max_time_minutes: float = 8.0
    max_turns: int = 80

    @classmethod
    def budget_fit(cls) -> EvalBudgetConfig:
        """Kaggle-calibrated budget to fit ~120 tasks within the 12-hour global cap."""
        return cls(timeout_seconds=240, max_tool_calls=28, max_time_minutes=8.0, max_turns=80)

    @classmethod
    def starter(cls) -> EvalBudgetConfig:
        """Default exploratory budget for unconstrained local debugging."""
        return cls(timeout_seconds=300, max_tool_calls=50, max_time_minutes=30.0, max_turns=100)

    def to_yaml_string(self) -> str:
        data = {
            "evaluation": {
                "timeout_seconds": self.timeout_seconds,
                "max_tool_calls": self.max_tool_calls,
                "max_time_minutes": self.max_time_minutes,
                "max_turns": self.max_turns,
            }
        }
        return yaml.dump(data, sort_keys=False)
