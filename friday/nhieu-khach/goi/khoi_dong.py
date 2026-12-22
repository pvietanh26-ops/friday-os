"""Chạy trong container của MỘT khách, trước khi FRIDAY lên: nối FRIDAY vào cổng AI và cài plugin đi kèm.

Chạy lại mỗi lần khởi động: địa chỉ, khoá và danh sách model luôn theo cổng; còn model khách tự chọn thì giữ nguyên.
"""
import os
import re
import shutil
import sys
from pathlib import Path

APP = Path(os.environ.get("FRIDAY_APP", "/app"))
sys.path.insert(0, str(APP / "server"))
import adv_keys  # noqa: E402
import config  # noqa: E402

TEN = "FRIDAY"
PLUGIN = ("friday-noi-dung",)      # Zalo Auto cố ý không kèm: dùng cổng Zalo không chính thức, nick của khách dễ bị hạn chế


def noi_ai(m: dict, base: str, khoa: str, models: list) -> None:
    cu = next((g for g in adv_keys.gateways(m, adv_keys.OPENAI) if g["label"] == TEN), None)
    if cu:
        adv_keys.update(m, adv_keys.OPENAI, cu["id"], base=base, key=khoa, models=models)
    else:
        adv_keys.add(m, adv_keys.OPENAI, TEN, base, khoa, models)
    chinh = m.get("main") or {}
    if not chinh.get("provider") or (chinh["provider"] == adv_keys.OPENAI and chinh.get("model") not in models):
        m["main"] = {"provider": adv_keys.OPENAI, "model": models[0]}
        m["engine"] = adv_keys.OPENAI


def cai_plugin(slug: str, dich: Path) -> None:
    """Chép mã mới, giữ công tắc bật/tắt khách đã chọn. Lần đầu: bật."""
    nguon, noi = APP / "friday" / "plugins" / slug, dich / slug
    bat = "true"
    if (noi / "plugin.yaml").is_file():
        x = re.search(r"^enabled:\s*(\w+)", (noi / "plugin.yaml").read_text("utf-8"), re.M)
        bat = x[1] if x else bat
    tam = dich / f".{slug}.moi"
    shutil.rmtree(tam, ignore_errors=True)
    shutil.copytree(nguon, tam, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    y = tam / "plugin.yaml"
    y.write_text(re.sub(r"^enabled:.*$", f"enabled: {bat}", y.read_text("utf-8"), count=1, flags=re.M), "utf-8")
    shutil.rmtree(noi, ignore_errors=True)
    tam.rename(noi)


def main() -> None:
    models = [x.strip() for x in os.environ["FRIDAY_AI_MODEL"].split(",") if x.strip()]
    with config._SETTINGS_LOCK:
        cfg = config.read_settings()
        noi_ai(cfg.setdefault("model", {}), os.environ["FRIDAY_AI_BASE"], os.environ["FRIDAY_AI_KHOA"], models)
        config.write_settings(cfg)
    dich = Path(os.environ["JAVIS_STATE_DIR"]) / "plugins"
    dich.mkdir(parents=True, exist_ok=True)
    for slug in PLUGIN:
        cai_plugin(slug, dich)


if __name__ == "__main__":
    main()
