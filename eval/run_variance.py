import argparse
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

import ollama

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import tools  # noqa: E402
from eval import run_eval  # noqa: E402

VARIANCE_DIR = REPO_ROOT / "eval" / "variance"

CONDITION_SETTINGS: dict[str, dict[str, Any]] = {
    "A": {
        "label": "Condition A (Current Defaults)",
        "rag_temperature": None,
        "rag_seed": None,
    },
    "B": {
        "label": "Condition B (RAG_TEMPERATURE=0, RAG_SEED=42)",
        "rag_temperature": "0",
        "rag_seed": "42",
    },
}


def apply_condition_env(condition: str, env: dict[str, str] | None = None) -> dict[str, str]:
    """Apply or unset RAG_TEMPERATURE and RAG_SEED for a variance condition."""
    target = dict(os.environ if env is None else env)
    cfg = CONDITION_SETTINGS[condition]
    if cfg["rag_temperature"] is None:
        target.pop("RAG_TEMPERATURE", None)
    else:
        target["RAG_TEMPERATURE"] = str(cfg["rag_temperature"])

    if cfg["rag_seed"] is None:
        target.pop("RAG_SEED", None)
    else:
        target["RAG_SEED"] = str(cfg["rag_seed"])
    return target


def warmup_models(condition: str) -> dict[str, Any]:
    """Run one unscored warm-up embedding + chat call so Ollama loads both models."""
    updated = apply_condition_env(condition)
    for k in ("RAG_TEMPERATURE", "RAG_SEED"):
        if k in updated:
            os.environ[k] = updated[k]
        else:
            os.environ.pop(k, None)

    t0 = datetime.datetime.now().astimezone()
    ollama.embeddings(model=tools.EMBED_MODEL, prompt="Warm-up embedding check.")
    options = tools.get_chat_options(tools.MAX_TOKENS)
    resp = ollama.chat(
        model=tools.CHAT_MODEL,
        messages=[{"role": "user", "content": "Warm-up check: reply OK."}],
        keep_alive=tools.OLLAMA_KEEP_ALIVE,
        options=options,
    )
    reply = (resp.get("message") or {}).get("content", "").strip()
    t1 = datetime.datetime.now().astimezone()
    return {
        "condition": condition,
        "warmup_start": t0.isoformat(),
        "warmup_end": t1.isoformat(),
        "options_used": options,
        "keep_alive": tools.OLLAMA_KEEP_ALIVE,
        "reply_preview": reply[:80],
    }


