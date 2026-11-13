"""Skill-based agentic coding workflows for `mome_delegate`.

Loads dedicated skill prompts, writes the assembled task prompt to `target_folder`,
and triggers the coding agent via `base_flows.trigger`.
"""

import os
from typing import Any, Dict, List, Optional

from .base_flows import trigger


_PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "prompts")

SKILL_TITLES = {
    "visualization": "Visualization",
    "python_construction": "Python Construction",
    "frontend_construction": "Frontend Construction",
}


def load_skill_prompt(skill_key: str) -> str:
    """Load a dedicated skill prompt markdown file from `mome_delegate_utils/prompts/`."""
    prompt_path = os.path.join(_PROMPTS_DIR, f"{skill_key}.md")
    if not os.path.isfile(prompt_path):
        raise FileNotFoundError(f"Skill prompt not found for '{skill_key}' at {prompt_path}")
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read().strip()


def _parse_folder_list(value: Any) -> List[str]:
    """Normalize a folder list from either a list or comma/newline-delimited string."""
    if not value:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    if isinstance(value, str):
        return [p.strip() for p in value.replace("\n", ",").split(",") if p.strip()]
    return []


def _parse_bool(value: Any, default: bool = True) -> bool:
    """Normalize boolean parameter values."""
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes", "on")
    return bool(value)


def run_skill_workflow(
    skill_key: str,
    context_text: str,
    target_folder: str,
    additional_read_folders: Any = None,
    additional_write_folders: Any = None,
    accept_edits: str = "accept-edits",
    silent: Any = True,
    sandbox: str = "--sandbox",
    directives: Optional[str] = None,
) -> Dict[str, Any]:
    """Load a skill prompt, save it with context in `target_folder`, and trigger `agy`."""
    if not target_folder or not str(target_folder).strip():
        raise ValueError("`target_folder` is required.")

    resolved_target = os.path.abspath(str(target_folder).strip())
    os.makedirs(resolved_target, exist_ok=True)

    skill_title = SKILL_TITLES.get(skill_key, skill_key.replace("_", " ").title())
    skill_prompt = load_skill_prompt(skill_key)

    context_section = (context_text or "").strip() or "(No additional input context provided.)"
    extra_directives = (directives or "").strip()
    directives_block = f"\n\n### Additional Directives\n{extra_directives}" if extra_directives else ""

    prompt_filename = f"DELEGATE_TASK_{skill_key}.md"
    prompt_path = os.path.join(resolved_target, prompt_filename)

    full_prompt = (
        f"{skill_prompt}\n\n"
        f"---\n\n"
        f"## Input Context\n\n"
        f"{context_section}"
        f"{directives_block}\n"
    )
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(full_prompt)

    read_folders = _parse_folder_list(additional_read_folders)
    write_folders = _parse_folder_list(additional_write_folders)
    is_silent = _parse_bool(silent, default=True)
    mode = (accept_edits or "accept-edits").strip()
    sandbox_flag = (sandbox or "--sandbox").strip()

    instruction = (
        f"Read and execute the {skill_title} task instructions in `{prompt_filename}` "
        f"located in the current working directory."
    )
    results = trigger(
        instruction=instruction,
        accept_edits=mode,
        target_folder=resolved_target,
        additional_read_folders=read_folders,
        additional_write_folders=write_folders,
        silent=is_silent,
        sandbox=sandbox_flag,
    )

    return {
        "skill": skill_key,
        "skill_title": skill_title,
        "target_folder": resolved_target,
        "prompt_path": prompt_path,
        "prompt_filename": prompt_filename,
        "results": results,
    }


def trigger_visualization(context_text: str, target_folder: str, **kwargs) -> Dict[str, Any]:
    """Trigger the visualization skill workflow in `target_folder`."""
    return run_skill_workflow("visualization", context_text=context_text, target_folder=target_folder, **kwargs)


def trigger_python_construction(context_text: str, target_folder: str, **kwargs) -> Dict[str, Any]:
    """Trigger the Python construction skill workflow in `target_folder`."""
    return run_skill_workflow("python_construction", context_text=context_text, target_folder=target_folder, **kwargs)


def trigger_frontend_construction(context_text: str, target_folder: str, **kwargs) -> Dict[str, Any]:
    """Trigger the frontend construction skill workflow in `target_folder`."""
    return run_skill_workflow("frontend_construction", context_text=context_text, target_folder=target_folder, **kwargs)
