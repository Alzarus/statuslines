#!/usr/bin/env bash
# Claude Code status line.
# Wired up in ~/.claude/settings.json under "statusLine".
# Reads the status JSON on stdin and prints a single line.
#
# Shows: model | context-use bar | 5h/7d rate limits (with reset countdown)
#        | session cost + line churn | a cold-prompt-cache warning (only when
#        the cache is actually cold).

# Locale pt_BR usa vírgula decimal; o printf %.0f rejeitaria "42.3" vindo do JSON.
export LC_NUMERIC=C

input=$(cat)

esc=$(printf '\033')
reset="${esc}[0m"; dim="${esc}[2m"
green="${esc}[32m"; yellow="${esc}[33m"; red="${esc}[31m"; cyan="${esc}[36m"

# One jq pass: spawning a process per field is noticeably slow on Windows.
# Newline-delimited rather than tab-delimited -- tab counts as IFS whitespace,
# so `read` would collapse empty fields and shift every value after a missing one.
# macOS traz bash 3.2, sem readarray: lê linha a linha (funciona em 3.2 e 5.x).
F=()
while IFS= read -r line; do F+=("$line"); done < <(printf '%s' "$input" | jq -r '[
  (.model.display_name // ""),
  (.context_window.used_percentage // ""),
  (.rate_limits.five_hour.used_percentage // ""),
  (.rate_limits.seven_day.used_percentage // ""),
  (.cost.total_cost_usd // ""),
  (.cost.total_lines_added // 0),
  (.cost.total_lines_removed // 0),
  (if .prompt_cache.caching_observed == true and .prompt_cache.warm == false
   then (.prompt_cache.last_miss_cause.causes[0] // "unknown") else "" end),
  (.rate_limits.five_hour.resets_at // ""),
  (.rate_limits.seven_day.resets_at // "")
] | .[]' 2>/dev/null)

# The Windows-native jq.exe writes CRLF and readarray -t only drops the LF. A
# stray CR breaks every numeric parse and makes empty fields look non-empty.
# The pattern must come from a variable: $'...' is not expanded inside "${x%...}".
cr=$'\r'
F=("${F[@]%$cr}")

model="${F[0]:-}"; used="${F[1]:-}";   five="${F[2]:-}";      week="${F[3]:-}"
cost="${F[4]:-}";  added="${F[5]:-0}"; removed="${F[6]:-0}";  cold="${F[7]:-}"
five_reset="${F[8]:-}"; week_reset="${F[9]:-}"

# Format a Unix epoch (seconds) as time-until, e.g. "3d04h", "2h15m" or
# "45m". Empty when the timestamp is missing or already in the past.
countdown() {
  local target="$1" now diff h m
  [ -z "$target" ] && return
  now=$(date +%s)
  diff=$(( ${target%.*} - now ))
  [ "$diff" -le 0 ] && return
  h=$(( diff / 3600 )); m=$(( (diff % 3600) / 60 ))
  if [ "$h" -ge 24 ]; then printf '%dd%02dh' "$(( h / 24 ))" "$(( h % 24 ))"
  elif [ "$h" -gt 0 ]; then printf '%dh%02dm' "$h" "$m"
  else printf '%dm' "$m"; fi
}

# Green under 60% consumed, yellow from 60%, red from 85%.
heat() {
  if [ "$1" -ge 85 ]; then printf '%s' "$red"
  elif [ "$1" -ge 60 ]; then printf '%s' "$yellow"
  else printf '%s' "$green"; fi
}

out=""
sep="${dim} · ${reset}"

[ -n "$model" ] && out="${cyan}${model}${reset}"

if [ -n "$used" ]; then
  pct=$(printf '%.0f' "$used")
  [ "$pct" -gt 100 ] && pct=100
  [ "$pct" -lt 0 ] && pct=0
  filled=$(( (pct + 5) / 10 ))
  [ "$filled" -gt 10 ] && filled=10
  bar=""; i=0
  while [ "$i" -lt 10 ]; do
    if [ "$i" -lt "$filled" ]; then bar="${bar}█"; else bar="${bar}░"; fi
    i=$((i + 1))
  done
  out="${out}  $(heat "$pct")[${bar}] ${pct}%${reset}"
fi

# Rate-limit windows are absent until the first API response, and drop out
# again once their reset time passes.
limits=""
if [ -n "$five" ]; then
  p=$(printf '%.0f' "$five"); limits="$(heat "$p")5h ${p}%${reset}"
  rst=$(countdown "$five_reset")
  [ -n "$rst" ] && limits="${limits} ${dim}(${rst})${reset}"
fi
if [ -n "$week" ]; then
  p=$(printf '%.0f' "$week")
  [ -n "$limits" ] && limits="${limits} "
  limits="${limits}$(heat "$p")7d ${p}%${reset}"
  rst=$(countdown "$week_reset")
  [ -n "$rst" ] && limits="${limits} ${dim}(${rst})${reset}"
fi
[ -n "$limits" ] && out="${out}${sep}${limits}"

[ -n "$cost" ] && out="${out}${sep}${dim}\$$(printf '%.2f' "$cost")${reset}"
if [ "${added:-0}" != "0" ] || [ "${removed:-0}" != "0" ]; then
  out="${out} ${green}+${added}${reset}${dim}/${reset}${red}-${removed}${reset}"
fi

[ -n "$cold" ] && out="${out}${sep}${yellow}cache cold: ${cold}${reset}"

printf '%s\n' "$out"
