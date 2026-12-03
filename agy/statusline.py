#!/usr/bin/env python3
"""
Custom status line script for Antigravity CLI (agy).
Renders status line following the format:
Model  [██░░░░░░░░] 16% · 5h 8% (1h45m) 7d 2% (6d17h) · $4.28 +326/-17
"""

import ctypes
from datetime import datetime, timezone
import json
import os
import subprocess
import sys
import time

# Configure UTF-8 encoding for Windows standard streams
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8")

APP_DATA_DIR = os.path.join(os.path.expanduser("~"), ".gemini", "antigravity-cli")
QUOTA_CACHE_PATH = os.path.join(APP_DATA_DIR, "quota_cache.json")
LAST_INPUT_CACHE_PATH = os.path.join(APP_DATA_DIR, "last_statusline_input.json")


def read_stdin_robust():
    """
    Reads stdin without hanging, handling Windows anonymous pipes cleanly
    and avoiding byte-vs-char length mismatches on multi-byte UTF-8 streams.
    """
    if sys.platform == "win32":
        try:
            import msvcrt
            fd = sys.stdin.fileno()
            handle = msvcrt.get_osfhandle(fd)
            avail = ctypes.c_ulong()

            total_wait_ms = 0
            while total_wait_ms < 400:
                res = ctypes.windll.kernel32.PeekNamedPipe(
                    ctypes.c_void_p(handle),
                    None, 0, None,
                    ctypes.byref(avail),
                    None
                )
                if not res or avail.value > 0:
                    break
                time.sleep(0.01)
                total_wait_ms += 10

            if res and avail.value > 0:
                chunks = []
                while True:
                    res = ctypes.windll.kernel32.PeekNamedPipe(
                        ctypes.c_void_p(handle),
                        None, 0, None,
                        ctypes.byref(avail),
                        None
                    )
                    if res and avail.value > 0:
                        chunk = os.read(fd, avail.value)
                        if not chunk:
                            break
                        chunks.append(chunk)
                    else:
                        # Small grace check in case writer is still flushing
                        time.sleep(0.005)
                        res2 = ctypes.windll.kernel32.PeekNamedPipe(
                            ctypes.c_void_p(handle),
                            None, 0, None,
                            ctypes.byref(avail),
                            None
                        )
                        if res2 and avail.value > 0:
                            continue
                        break
                return b"".join(chunks).decode("utf-8", errors="replace")
            return ""
        except Exception:
            pass

    if not sys.stdin.isatty():
        try:
            return sys.stdin.read()
        except Exception:
            return ""
    return ""


def format_seconds_duration(total_seconds):
    """
    Formats a duration in seconds into a compact relative string:
    e.g., 6d22h, 4d5h, 1h45m, 45m.
    """
    try:
        total_seconds = int(total_seconds)
    except Exception:
        return ""

    if total_seconds <= 0:
        return ""

    days = total_seconds // 86400
    rem = total_seconds % 86400
    hours = rem // 3600
    minutes = (rem % 3600) // 60

    if days > 0:
        return f"{days}d{hours}h" if hours > 0 else f"{days}d"
    elif hours > 0:
        return f"{hours}h{minutes}m" if minutes > 0 else f"{hours}h"
    else:
        return f"{max(1, minutes)}m"


def format_relative_time(raw_time_str, reset_in_seconds=None):
    """
    Converts reset_in_seconds or ISO 8601 timestamps (e.g. 2026-11-09T10:31:12Z)
    to compact relative time strings such as 1h45m, 6d22h, or 45m.
    """
    if reset_in_seconds is not None:
        try:
            sec = int(reset_in_seconds)
            if sec > 0:
                return format_seconds_duration(sec)
        except Exception:
            pass

    if not raw_time_str:
        return ""

    time_str = str(raw_time_str).strip()
    if "T" in time_str or ("-" in time_str and ":" in time_str):
        try:
            cleaned = time_str.replace("Z", "+00:00")
            dt = datetime.fromisoformat(cleaned)
            now = datetime.now(timezone.utc)
            diff = dt - now
            return format_seconds_duration(int(diff.total_seconds()))
        except Exception:
            pass

    return time_str


