"""설정 로딩·저장 모듈 — 환경변수, .env, OS 키체인을 우선순위 순으로 사용."""

import os
from dataclasses import dataclass, field, fields, asdict
from pathlib import Path
from typing import Any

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

_SERVICE_NAME = "WAM-workspace-adobe-manager"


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

    return cfg


def save_config(cfg: AppConfig) -> None:
    """설정을 OS 키체인에 저장."""
    if not _KEYRING_OK:
        raise RuntimeError(
            "keyring 패키지가 설치되지 않았습니다: pip install keyring"
        )
    for f in fields(cfg):
        if f.name.startswith("_"):
            continue
        keyring.set_password(_SERVICE_NAME, f.name, getattr(cfg, f.name))
