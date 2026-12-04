import os
import sys
import shutil
import json
import subprocess
import tempfile



DEFAULT_ALLOWED_COMMANDS = [
    "python3",
    "python",
    "/Users/mehdimounsif/3B/bin/python3",
    "/Users/mehdimounsif/3B/bin/python",
    os.path.join(os.path.expanduser('~'), "3B", "bin", "python")[:-1],
    os.path.join(os.path.expanduser('~'), "2b", "bin", "python")[:-1],
    "/Library/Frameworks/Python.framework/Versions/3.14/bin/python3",
    "pytest",
    "pip",
    "which",
    "find",
    "ls",
    "cat",
    "head",
    "tail",
]


def _normalize_command_rule(raw_rule: str) -> str:
    """Normalize a command permission entry into agy's `command(<prefix>)` syntax.

    Note: agy prefix-matches tokenized command words (e.g. `command(python3)` matches
    `python3 script.py`), whereas `command(python3*)` looks for a literal binary `python3*`.
    """
    s = str(raw_rule or "").strip()
    if not s:
        return ""
    if s.startswith("command(") and s.endswith(")"):
        inner = s[len("command(") : -1].strip()
    else:
        inner = s
    inner = os.path.expanduser(inner)
    # Strip trailing wildcard '*' attached to a word (e.g. 'python3*' -> 'python3'),
    # while keeping standalone '*' ('command(*)').
    if inner != "*" and inner.endswith("*") and not inner.endswith(" *"):
        inner = inner[:-1].strip()
    if not inner:
        return ""
    return f"command({inner})"


def _manifest_images_to_folder(images, target_folder):
    """Copy or save provided images into target_folder and return manifested filenames.

    Each item in `images` may be:
      - a file path (str / os.PathLike)
      - a (filename, source) 2-tuple where source is a path, PIL Image, bytes, or base64 str
      - a dict with {"name": ..., "path" | "b64" | "bytes" | "image": ...}
      - a PIL Image object (saved as image_XX.png)
    `images` may also be a dict mapping {filename: source}.
    """
    if not images:
        return []

    import base64

    os.makedirs(target_folder, exist_ok=True)
    target_abs = os.path.abspath(target_folder)
    items = list(images.items()) if isinstance(images, dict) else list(images)
    manifested = []

    for idx, item in enumerate(items):
        dest_name = None
        src = item

        if isinstance(item, (tuple, list)) and len(item) == 2:
            dest_name, src = item[0], item[1]
        elif isinstance(item, dict):
            dest_name = item.get("name") or item.get("filename")
            if "path" in item:
                src = item["path"]
            elif "image" in item:
                src = item["image"]
            elif "bytes" in item:
                src = item["bytes"]
            elif "b64" in item:
                src = item["b64"]
                if not dest_name:
                    dest_name = f"image_{idx:02d}.png"
                raw_b64 = src.split(",", 1)[1] if (isinstance(src, str) and src.startswith("data:") and "," in src) else src
                src = base64.b64decode(raw_b64)

        if isinstance(src, (str, os.PathLike)):
            src_path = os.fspath(src)
            if not os.path.exists(src_path):
                raise FileNotFoundError(f"trigger image not found: {src_path}")
            fname = os.path.basename(dest_name) if dest_name else os.path.basename(src_path)
            dest_path = os.path.join(target_abs, fname)
            if os.path.abspath(src_path) != os.path.abspath(dest_path):
                shutil.copy2(src_path, dest_path)
            manifested.append(fname)
        elif hasattr(src, "save"):
            fname = os.path.basename(dest_name) if dest_name else f"image_{idx:02d}.png"
            if not os.path.splitext(fname)[1]:
                fname += ".png"
            dest_path = os.path.join(target_abs, fname)
            src.save(dest_path)
            manifested.append(fname)
        elif isinstance(src, (bytes, bytearray)):
            fname = os.path.basename(dest_name) if dest_name else f"image_{idx:02d}.png"
            dest_path = os.path.join(target_abs, fname)
            with open(dest_path, "wb") as f:
                f.write(src)
            manifested.append(fname)
        else:
            raise TypeError(f"Unsupported image entry at index {idx}: {type(src).__name__}")

    return manifested


