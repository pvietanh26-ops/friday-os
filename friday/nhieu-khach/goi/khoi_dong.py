"""Chạy trong container của MỘT khách, trước khi FRIDAY lên: đặt chat chạy bằng khóa API của khách và cài plugin đi kèm.
"""
import os
import re
import shutil
import sys
from pathlib import Path

APP = Path(os.environ.get("FRIDAY_APP", "/app"))
sys.path.insert(0, str(APP / "server"))
import config  # noqa: E402

PLUGIN = ("friday-noi-dung",)      # Zalo Auto cố ý không kèm: dùng cổng Zalo không chính thức, nick của khách dễ bị hạn chế


def dat_ai(m: dict) -> None:
    """Chat chạy bằng khóa API của khách. `api_key` ép lại mỗi lần khởi động: để `subscription` thì FRIDAY dùng gói thuê bao."""
    m["claude_auth"] = "api_key"
    if not (m.get("main") or {}).get("provider"):
        m["main"] = {"provider": "anthropic-api", "model": "claude-sonnet-5-5"}
        m["engine"] = "anthropic-api"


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
    with config._SETTINGS_LOCK:
        cfg = config.read_settings()
        dat_ai(cfg.setdefault("model", {}))
        config.write_settings(cfg)
    dich = Path(os.environ["JAVIS_STATE_DIR"]) / "plugins"
    dich.mkdir(parents=True, exist_ok=True)
    for slug in PLUGIN:
        cai_plugin(slug, dich)


if __name__ == "__main__":
    main()
