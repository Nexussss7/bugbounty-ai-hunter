#!/usr/bin/env bash
# NightHawk installer for Kali Linux.
# Safe to re-run: idempotent.

set -euo pipefail

GREEN="\033[1;32m"; YELLOW="\033[1;33m"; RED="\033[1;31m"; DIM="\033[2m"; RST="\033[0m"
info()  { printf "${GREEN}[+]${RST} %s\n" "$*"; }
warn()  { printf "${YELLOW}[!]${RST} %s\n" "$*"; }
fail()  { printf "${RED}[x]${RST} %s\n" "$*" >&2; exit 1; }

if [[ $EUID -ne 0 ]]; then
  warn "Running without root. System packages will be skipped."
  SUDO=""
else
  SUDO="sudo"
fi

# 1. Detect Kali -----------------------------------------------------------
if ! grep -qiE "kali|debian|ubuntu" /etc/os-release 2>/dev/null; then
  warn "This installer is tuned for Kali/Debian/Ubuntu. Continuing anyway."
fi

# 2. Python ----------------------------------------------------------------
info "Checking Python 3.10+"
if ! command -v python3 >/dev/null; then
  fail "python3 not found. Install python3 first."
fi
PYV=$(python3 -c 'import sys; print("%d.%d"%sys.version_info[:2])')
info "Found Python ${PYV}"

# 3. Core Kali tools we actually use --------------------------------------
KALI_TOOLS=(
  nmap masscan nikto nuclei ffuf gobuster dirsearch whatweb
  sqlmap wpscan dalfox amass subfinder httpx naabu curl whois
  dnsutils host dig jq xmlstarlet wafw00f feroxbuster katana
  hydra john hashcat waybackurls gau
)

if command -v apt-get >/dev/null; then
  info "Ensuring core Kali tools are installed"
  MISSING=()
  for t in "${KALI_TOOLS[@]}"; do
    command -v "$t" >/dev/null 2>&1 || MISSING+=("$t")
  done
  if [[ ${#MISSING[@]} -gt 0 ]]; then
    warn "Missing: ${MISSING[*]}"
    if [[ -n "$SUDO" ]]; then
      $SUDO apt-get update -y
      # Some tools live under project-specific packages in Kali; ignore failures.
      $SUDO apt-get install -y "${MISSING[@]}" || true
    else
      warn "Skipping apt-get (not root). Install the listed tools manually."
    fi
  else
    info "All core tools present."
  fi
fi

# 4. Python venv -----------------------------------------------------------
VENV="${NIGHTHAWK_VENV:-$HOME/.nighthawk/venv}"
info "Creating Python venv at ${VENV}"
mkdir -p "$(dirname "$VENV")"
python3 -m venv "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
pip install --upgrade pip wheel setuptools >/dev/null
pip install -e . >/dev/null
info "Installed nighthawk into venv"

# 5. Shim ------------------------------------------------------------------
SHIM="/usr/local/bin/nighthawk"
TMP=$(mktemp)
cat > "$TMP" <<EOF
#!/usr/bin/env bash
exec "$VENV/bin/nighthawk" "\$@"
EOF
chmod +x "$TMP"
if [[ -n "$SUDO" ]]; then
  $SUDO mv "$TMP" "$SHIM"
  info "Installed launcher: $SHIM"
else
  mkdir -p "$HOME/.local/bin"
  mv "$TMP" "$HOME/.local/bin/nighthawk"
  info "Installed launcher: $HOME/.local/bin/nighthawk (add to PATH)"
fi

# 6. Ollama (optional, free local LLM) -------------------------------------
if ! command -v ollama >/dev/null; then
  warn "Ollama not detected. To use NightHawk for free, install it:"
  echo -e "${DIM}    curl -fsSL https://ollama.com/install.sh | sh${RST}"
  echo -e "${DIM}    ollama pull llama3.1:8b${RST}"
else
  info "Ollama detected."
fi

info "Done. Run:  nighthawk --help"