def trigger(instruction,
            accept_edits,
            target_folder,
            additional_read_folders=None,
            additional_write_folders=None,
            silent = True,
            sandbox = "--sandbox",
            allowed_commands=None,
            images=None,
            on_process_start=None):


    """
    Triggers coding agent in a given folder with optional read and write access to other folders.
    If `images` is provided, manifests those images into `target_folder` before running the agent.
    """
    os.makedirs(target_folder, exist_ok=True)
    print(f"[mome_delegate.trigger] working in: {os.path.abspath(target_folder)}", flush=True)
    print("[mome_delegate.trigger] ---- Prompt ----", flush=True)
    print(str(instruction or ""), flush=True)
    print("[mome_delegate.trigger] ----------------", flush=True)
    if images:
        _manifest_images_to_folder(images, target_folder)

    additional_read_folders = list(additional_read_folders or [])
    additional_write_folders = list(additional_write_folders or [])

    # Automatically grant read access to local 3B venv and shared my_libs if they exist on disk
    for default_read_dir in (
        os.path.expanduser("~/3B"),
        os.path.expanduser("~/Codes/my_libs"),
    ):
        if os.path.exists(default_read_dir) and default_read_dir not in additional_read_folders:
            additional_read_folders.append(default_read_dir)

    raw_commands = list(DEFAULT_ALLOWED_COMMANDS)
    if allowed_commands:
        if isinstance(allowed_commands, str):
            extra = [p.strip() for p in allowed_commands.replace("\n", ",").split(",") if p.strip()]
        elif isinstance(allowed_commands, (list, tuple, set)):
            extra = [str(p).strip() for p in allowed_commands if str(p).strip()]
        else:
            extra = []
        for c in extra:
            if c not in raw_commands:
                raw_commands.append(c)

    normalized_command_rules = []
    for c in raw_commands:
        rule = _normalize_command_rule(c)
        if rule and rule not in normalized_command_rules:
            normalized_command_rules.append(rule)

    write_set = set(additional_write_folders)
    read_only_folders = [arf for arf in additional_read_folders if arf not in write_set]

    params = dict(
        toolPermission="proceed-in-sandbox",
        permissions=dict(
            allow=(
                [str("read_file({})".format(arf)) for arf in additional_read_folders]
                + [str("read_file({})".format(awf)) for awf in additional_write_folders]
                + [str("write_file({})".format(awf)) for awf in additional_write_folders]
                + normalized_command_rules
            ),
            deny=(
                [str("write_file({})".format(arf)) for arf in read_only_folders]
                + ["read_url(*)", "execute_url(*)"]
            ),
        ),
    )

    # Always use `-p` (non-interactive print mode) when capturing output so `agy`
    # exits as soon as it finishes the task instead of waiting for interactive stdin.
    silent_flag = "-p"

    agy_path = shutil.which("agy")
    if agy_path is None:
        agy_path = os.path.join(os.path.expanduser("~"), ".local", "bin", "agy")

    cmd = [
        agy_path,
        silent_flag,
        instruction,
        "--output-format",
        "json",
    ]
    if sandbox and str(sandbox).strip():
        cmd.append(str(sandbox).strip())
    cmd.extend([
        "--mode",
        accept_edits,
        "--settings",
        str(json.dumps(params)),
    ])

    # Use temporary files instead of OS pipes for stdout/stderr so that if the agent
    # or any test/script it runs spawns a background child process that inherits FDs,
    # waiting on `agy` does not block forever waiting for pipe EOF.
    with tempfile.TemporaryFile(mode="w+t", encoding="utf-8", errors="replace") as out_f, \
         tempfile.TemporaryFile(mode="w+t", encoding="utf-8", errors="replace") as err_f:
        proc = subprocess.Popen(
            cmd,
            cwd=target_folder,
            stdin=subprocess.DEVNULL,
            stdout=out_f,
            stderr=err_f,
            start_new_session=True,
        )
        if on_process_start is not None:
            try:
                on_process_start(proc)
            except Exception as e:
                print(f"[mome_delegate.trigger] on_process_start callback failed: {e}")
        proc.wait()

        out_f.seek(0)
        err_f.seek(0)
        raw_stdout = out_f.read()
        stderr_text = err_f.read()

    # Parse JSON output from `agy --output-format json` to extract response text + token usage
    stdout_text = raw_stdout
    parsed_meta = None
    for candidate in (raw_stdout.strip(), *(line.strip() for line in reversed(raw_stdout.splitlines()) if line.strip().startswith("{"))):
        if not candidate:
            continue
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict) and ("response" in obj or "usage" in obj):
                parsed_meta = obj
                stdout_text = str(obj.get("response") or "")
                break
        except Exception:
            continue

    print("---- Results ----", flush=True)
    print(stdout_text, flush=True)
    if parsed_meta is not None:
        usage = parsed_meta.get("usage") or {}
        status = parsed_meta.get("status", "UNKNOWN")
        turns = parsed_meta.get("num_turns", "?")
        dur = parsed_meta.get("duration_seconds")
        dur_str = f"{dur:.2f}s" if isinstance(dur, (int, float)) else "?"
        print(
            f"[mome_delegate.trigger] done | status={status} | turns={turns} | duration={dur_str} | "
            f"tokens: total={usage.get('total_tokens', 0):,} "
            f"(in={usage.get('input_tokens', 0):,}, out={usage.get('output_tokens', 0):,}, "
            f"thinking={usage.get('thinking_tokens', 0):,}, cache_read={usage.get('cache_read_tokens', 0):,})",
            flush=True,
        )
    if stderr_text.strip():
        print("---- Stderr ----", flush=True)
        print(stderr_text, flush=True)
    return stdout_text