def run_single_repeat(condition: str, repeat_idx: int) -> None:
    """Execute one 25-question evaluation repeat and save JSON + Markdown with metadata."""
    VARIANCE_DIR.mkdir(parents=True, exist_ok=True)
    updated = apply_condition_env(condition)
    for k in ("RAG_TEMPERATURE", "RAG_SEED"):
        if k in updated:
            os.environ[k] = updated[k]
        else:
            os.environ.pop(k, None)

    json_path = VARIANCE_DIR / f"{condition}_r{repeat_idx}.json"
    md_path = VARIANCE_DIR / f"{condition}_r{repeat_idx}.md"

    start_iso = datetime.datetime.now().astimezone().isoformat()
    summary = run_eval.run_evaluation(
        results_json_path=json_path,
        report_md_path=md_path,
    )
    end_iso = datetime.datetime.now().astimezone().isoformat()

    chat_options = tools.get_chat_options(tools.MAX_TOKENS)
    settings_record = {
        "condition": condition,
        "label": CONDITION_SETTINGS[condition]["label"],
        "repeat": repeat_idx,
        "start_time": start_iso,
        "end_time": end_iso,
        "chat_options": chat_options,
        "keep_alive": tools.OLLAMA_KEEP_ALIVE,
        "env": {
            "RAG_TEMPERATURE": os.environ.get("RAG_TEMPERATURE"),
            "RAG_SEED": os.environ.get("RAG_SEED"),
            "RAG_N_RESULTS": str(tools.DEFAULT_N_RESULTS),
            "RAG_CANDIDATE_POOL_SIZE": str(tools.CANDIDATE_POOL_SIZE),
            "RAG_MAX_DISTANCE": str(tools.DEFAULT_MAX_DISTANCE),
            "RAG_MAX_CHUNK_CHARS": str(tools.MAX_CHUNK_CHARS),
            "RAG_MAX_TOKENS": str(tools.MAX_TOKENS),
            "RAG_GROUNDING_CHECK": str(tools.is_grounding_check_enabled()),
        },
    }
    summary["variance_run"] = settings_record
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    orig_md = md_path.read_text(encoding="utf-8")
    header_lines = [
        "# Variance Run Summary",
        "",
        f"- **Condition**: `{condition}` — {CONDITION_SETTINGS[condition]['label']}",
        f"- **Repeat**: `r{repeat_idx}`",
        f"- **Start Time**: `{start_iso}`",
        f"- **End Time**: `{end_iso}`",
        f"- **Chat Options Passed**: `{json.dumps(chat_options)}` (`keep_alive={tools.OLLAMA_KEEP_ALIVE}`)",
        (
            f"- **Environment Settings**: `RAG_TEMPERATURE={settings_record['env']['RAG_TEMPERATURE']}`, "
            f"`RAG_SEED={settings_record['env']['RAG_SEED']}`, "
            f"`RAG_N_RESULTS={settings_record['env']['RAG_N_RESULTS']}`, "
            f"`RAG_MAX_DISTANCE={settings_record['env']['RAG_MAX_DISTANCE']}`, "
            f"`RAG_MAX_CHUNK_CHARS={settings_record['env']['RAG_MAX_CHUNK_CHARS']}`, "
            f"`RAG_MAX_TOKENS={settings_record['env']['RAG_MAX_TOKENS']}`"
        ),
        "",
        "---",
        "",
    ]
    md_path.write_text("\n".join(header_lines) + orig_md, encoding="utf-8")
    print(f"Saved variance repeat {condition}_r{repeat_idx} -> {json_path} and {md_path}")


def run_condition_sequence(condition: str, repeats: int = 3) -> None:
    """Warm up once in a clean subprocess, then execute each repeat in a fresh subprocess."""
    VARIANCE_DIR.mkdir(parents=True, exist_ok=True)
    child_env = apply_condition_env(condition)

    print(f"\n=== Warming up Ollama for Condition {condition} ===")
    subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--warmup-only", "--condition", condition],
        env=child_env,
        check=True,
    )

    for idx in range(1, repeats + 1):
        print(f"\n=== Running {condition}_r{idx} ({idx}/{repeats}) ===")
        subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--single",
                "--condition",
                condition,
                "--repeat",
                str(idx),
            ],
            env=child_env,
            check=True,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run variance repeats without changing eval scoring.")
    parser.add_argument("--condition", choices=["A", "B"], required=False)
    parser.add_argument("--all", action="store_true", help="Run Condition A then Condition B sequentially.")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--warmup-only", action="store_true")
    parser.add_argument("--single", action="store_true")
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args()

    if args.warmup_only:
        if not args.condition:
            parser.error("--condition is required with --warmup-only")
        info = warmup_models(args.condition)
        warmup_log = VARIANCE_DIR / f"{args.condition}_warmup.json"
        VARIANCE_DIR.mkdir(parents=True, exist_ok=True)
        warmup_log.write_text(json.dumps(info, indent=2), encoding="utf-8")
        print(f"Warmup complete ({args.condition}): {info}")
        return

    if args.single:
        if not args.condition:
            parser.error("--condition is required with --single")
        run_single_repeat(args.condition, args.repeat)
        return

    if args.all:
        for cond in ("A", "B"):
            run_condition_sequence(cond, repeats=args.repeats)
        return

    if not args.condition:
        parser.error("Provide --condition A/B or --all")
    run_condition_sequence(args.condition, repeats=args.repeats)


if __name__ == "__main__":
    main()
