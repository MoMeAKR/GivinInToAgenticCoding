"""Skill-based agentic coding workflows for `mome_delegate`.

Loads dedicated skill prompts, writes the assembled task prompt to `target_folder`,
and triggers the coding agent via `base_flows.trigger`.
"""

import json
import os
import re
import shutil
import tempfile
from typing import Any, Dict, List, Optional

from .base_flows import trigger


_PROMPTS_DIR = os.path.join(os.path.dirname(__file__), "prompts")

SKILL_TITLES = {
    "visualization": "Visualization",
    "python_construction": "Python Construction",
    "frontend_construction": "Frontend Construction",
    "logic_graph_generation": "Logic Graph Generation",
    "logic_graph_exploitation": "Logic Graph Exploitation",
    "data_structure_proposal": "Data Structure Proposal",
    "concept_test": "Concept Test",
    "sub_html_component": "Sub-HTML Slide Component",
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
    allowed_commands: Any = None,
) -> Dict[str, Any]:
    """Load a skill prompt, save it with context in `target_folder`, and trigger `agy`."""
    if not target_folder or not str(target_folder).strip():
        raise ValueError("`target_folder` is required.")

    resolved_target = os.path.abspath(os.path.expanduser(str(target_folder).strip()))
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
    sandbox_flag = (sandbox if sandbox is not None else "--sandbox").strip()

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
        allowed_commands=_parse_folder_list(allowed_commands) if allowed_commands else None,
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


def trigger_logic_graph_generation(context_text: str, target_folder: str, **kwargs) -> Dict[str, Any]:
    """Trigger the logic graph generation skill workflow in `target_folder`."""
    return run_skill_workflow("logic_graph_generation", context_text=context_text, target_folder=target_folder, **kwargs)


def trigger_logic_graph_exploitation(context_text: str, target_folder: str, **kwargs) -> Dict[str, Any]:
    """Trigger the logic graph exploitation skill workflow in `target_folder`."""
    return run_skill_workflow("logic_graph_exploitation", context_text=context_text, target_folder=target_folder, **kwargs)


