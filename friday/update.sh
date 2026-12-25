#!/bin/bash
# ============================================================================
# FRIDAY OS - cap nhat len ban moi cua tac gia Javis OS, KHONG BAO GIO xung dot.
#
#   bash friday/update.sh            # lay ban moi nhat tu GitHub cua tac gia
#   bash friday/update.sh <ref>      # (thu nghiem) dung mot commit/nhanh co san
#
# Vi sao khong "git merge" binh thuong: rebrand.py doi chu va mau tren hang nghin dong,
# tac gia sua cac dong do gan nhu moi ngay, nen gop binh thuong xung dot lien tuc (da thu
# 14/11/2026). Cach o day: lay NGUYEN cay ma cua tac gia, giu thu muc friday/, chay lai
# rebrand.py, ghi thanh mot commit gop (2 cha) de lich su van noi voi ban cua tac gia.
# Hong o bat ky buoc nao truoc khi luu thi tra ve dung ban cu.
# ============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "!! Co sua doi chua luu trong ma FRIDAY. Luu (commit) hoac bo truoc khi cap nhat."
  exit 1
fi

REF="${1:-}"
if [ -z "$REF" ]; then
  git remote get-url upstream >/dev/null 2>&1 || \
    git remote add upstream https://github.com/blogminhquy/javis-os.git
  echo "-> Dang lay ban moi cua tac gia..."
  git fetch -q upstream main
  REF=FETCH_HEAD
fi
NEW=$(git rev-parse "${REF}^{commit}")
OLD=$(git rev-parse HEAD)

if git merge-base --is-ancestor "$NEW" HEAD; then
  echo "OK FRIDAY OS da o ban moi nhat ($(tr -d '[:space:]' < VERSION))."
  exit 0
fi
VER=$(git show "${NEW}:VERSION" | tr -d '[:space:]')
echo "-> Cap nhat len Javis OS ${VER}..."

rollback() {
  echo "!! Cap nhat hong, dang tra ve ban cu..."
  git merge --abort 2>/dev/null || true
  git reset -q --hard "$OLD"
  echo "   Da tra ve ban cu. Khong mat gi."
}
trap rollback ERR

# 1. Ghi nhan gop ma khong doi gi (de commit sau co 2 cha).
git merge -q --no-commit --no-ff -s ours "$NEW" >/dev/null
# 2. Thay toan bo ma bang ban cua tac gia, roi lay lai thu muc friday/ cua minh.
git read-tree -u --reset "$NEW"
git checkout "$OLD" -- friday
# 3. Ap lai FRIDAY: ten, mau, bang mau, logo, va.
python3 friday/rebrand.py
# 4. Cac bai kiem thu da chinh cho FRIDAY. Khong ap duoc thi giu ban cua tac gia (chi la kiem thu).
if ! git apply --3way friday/tests.patch >/dev/null 2>&1; then
  git checkout "$NEW" -- tests
  echo "!! friday/tests.patch khong con khop: giu bai kiem thu cua tac gia, vai bai se do vi doi chu 'Javis'."
fi
git add -u
git add friday
# File FRIDAY them vao dashboard/ (friday-*.js, bieu tuong) khong co trong ban goc: "add -u" bo qua, phai them tay.
git add dashboard/friday-*.js
# Trang gioi thieu GitHub cua FRIDAY (rebrand.py chep tu friday/trang-github.md), ban goc khong co.
git add .github/README.md
git commit -q -m "Cap nhat len Javis OS ${VER} va ap lai FRIDAY OS (friday/update.sh)"
trap - ERR

# 5. Thu vien Python moi (neu tac gia them).
if [ -x .venv/bin/pip ]; then
  .venv/bin/pip install -q -r requirements.txt || echo "!! Cai thu vien Python loi: chay lai lenh nay khi co mang."
fi
# 6. Cai lai plugin rieng cua FRIDAY (friday/plugins/) vao server/plugins/, giu trang thai bat/tat.
if [ -f friday/plugins/cai-dat.sh ]; then
  bash friday/plugins/cai-dat.sh || echo "!! Cai plugin rieng cua FRIDAY loi: chay lai 'bash friday/plugins/cai-dat.sh' de xem."
fi
echo "OK Da cap nhat FRIDAY OS len ${VER}. Khoi dong lai FRIDAY de dung ban moi."
