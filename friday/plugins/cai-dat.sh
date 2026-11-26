#!/bin/bash
# ============================================================================
# FRIDAY OS - cai cac plugin rieng cua FRIDAY vao Friday dang chay.
#
#   bash friday/plugins/cai-dat.sh            # cai/cap nhat moi plugin trong friday/plugins/
#   bash friday/plugins/cai-dat.sh --kiem     # chi chay bai kiem thu, khong cai
#
# Ma goc nam o friday/plugins/<slug>/ (git giu, friday/update.sh khong dung toi).
# Ban chay nam o <JAVIS_STATE_DIR>/plugins/<slug>/ (mac dinh server/plugins/, git bo qua),
# la noi Friday nap "plugin toan cuc". Cap nhat ban tac gia khong xoa thu muc nay.
#
# Giu nguyen trang thai BAT/TAT anh da chon tren trang Plugins: lan cai dau plugin nam TAT,
# lan sau chep ma moi nhung giu dong `enabled:` cua ban dang chay.
# Bai kiem thu chay TRUOC khi chep: do thi khong cai.
# ============================================================================
set -euo pipefail
cd "$(dirname "$0")/../.."
GOC="$PWD"
PY="$GOC/.venv/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"
STATE="${JAVIS_STATE_DIR:-$GOC/server}"
DICH="$STATE/plugins"

kiem() {
  local d="$1"
  [ -d "$d/tests" ] || return 0
  echo "-> Kiem thu $(basename "$d")..."
  (cd "$d" && "$PY" -I -W ignore -m unittest discover -s tests -t . -q) || { echo "!! Kiem thu $(basename "$d") DO, khong cai."; return 1; }
}

for d in "$GOC"/friday/plugins/*/; do
  d="${d%/}"
  [ -f "$d/plugin.yaml" ] || continue
  slug="$(basename "$d")"
  kiem "$d" || exit 1
  [ "${1:-}" = "--kiem" ] && continue
  mkdir -p "$DICH"
  bat="false"
  if [ -f "$DICH/$slug/plugin.yaml" ] && grep -qE '^enabled:[[:space:]]*true' "$DICH/$slug/plugin.yaml"; then
    bat="true"
  fi
  tam="$(mktemp -d "${TMPDIR:-/tmp}/friday-plugin-moi.XXXXXX")"
  (cd "$d" && tar --exclude='tests' --exclude='__pycache__' --exclude='*.pyc' -cf - .) | (cd "$tam" && tar -xf -)
  sed -i.bak -E "s/^enabled:.*/enabled: $bat/" "$tam/plugin.yaml" && rm -f "$tam/plugin.yaml.bak"
  cu="$(mktemp -d "${TMPDIR:-/tmp}/friday-plugin-cu.XXXXXX")"
  [ -d "$DICH/$slug" ] && mv "$DICH/$slug" "$cu/"
  mv "$tam" "$DICH/$slug"
  rm -rf "$cu"
  echo "OK Da cai $slug vao $DICH/$slug (trang thai: $([ "$bat" = true ] && echo BAT || echo TAT))"
done
echo "Xong. Plugin moi cai nam TAT: bat o trang Plugins cua Friday. Doi ma luong nen thi khoi dong lai Friday."