def get_git_diff_stats(cwd):
    """
    Computes total added and deleted lines (+add/-del) across
    unstaged and staged changes in the given working directory.
    """
    if not cwd or not os.path.isdir(cwd):
        return None

    try:
        verify = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=1
        )
        if verify.returncode != 0 or verify.stdout.strip() != "true":
            return None

        diff_unstaged = subprocess.run(
            ["git", "diff", "--numstat"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=1
        )

        diff_staged = subprocess.run(
            ["git", "diff", "--cached", "--numstat"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=1
        )

        adds = 0
        dels = 0
        for out in (diff_unstaged.stdout, diff_staged.stdout):
            for line in out.splitlines():
                parts = line.strip().split()
                if len(parts) >= 2:
                    if parts[0].isdigit():
                        adds += int(parts[0])
                    if parts[1].isdigit():
                        dels += int(parts[1])

        return adds, dels
    except Exception:
        return None


def render_progress_bar(percentage, length=10):
    """
    Renders a block progress bar using Unicode block elements:
    [██░░░░░░░░] 16%
    """
    pct = max(0.0, min(100.0, float(percentage)))
    filled_count = int(round((pct / 100.0) * length))
    filled_count = max(0, min(length, filled_count))
    empty_count = length - filled_count

    bar = "█" * filled_count + "░" * empty_count
    return f"[{bar}] {int(round(pct))}%"


def load_and_sync_quota_data(payload):
    """
    Extracts quota / rate-limit buckets from payload and persists them
    to quota_cache.json, or loads from cache if payload has no quota yet.
    """
    quota = payload.get("quota")
    if quota and isinstance(quota, dict):
        try:
            # Persist live quota (without static reset_in_seconds so cached ISO reset_time stays dynamic)
            cleaned_cache = {}
            for k, v in quota.items():
                if isinstance(v, dict):
                    entry = dict(v)
                    if "reset_time" in entry and "reset_in_seconds" in entry:
                        del entry["reset_in_seconds"]
                    cleaned_cache[k] = entry
                else:
                    cleaned_cache[k] = v
            with open(QUOTA_CACHE_PATH, "w", encoding="utf-8") as f:
                json.dump(cleaned_cache, f, indent=2)
        except Exception:
            pass
        return quota

    if os.path.exists(QUOTA_CACHE_PATH):
        try:
            with open(QUOTA_CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    return None


def extract_used_percentage(val):
    """
    Computes used quota percentage (0..100) from an Antigravity quota bucket.
    Handles remaining_fraction (0.0..1.0), Go omitempty when remaining_fraction == 0,
    and explicit percentage fields.
    """
    if "remaining_fraction" in val and val["remaining_fraction"] is not None:
        rem = float(val["remaining_fraction"])
        used = max(0.0, min(100.0, (1.0 - rem) * 100.0))
    elif "remaining_percentage" in val and val["remaining_percentage"] is not None:
        used = max(0.0, min(100.0, 100.0 - float(val["remaining_percentage"])))
    elif "used_percentage" in val and val["used_percentage"] is not None:
        used = max(0.0, min(100.0, float(val["used_percentage"])))
    elif "percentage" in val and val["percentage"] is not None:
        used = max(0.0, min(100.0, float(val["percentage"])))
    elif "reset_time" in val or "reset_in_seconds" in val:
        # In Go StatusLineQuotaBucket, RemainingFraction has `json:"remaining_fraction,omitempty"`.
        # When a live bucket omits remaining_fraction, 0.0 remains (100% consumed).
        used = 100.0
    else:
        used = 0.0

    if used <= 0.001:
        return 0
    if used < 1.0:
        return 1
    return int(round(used))


def select_normalized_quota(quota_data, model_name=""):
    """
    Selects the relevant 5h and 7d/weekly buckets for the active model
    (including model-specific buckets like gemini-argon-wtu-weekly) and
    formats them into concise strings:
    e.g. "5h 0% 7d 4% (6d22h)" or "5h 8% (1h45m) 7d 2% (6d17h)"
    """
    if not quota_data or not isinstance(quota_data, dict):
        return None, None

    model_lower = model_name.lower()
    is_gemini = "gemini" in model_lower
    is_3p = any(
        k in model_lower
        for k in ["claude", "opus", "sonnet", "haiku", "gpt", "openai", "anthropic", "o1", "o3"]
    )

    known_variants = ("argon", "flash", "pro", "ultra", "opus", "sonnet", "haiku")
    active_variants = [v for v in known_variants if v in model_lower]

    best_5h = None
    best_5h_score = -999
    best_7d = None
    best_7d_score = -999

    for key, val in quota_data.items():
        k = key.lower()
        if not isinstance(val, dict):
            continue

        # Filter out buckets belonging strictly to another model family
        if is_gemini and "3p" in k:
            continue
        if is_3p and "gemini" in k:
            continue

        score = 0
        if is_gemini and "gemini" in k:
            score += 10
        elif is_3p and "3p" in k:
            score += 10
        elif k in ("5h", "7d", "weekly"):
            score += 5

        for v in known_variants:
            if v in k:
                if v in active_variants:
                    score += 25
                else:
                    score -= 15

        pct = extract_used_percentage(val)
        raw_reset = val.get("resets_in") or val.get("reset_time") or val.get("resets_at") or ""
        reset_sec = val.get("reset_in_seconds")

        # When a live bucket is completely unused (remaining_fraction >= 1.0),
        # the backend returns a synthetic `now + window` timestamp on every poll
        # rather than an active countdown. Only show the countdown when the window
        # is active (pct > 0) or when an explicit static `resets_in` is provided.
        rem_frac = val.get("remaining_fraction")
        if rem_frac is not None and float(rem_frac) >= 1.0 and pct == 0:
            rel_time = ""
        else:
            rel_time = format_relative_time(raw_reset, reset_in_seconds=reset_sec)

        item = {
            "key": key,
            "percentage": pct,
            "rel_time": rel_time
        }

        if "5h" in k or "5-hour" in k or "five_hour" in k:
            if score > best_5h_score:
                best_5h_score = score
                best_5h = item

        if "week" in k or "7d" in k or "seven_day" in k:
            if score > best_7d_score:
                best_7d_score = score
                best_7d = item

    str_5h = None
    if best_5h:
        suffix = f" ({best_5h['rel_time']})" if best_5h["rel_time"] else ""
        str_5h = f"5h {best_5h['percentage']}%{suffix}"

    str_7d = None
    if best_7d:
        suffix = f" ({best_7d['rel_time']})" if best_7d["rel_time"] else ""
        str_7d = f"7d {best_7d['percentage']}%{suffix}"

    return str_5h, str_7d


def assemble_status_line(model_str, bar_str, q_5h, q_7d, cost_str, git_str, max_width=100):
    """
    Assembles the status line, ensuring it fits comfortably within terminal_width.
    """
    def build(inc_7d=True, inc_cost=True, inc_git=True, compact_model=False):
        name = model_str.split()[0] if compact_model else model_str
        sections = [f"{name}  {bar_str}"]

        q_list = []
        if q_5h:
            q_list.append(q_5h)
        if inc_7d and q_7d:
            q_list.append(q_7d)
        if q_list:
            sections.append(" ".join(q_list))

        meta = []
        if inc_cost and cost_str:
            meta.append(cost_str)
        if inc_git and git_str:
            meta.append(git_str)
        if meta:
            sections.append(" ".join(meta))

        return " · ".join(sections)

    # 1. Full layout
    res = build(inc_7d=True, inc_cost=True, inc_git=True)
    if len(res) <= max_width:
        return res

    # 2. Drop clean git (+0/-0)
    if git_str == "+0/-0":
        res = build(inc_7d=True, inc_cost=True, inc_git=False)
        if len(res) <= max_width:
            return res

    # 3. Drop cost if $0.00
    if cost_str == "$0.00":
        res = build(inc_7d=True, inc_cost=False, inc_git=False)
        if len(res) <= max_width:
            return res

    # 4. Drop 7d bucket, keep 5h
    res = build(inc_7d=False, inc_cost=False, inc_git=False)
    if len(res) <= max_width:
        return res

    # 5. Shorten model name
    return build(inc_7d=False, inc_cost=False, inc_git=False, compact_model=True)


def main():
    raw_input = read_stdin_robust()
    payload = {}
    if raw_input.strip():
        try:
            payload = json.loads(raw_input)
            with open(LAST_INPUT_CACHE_PATH, "w", encoding="utf-8") as df:
                df.write(raw_input)
        except Exception:
            payload = {}

    if not payload and os.path.exists(LAST_INPUT_CACHE_PATH):
        try:
            with open(LAST_INPUT_CACHE_PATH, "r", encoding="utf-8") as df:
                payload = json.load(df)
        except Exception:
            payload = {}

    # Terminal width constraint
    term_width = payload.get("terminal_width") or 90

    # 1. Model Name (prefer live settings.json if user just switched model, else payload)
    model_obj = payload.get("model") or {}
    model_name = model_obj.get("display_name") or model_obj.get("name")

    if not model_name:
        settings_path = os.path.join(APP_DATA_DIR, "settings.json")
        if os.path.exists(settings_path):
            try:
                with open(settings_path, "r", encoding="utf-8") as f:
                    settings = json.load(f)
                    model_name = settings.get("model")
            except Exception:
                pass

    if not model_name:
        model_name = "Gemini"

    # Extract effort if available
    effort = model_obj.get("effort")
    if not effort and " (" in model_name and ")" in model_name:
        effort = model_name.split(" (", 1)[1].rstrip(")")

    # Base model name without existing parenthesized tags
    if " (" in model_name and not model_name.startswith("Opus"):
        model_name = model_name.split(" (")[0]

    # Append effort tag if present
    if effort and str(effort).lower() not in ("none", "off", "0", "false"):
        effort_str = effort.capitalize() if isinstance(effort, str) else str(effort)
        model_name = f"{model_name} ({effort_str})"

    # 2. Context Window Usage
    cw = payload.get("context_window") or {}
    used_pct = cw.get("used_percentage")
    if used_pct is None:
        used_tokens = cw.get("total_input_tokens") or cw.get("input_tokens") or cw.get("total_tokens") or 0
        total_tokens = cw.get("context_window_size") or 1048576
        used_pct = (used_tokens / total_tokens * 100.0) if total_tokens else 0.0

    bar_str = render_progress_bar(used_pct, length=10)

    # 3. Quotas / Rate Limits (Normalized to concise 5h and 7d)
    quota_data = load_and_sync_quota_data(payload)
    q_5h, q_7d = select_normalized_quota(quota_data, model_name)

    # 4. Cost
    cost_obj = payload.get("cost") or {}
    total_usd = cost_obj.get("total_usd")
    if total_usd is None:
        total_usd = payload.get("total_usd")

    cost_str = f"${total_usd:.2f}" if total_usd is not None else None

    # 5. Git Diff Stats (+add/-del)
    ws_obj = payload.get("workspace") or {}
    cwd = (
        payload.get("cwd")
        or payload.get("project_dir")
        or payload.get("current_dir")
        or ws_obj.get("project_dir")
        or ws_obj.get("current_dir")
        or ws_obj.get("root")
        or os.getcwd()
    )
    git_stats = get_git_diff_stats(cwd)
    git_str = f"+{git_stats[0]}/-{git_stats[1]}" if git_stats is not None else None

    # 6. Assemble line respecting width
    status_line = assemble_status_line(
        model_name,
        bar_str,
        q_5h,
        q_7d,
        cost_str,
        git_str,
        max_width=term_width
    )

    sys.stdout.write(status_line)
    sys.stdout.flush()


if __name__ == "__main__":
    main()
