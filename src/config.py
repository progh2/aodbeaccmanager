"""설정 로딩·저장 모듈 — 환경변수 → OS 키체인 → 암호화 파일 순서로 사용."""

import base64
import hashlib
import json
import os
import platform
import socket
from dataclasses import dataclass, fields
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    import keyring
    _KEYRING_OK = True
except ImportError:
    _KEYRING_OK = False

try:
    from cryptography.fernet import Fernet
    _CRYPTO_OK = True
except ImportError:
    _CRYPTO_OK = False

_SERVICE_NAME = "WAM-workspace-adobe-manager"
_CONFIG_FILE = Path.home() / ".config" / "wam" / "settings.enc"


def _machine_key() -> bytes:
    """머신 고유값에서 Fernet 키 파생 — cryptography 없이도 호출 가능."""
    seed = f"{socket.gethostname()}:{platform.node()}:{os.getlogin()}"
    digest = hashlib.sha256(seed.encode()).digest()
    return base64.urlsafe_b64encode(digest)


@dataclass
class AppConfig:
    # Google
    google_service_account_file: str = ""
    google_admin_email: str = ""
    google_domain: str = "e-mirim.hs.kr"
    # Adobe
    adobe_client_id: str = ""
    adobe_client_secret: str = ""
    adobe_org_id: str = ""
    adobe_product_profile: str = "All Apps"
    adobe_country_code: str = "KR"

    _SENSITIVE = {"adobe_client_secret", "google_service_account_file"}

    def is_google_ready(self) -> bool:
        return bool(
            self.google_service_account_file
            and self.google_admin_email
            and self.google_domain
        )

    def is_adobe_ready(self) -> bool:
        return bool(
            self.adobe_client_id
            and self.adobe_client_secret
            and self.adobe_org_id
        )

    def to_dict(self, mask_sensitive: bool = False) -> dict[str, str]:
        d: dict[str, str] = {}
        for f in fields(self):
            if f.name.startswith("_"):
                continue
            v = getattr(self, f.name)
            if mask_sensitive and f.name in self._SENSITIVE:
                d[f.name] = "***" if v else ""
            else:
                d[f.name] = v
        return d


def _env(key: str) -> str:
    return os.getenv(key, "").strip()


def load_config() -> AppConfig:
    """환경변수 → OS 키체인 순서로 설정을 읽어 AppConfig를 반환."""
    cfg = AppConfig(
        google_service_account_file=_env("GOOGLE_SERVICE_ACCOUNT_FILE"),
        google_admin_email=_env("GOOGLE_ADMIN_EMAIL"),
        google_domain=_env("GOOGLE_DOMAIN") or "e-mirim.hs.kr",
        adobe_client_id=_env("ADOBE_CLIENT_ID"),
        adobe_client_secret=_env("ADOBE_CLIENT_SECRET"),
        adobe_org_id=_env("ADOBE_ORG_ID"),
        adobe_product_profile=_env("ADOBE_PRODUCT_PROFILE") or "All Apps",
        adobe_country_code=_env("ADOBE_COUNTRY_CODE") or "KR",
    )

    if _KEYRING_OK:
        for f in fields(cfg):
            if not getattr(cfg, f.name):
                stored = keyring.get_password(_SERVICE_NAME, f.name)
                if stored:
                    object.__setattr__(cfg, f.name, stored)
    else:
        file_data = _load_from_file()
        for f in fields(cfg):
            if not getattr(cfg, f.name) and f.name in file_data:
                object.__setattr__(cfg, f.name, file_data[f.name])

    return cfg


def save_config(cfg: AppConfig) -> None:
    """keyring → 암호화 파일 순으로 설정 저장."""
    if _KEYRING_OK:
        for f in fields(cfg):
            if f.name.startswith("_"):
                continue
            keyring.set_password(_SERVICE_NAME, f.name, getattr(cfg, f.name))
        return

    _save_to_file(cfg)


def _save_to_file(cfg: AppConfig) -> None:
    _CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {
        f.name: getattr(cfg, f.name)
        for f in fields(cfg)
        if not f.name.startswith("_")
    }
    raw = json.dumps(data).encode()

    if _CRYPTO_OK:
        token = Fernet(_machine_key()).encrypt(raw)
        _CONFIG_FILE.write_bytes(token)
    else:
        # 최후 fallback: base64 인코딩 (경고 발행)
        import warnings
        warnings.warn(
            "cryptography 패키지가 없어 설정을 약한 방식으로 저장합니다. "
            "pip install cryptography 를 권장합니다.",
            UserWarning,
            stacklevel=3,
        )
        _CONFIG_FILE.write_bytes(base64.b64encode(raw))

    _CONFIG_FILE.chmod(0o600)


def _load_from_file() -> dict[str, str]:
    if not _CONFIG_FILE.exists():
        return {}
    raw = _CONFIG_FILE.read_bytes()
    try:
        if _CRYPTO_OK:
            data = json.loads(Fernet(_machine_key()).decrypt(raw))
        else:
            data = json.loads(base64.b64decode(raw))
        return {k: v for k, v in data.items() if isinstance(v, str)}
    except Exception:
        return {}


# ── 설정 내보내기 / 가져오기 ─────────────────────────────────────────

_SAFE_FIELDS = {
    "google_admin_email", "google_domain",
    "adobe_client_id", "adobe_org_id",
    "adobe_product_profile", "adobe_country_code",
}
_SECRET_FIELDS = {"adobe_client_secret", "google_service_account_file"}


def export_config(cfg: AppConfig, path: Path) -> None:
    """민감 정보(Secret, SA 파일 경로)를 제외한 설정을 JSON으로 내보내기."""
    data = {
        f.name: getattr(cfg, f.name)
        for f in fields(cfg)
        if not f.name.startswith("_") and f.name in _SAFE_FIELDS
    }
    data["_wam_version"] = "0.2"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def import_config(path: Path, current_cfg: AppConfig) -> AppConfig:
    """JSON 파일에서 공개 설정만 읽어 현재 설정에 병합한다."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw.pop("_wam_version", None)
    kwargs = {
        f.name: raw.get(f.name, getattr(current_cfg, f.name))
        for f in fields(current_cfg)
        if not f.name.startswith("_")
    }
    return AppConfig(**kwargs)
