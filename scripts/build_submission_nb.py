"""Script to generate notebooks/submission_kernel/submission.ipynb."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

root_dir = Path(__file__).resolve().parents[1]
template_dir = root_dir / "submission_template"

files_dict = {}
for name in ("agent.yaml", "configs/sampling.yaml", "eval_config.yaml", "prompts/system.md"):
    path = template_dir / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected a regular template file at {name}.")
    files_dict[name] = path.read_text(encoding="utf-8")

cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# Gemma 4 Developer Agent six-tool baseline\n",
            "\n",
            "This notebook packages the EXP-011 agent configuration for the **Gemma 4 Developer Agent Competition**.\n",
            "\n",
            "### Configuration Summary\n",
            "- **Base Model:** `gemma-4-31b-it-qat-w4a16-ct` (INT4 Quantized)\n",
            "- **Generation Config:** `temperature: 0.2`, `top_p: 0.95`, `max_output_tokens: 8192`, `thinking_budget: 4096`\n",
            "- **Evaluation Budget:** `timeout_seconds: 240`, `max_tool_calls: 28`, `max_time_minutes: 8`, `max_turns: 80`\n",
            "- **Execution:** Six tools, first source edit by turn 12, and targeted verification.\n",
            "\n",
            "**Runtime Mode:** CPU, internet disabled. Generates `/kaggle/working/submission.zip` in seconds."
        ],
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "import hashlib\n",
            "import tempfile\n",
            "import zipfile\n",
            "from pathlib import Path\n",
            "\n",
            f"FILES = {json.dumps(files_dict)}\n",
            "\n",
            "# Verify prompt contents\n",
            "assert 'agent.yaml' in FILES\n",
            "assert 'eval_config.yaml' in FILES\n",
            "assert 'configs/sampling.yaml' in FILES\n",
            "assert 'prompts/system.md' in FILES\n",
            "print(f'Loaded {len(FILES)} configuration files for packaging.')\n",
        ],
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Target output directory\n",
            "working_dir = Path('/kaggle/working') if Path('/kaggle/working').is_dir() else Path.cwd()\n",
            "zip_path = working_dir / 'submission.zip'\n",
            "\n",
            "with tempfile.TemporaryDirectory(dir=working_dir) as temporary_dir:\n",
            "    staged_zip = Path(temporary_dir) / zip_path.name\n",
            "    with zipfile.ZipFile(staged_zip, 'w', compression=zipfile.ZIP_DEFLATED) as zf:\n",
            "        for name, content in sorted(FILES.items()):\n",
            "            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))\n",
            "            info.compress_type = zipfile.ZIP_DEFLATED\n",
            "            info.external_attr = 0o100644 << 16\n",
            "            zf.writestr(info, content.encode('utf-8'))\n",
            "\n",
            "    with zipfile.ZipFile(staged_zip, 'r') as zf:\n",
            "        archive_names = set(zf.namelist())\n",
            "        if zf.testzip() is not None or archive_names != FILES.keys():\n",
            "            raise ValueError('Submission archive does not match the template.')\n",
            "    staged_zip.replace(zip_path)\n",
            "\n",
            "sha256 = hashlib.sha256(zip_path.read_bytes()).hexdigest()\n",
            "print('Successfully generated submission archive:')\n",
            "print(f'  Path: {zip_path}')\n",
            "print(f'  Size: {zip_path.stat().st_size} bytes')\n",
            "print(f'  SHA-256: {sha256}')\n",
            "print(f'  Files packaged: {sorted(archive_names)}')\n",
        ],
    },
]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
        },
    },
    "nbformat": 4,
    "nbformat_minor": 2,
}

out_nb_path = root_dir / "notebooks/submission_kernel/submission.ipynb"
out_nb_path.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=out_nb_path.parent) as temporary_dir:
    staged_notebook = Path(temporary_dir) / out_nb_path.name
    staged_notebook.write_text(json.dumps(nb, indent=1) + "\n", encoding="utf-8")
    staged_notebook.replace(out_nb_path)

print(f"Generated {out_nb_path} ({out_nb_path.stat().st_size} bytes)")