def _extract_json_from_text(raw_text: str) -> Any:
    """Best-effort extraction of a JSON object or array from text."""
    text = (raw_text or "").strip()
    if not text:
        return None

    for pattern in (r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```",):
        match = re.search(pattern, text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                pass

    try:
        return json.loads(text)
    except Exception:
        pass

    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = text.find(open_ch)
        end = text.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except Exception:
                pass
    return None


def run_tmp_data_structure_workflow(
    file_paths: Any,
    user_prompt: str = "",
    context_text: str = "",
    additional_read_folders: Any = None,
    accept_edits: str = "accept-edits",
    silent: Any = True,
    sandbox: str = "--sandbox",
    output_filename: str = "proposed_data_structure.json",
) -> Dict[str, Any]:
    """Instantiate an agent in a temporary folder with read access to `file_paths`,
    task it to produce a JSON data structure file, read the JSON + final answer,
    and delete the temporary folder before returning.
    """
    raw_file_paths = _parse_folder_list(file_paths)
    resolved_files: List[str] = []
    for fp in raw_file_paths:
        abs_fp = os.path.abspath(os.path.expanduser(fp))
        if abs_fp not in resolved_files:
            resolved_files.append(abs_fp)

    extra_reads = _parse_folder_list(additional_read_folders)
    read_access_paths: List[str] = list(resolved_files)
    for rp in extra_reads:
        abs_rp = os.path.abspath(os.path.expanduser(rp))
        if abs_rp not in read_access_paths:
            read_access_paths.append(abs_rp)

    tmp_dir = tempfile.mkdtemp(prefix="mome_ds_")
    try:
        skill_key = "data_structure_proposal"
        skill_title = SKILL_TITLES.get(skill_key, "Data Structure Proposal")
        skill_prompt = load_skill_prompt(skill_key)

        clean_output_name = os.path.basename((output_filename or "proposed_data_structure.json").strip()) or "proposed_data_structure.json"
        output_json_path = os.path.join(tmp_dir, clean_output_name)

        sections: List[str] = [
            f"### Output Data Structure File\nWrite the proposed JSON data structure to: `{output_json_path}` (filename `{clean_output_name}` in the current working directory).",
        ]

        if resolved_files:
            files_md = "\n".join(f"- `{p}`" for p in resolved_files)
            sections.append(f"### Input Files (Read Access Granted)\n{files_md}")
        else:
            sections.append("### Input Files (Read Access Granted)\n(No explicit file paths provided.)")

        clean_prompt = (user_prompt or "").strip()
        if clean_prompt:
            sections.append(f"### User Prompt\n{clean_prompt}")

        clean_context = (context_text or "").strip()
        if clean_context:
            sections.append(f"### Additional Context\n{clean_context}")

        prompt_filename = f"DELEGATE_TASK_{skill_key}.md"
        prompt_path = os.path.join(tmp_dir, prompt_filename)
        full_prompt = (
            f"{skill_prompt}\n\n"
            f"---\n\n"
            f"## Input Context\n\n"
            + "\n\n".join(sections)
            + "\n"
        )
        with open(prompt_path, "w", encoding="utf-8") as f:
            f.write(full_prompt)

        is_silent = _parse_bool(silent, default=True)
        mode = (accept_edits or "accept-edits").strip()
        sandbox_flag = (sandbox or "--sandbox").strip()

        instruction = (
            f"Read and execute the {skill_title} task instructions in `{prompt_filename}` "
            f"located in the current working directory. Write the resulting JSON data structure "
            f"to `{clean_output_name}` in the current working directory."
        )
        final_answer = trigger(
            instruction=instruction,
            accept_edits=mode,
            target_folder=tmp_dir,
            additional_read_folders=read_access_paths,
            additional_write_folders=[],
            silent=is_silent,
            sandbox=sandbox_flag,
        )

        json_file_found = os.path.isfile(output_json_path)
        structure: Any = None
        parse_error: Optional[str] = None

        if json_file_found:
            try:
                with open(output_json_path, "r", encoding="utf-8") as f:
                    raw_json = f.read()
                structure = json.loads(raw_json)
            except Exception as exc:
                parse_error = f"Failed to parse `{clean_output_name}` as JSON: {exc}"
                structure = _extract_json_from_text(raw_json) if "raw_json" in locals() else None

        if structure is None and final_answer:
            structure = _extract_json_from_text(final_answer)

        structure_json = (
            json.dumps(structure, indent=2, ensure_ascii=False)
            if structure is not None
            else ""
        )

        return {
            "skill": skill_key,
            "skill_title": skill_title,
            "file_paths": resolved_files,
            "output_filename": clean_output_name,
            "json_file_found": json_file_found,
            "structure": structure,
            "structure_json": structure_json,
            "final_answer": final_answer or "",
            "results": final_answer or "",
            "parse_error": parse_error,
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def run_concept_test_workflow(
    user_prompt: str = "",
    context_text: str = "",
    file_paths: Any = None,
    target_folder: Optional[str] = None,
    additional_read_folders: Any = None,
    additional_write_folders: Any = None,
    accept_edits: str = "accept-edits",
    silent: Any = True,
    sandbox: str = "--sandbox",
    report_filename: str = "concept_test_report.md",
    script_filename: str = "concept_test.py",
    allowed_commands: Any = None,
) -> Dict[str, Any]:
    """Run a minimalist Python concept test via `agy` and return the generated report, Python test script, and key test files.

    If `target_folder` is provided, executes there and preserves generated artifacts.
    If `target_folder` is empty/None, executes in a temporary folder, collects the report + script + generated test files, and cleans up the tmp folder.
    """
    raw_file_paths = _parse_folder_list(file_paths)
    resolved_files: List[str] = []
    for fp in raw_file_paths:
        abs_fp = os.path.abspath(os.path.expanduser(fp))
        if abs_fp not in resolved_files:
            resolved_files.append(abs_fp)

    extra_reads = _parse_folder_list(additional_read_folders)
    read_access_paths: List[str] = list(resolved_files)
    for rp in extra_reads:
        abs_rp = os.path.abspath(os.path.expanduser(rp))
        if abs_rp not in read_access_paths:
            read_access_paths.append(abs_rp)

    write_folders = _parse_folder_list(additional_write_folders)

    use_tmp = not (target_folder and str(target_folder).strip())
    work_dir = (
        tempfile.mkdtemp(prefix="mome_concept_test_")
        if use_tmp
        else os.path.abspath(os.path.expanduser(str(target_folder).strip()))
    )
    if not use_tmp:
        os.makedirs(work_dir, exist_ok=True)

    # Snapshot existing files in work_dir (with mtimes) so we only collect newly created/modified test files
    pre_existing_mtimes: Dict[str, float] = {}
    if not use_tmp and os.path.isdir(work_dir):
        for entry in os.listdir(work_dir):
            full_e = os.path.join(work_dir, entry)
            if os.path.isfile(full_e):
                try:
                    pre_existing_mtimes[entry] = os.path.getmtime(full_e)
                except Exception:
                    pass

    try:
        skill_key = "concept_test"
        skill_title = SKILL_TITLES.get(skill_key, "Concept Test")
        skill_prompt = load_skill_prompt(skill_key)

        clean_report_name = os.path.basename((report_filename or "concept_test_report.md").strip()) or "concept_test_report.md"
        clean_script_name = os.path.basename((script_filename or "concept_test.py").strip()) or "concept_test.py"
        if not clean_script_name.endswith(".py"):
            clean_script_name += ".py"

        report_path = os.path.join(work_dir, clean_report_name)
        script_path = os.path.join(work_dir, clean_script_name)

        sections: List[str] = [
            f"### Output Python Script File\nWrite the self-contained Python test script to: `{script_path}` (filename `{clean_script_name}` in the current working directory).",
            f"### Output Report File\nWrite the concept test markdown report to: `{report_path}` (filename `{clean_report_name}` in the current working directory).",
        ]

        clean_prompt = (user_prompt or "").strip()
        if clean_prompt:
            sections.append(f"### User Prompt\n{clean_prompt}")

        if resolved_files:
            files_md = "\n".join(f"- `{p}`" for p in resolved_files)
            sections.append(f"### Provided Paths (Read Access Granted)\n{files_md}")

        clean_context = (context_text or "").strip()
        if clean_context:
            sections.append(f"### Aggregated Linked Context\n{clean_context}")

        prompt_filename = f"DELEGATE_TASK_{skill_key}.md"
        prompt_path = os.path.join(work_dir, prompt_filename)
        full_prompt = (
            f"{skill_prompt}\n\n"
            f"---\n\n"
            f"## Input Context\n\n"
            + "\n\n".join(sections)
            + "\n"
        )
        with open(prompt_path, "w", encoding="utf-8") as f:
            f.write(full_prompt)

        is_silent = _parse_bool(silent, default=True)
        mode = (accept_edits or "accept-edits").strip()
        sandbox_flag = (sandbox if sandbox is not None else "--sandbox").strip()

        instruction = (
            f"Read and execute the {skill_title} task instructions in `{prompt_filename}` "
            f"located in the current working directory. Write the Python test script to "
            f"`{clean_script_name}`, run it to verify the results, and write the markdown report "
            f"to `{clean_report_name}`."
        )

        final_answer = trigger(
            instruction=instruction,
            accept_edits=mode,
            target_folder=work_dir,
            additional_read_folders=read_access_paths,
            additional_write_folders=write_folders,
            silent=is_silent,
            sandbox=sandbox_flag,
            allowed_commands=_parse_folder_list(allowed_commands) if allowed_commands else None,
        )

        report_found = os.path.isfile(report_path)
        report_text = ""
        if report_found:
            try:
                with open(report_path, "r", encoding="utf-8", errors="replace") as rf:
                    report_text = rf.read().strip()
            except Exception:
                report_text = ""

        # Collect the primary Python test script (fallback to any new .py file if named differently)
        script_found = os.path.isfile(script_path)
        script_code = ""
        actual_script_name = clean_script_name
        actual_script_path = script_path

        if script_found:
            try:
                with open(script_path, "r", encoding="utf-8", errors="replace") as sf:
                    script_code = sf.read().strip()
            except Exception:
                script_code = ""
        else:
            # Look for any newly created/updated .py file in work_dir
            for entry in sorted(os.listdir(work_dir)):
                if not entry.endswith(".py"):
                    continue
                cand_path = os.path.join(work_dir, entry)
                if not os.path.isfile(cand_path):
                    continue
                if entry in pre_existing_mtimes and os.path.getmtime(cand_path) <= pre_existing_mtimes[entry]:
                    continue
                try:
                    with open(cand_path, "r", encoding="utf-8", errors="replace") as sf:
                        script_code = sf.read().strip()
                    script_found = True
                    actual_script_name = entry
                    actual_script_path = cand_path
                    break
                except Exception:
                    pass

        # Collect all key text/code/data test files created or modified during this concept test run
        collectable_exts = {".py", ".md", ".json", ".txt", ".csv", ".html", ".yaml", ".yml"}
        test_files: List[Dict[str, Any]] = []
        generated_files: Dict[str, str] = {}

        for entry in sorted(os.listdir(work_dir)):
            if entry == prompt_filename or entry.startswith("."):
                continue
            full_p = os.path.join(work_dir, entry)
            if not os.path.isfile(full_p):
                continue
            if entry in pre_existing_mtimes and os.path.getmtime(full_p) <= pre_existing_mtimes[entry]:
                continue
            _, ext = os.path.splitext(entry)
            ext_lower = ext.lower()
            if ext_lower not in collectable_exts:
                continue
            try:
                # Cap individual file collection at 256 KB to keep JSON payloads responsive
                if os.path.getsize(full_p) > 256 * 1024:
                    continue
                with open(full_p, "r", encoding="utf-8", errors="replace") as tf:
                    f_content = tf.read()
                generated_files[entry] = f_content
                test_files.append({
                    "filename": entry,
                    "path": "" if use_tmp else full_p,
                    "ext": ext_lower.lstrip("."),
                    "content": f_content,
                })
            except Exception:
                pass

        return {
            "skill": skill_key,
            "skill_title": skill_title,
            "target_folder": "" if use_tmp else work_dir,
            "used_tmp_folder": use_tmp,
            "file_paths": resolved_files,
            "report_filename": clean_report_name,
            "report_path": "" if use_tmp else report_path,
            "report_found": report_found,
            "report": report_text,
            "script_filename": actual_script_name,
            "script_path": "" if use_tmp else (actual_script_path if script_found else ""),
            "script_found": script_found,
            "script_code": script_code,
            "test_files": test_files,
            "generated_files": generated_files,
            "final_answer": final_answer or "",
            "results": final_answer or "",
        }
    finally:
        if use_tmp:
            shutil.rmtree(work_dir, ignore_errors=True)


def run_sub_html_component_workflow(
    user_prompt: str = "",
    title: str = "",
    existing_component: Optional[Dict[str, Any]] = None,
    rect_context: Optional[Dict[str, Any]] = None,
    context_text: str = "",
    file_paths: Any = None,
    additional_read_folders: Any = None,
    accept_edits: str = "accept-edits",
    silent: Any = True,
    sandbox: str = "--sandbox",
    output_filename: str = "component_spec.json",
    code_filename: str = "component.html",
) -> Dict[str, Any]:
    """Instantiate an agent in a temporary folder to create or update a parameterized
    sub-HTML slide component (`component.html` + `component_spec.json`), collect the
    resulting code and parameter schema, and clean up the temporary folder.
    """
    raw_file_paths = _parse_folder_list(file_paths)
    resolved_files: List[str] = []
    for fp in raw_file_paths:
        abs_fp = os.path.abspath(os.path.expanduser(fp))
        if abs_fp not in resolved_files:
            resolved_files.append(abs_fp)

    extra_reads = _parse_folder_list(additional_read_folders)
    read_access_paths: List[str] = list(resolved_files)
    for rp in extra_reads:
        abs_rp = os.path.abspath(os.path.expanduser(rp))
        if abs_rp not in read_access_paths:
            read_access_paths.append(abs_rp)

    tmp_dir = tempfile.mkdtemp(prefix="mome_comp_")
    try:
        skill_key = "sub_html_component"
        skill_title = SKILL_TITLES.get(skill_key, "Sub-HTML Slide Component")
        skill_prompt = load_skill_prompt(skill_key)

        clean_spec_name = os.path.basename((output_filename or "component_spec.json").strip()) or "component_spec.json"
        clean_code_name = os.path.basename((code_filename or "component.html").strip()) or "component.html"
        spec_path = os.path.join(tmp_dir, clean_spec_name)
        code_path = os.path.join(tmp_dir, clean_code_name)

        is_update = isinstance(existing_component, dict) and bool(existing_component)
        mode_label = "UPDATE EXISTING COMPONENT" if is_update else "CREATE NEW COMPONENT"

        sections: List[str] = [
            f"### Operation Mode\n`{mode_label}`",
            (
                f"### Output Component Files\n"
                f"1. Write the self-contained HTML/CSS/JS component code to: `{code_path}` (filename `{clean_code_name}` in the current working directory).\n"
                f"2. Write the JSON component specification (`title`, `description`, `parameters`, `default_params`, `code_file`) to: `{spec_path}` (filename `{clean_spec_name}` in the current working directory)."
            ),
        ]

        if title and str(title).strip():
            sections.append(f"### Requested Component Title\n{str(title).strip()}")

        clean_prompt = (user_prompt or "").strip()
        if clean_prompt:
            sections.append(f"### User Prompt / Component Requirements\n{clean_prompt}")

        if isinstance(rect_context, dict) and rect_context:
            sections.append(
                f"### Slide & Target Rect Context\n```json\n{json.dumps(rect_context, indent=2, ensure_ascii=False)}\n```"
            )

        if is_update and existing_component is not None:
            existing_code = str(existing_component.get("code") or "")
            existing_meta = {
                k: v for k, v in existing_component.items() if k != "code"
            }
            existing_html_path = os.path.join(tmp_dir, "existing_component.html")
            existing_json_path = os.path.join(tmp_dir, "existing_component.json")
            with open(existing_html_path, "w", encoding="utf-8") as ef:
                ef.write(existing_code)
            with open(existing_json_path, "w", encoding="utf-8") as jf:
                json.dump(existing_meta, jf, indent=2, ensure_ascii=False)

            sections.append(
                "### Existing Component (Update Mode)\n"
                "The current component metadata has been written to `existing_component.json` "
                "and its current HTML/CSS/JS code has been written to `existing_component.html` "
                "in the current working directory. Read both files, apply the user's update instructions, "
                f"and write the updated results to `{clean_code_name}` and `{clean_spec_name}`."
            )

        if resolved_files:
            files_md = "\n".join(f"- `{p}`" for p in resolved_files)
            sections.append(f"### Input Files (Read Access Granted)\n{files_md}")

        clean_context = (context_text or "").strip()
        if clean_context:
            sections.append(f"### Additional Context\n{clean_context}")

        prompt_filename = f"DELEGATE_TASK_{skill_key}.md"
        prompt_path = os.path.join(tmp_dir, prompt_filename)
        full_prompt = (
            f"{skill_prompt}\n\n"
            f"---\n\n"
            f"## Input Context\n\n"
            + "\n\n".join(sections)
            + "\n"
        )
        with open(prompt_path, "w", encoding="utf-8") as f:
            f.write(full_prompt)

        is_silent = _parse_bool(silent, default=True)
        mode = (accept_edits or "accept-edits").strip()
        sandbox_flag = (sandbox or "--sandbox").strip()

        instruction = (
            f"Read and execute the {skill_title} task instructions in `{prompt_filename}` "
            f"located in the current working directory. Produce `{clean_code_name}` and `{clean_spec_name}` "
            f"in the current working directory."
        )
        final_answer = trigger(
            instruction=instruction,
            accept_edits=mode,
            target_folder=tmp_dir,
            additional_read_folders=read_access_paths,
            additional_write_folders=[],
            silent=is_silent,
            sandbox=sandbox_flag,
        )

        spec_found = os.path.isfile(spec_path)
        code_found = os.path.isfile(code_path)
        spec_data: Optional[Dict[str, Any]] = None
        parse_error: Optional[str] = None

        if spec_found:
            try:
                with open(spec_path, "r", encoding="utf-8", errors="replace") as sf:
                    raw_spec = sf.read()
                parsed = json.loads(raw_spec)
                if isinstance(parsed, dict):
                    spec_data = parsed
            except Exception as exc:
                parse_error = f"Failed to parse `{clean_spec_name}` as JSON: {exc}"
                extracted = _extract_json_from_text(raw_spec) if "raw_spec" in locals() else None
                if isinstance(extracted, dict):
                    spec_data = extracted

        if spec_data is None and final_answer:
            extracted = _extract_json_from_text(final_answer)
            if isinstance(extracted, dict):
                spec_data = extracted

        if spec_data is None:
            spec_data = {}

        code_text = ""
        if code_found:
            try:
                with open(code_path, "r", encoding="utf-8", errors="replace") as cf:
                    code_text = cf.read()
            except Exception:
                code_text = ""

        if not code_text and isinstance(spec_data.get("code"), str):
            code_text = spec_data["code"]

        if not code_text and final_answer:
            html_match = re.search(r"```html\s*(.*?)```", final_answer, re.DOTALL | re.IGNORECASE)
            if html_match:
                code_text = html_match.group(1).strip()

        comp_title = (
            str(spec_data.get("title") or "").strip()
            or str(title or "").strip()
            or (str(existing_component.get("title")) if is_update and existing_component else "")
            or "Custom Component"
        )
        comp_description = (
            str(spec_data.get("description") or "").strip()
            or clean_prompt
            or (str(existing_component.get("description")) if is_update and existing_component else "")
        )
        parameters = spec_data.get("parameters")
        if not isinstance(parameters, list):
            parameters = (
                existing_component.get("parameters", [])
                if is_update and existing_component and isinstance(existing_component.get("parameters"), list)
                else []
            )

        default_params = spec_data.get("default_params")
        if not isinstance(default_params, dict):
            default_params = {}
        for param in parameters:
            if isinstance(param, dict) and param.get("name"):
                p_name = str(param["name"])
                if p_name not in default_params and "default" in param:
                    default_params[p_name] = param["default"]

        component_payload = {
            "title": comp_title,
            "description": comp_description,
            "parameters": parameters,
            "default_params": default_params,
            "code": code_text,
            "last_prompt": clean_prompt,
        }

        return {
            "skill": skill_key,
            "skill_title": skill_title,
            "operation": "update" if is_update else "create",
            "spec_file_found": spec_found,
            "code_file_found": code_found,
            "component": component_payload,
            "final_answer": final_answer or "",
            "results": final_answer or "",
            "parse_error": parse_error,
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def trigger_sub_html_component(user_prompt: str, **kwargs) -> Dict[str, Any]:
    """Convenience wrapper around `run_sub_html_component_workflow`."""
    return run_sub_html_component_workflow(user_prompt=user_prompt, **kwargs)
