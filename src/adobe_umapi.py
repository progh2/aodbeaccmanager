"""Adobe User Management API (UMAPI) 래퍼 — OAuth Server-to-Server 인증."""

import logging
import time
from dataclasses import dataclass
from typing import Literal

import requests

from config import AppConfig

logger = logging.getLogger(__name__)

IMS_TOKEN_URL = "https://ims-na1.adobelogin.com/ims/token/v3"
UMAPI_BASE = "https://usermanagement.adobe.io/v2/usermanagement"


@dataclass
class AdobeUser:
    email: str
    first_name: str
    last_name: str
    identity_type: str
    status: str
    product_profiles: list[str]


@dataclass
class LicenseInfo:
    product_name: str
    total: int
    assigned: int

    @property
    def available(self) -> int:
        return max(0, self.total - self.assigned)


class AdobeSession:
    """Adobe IMS 액세스 토큰 관리 — 만료 60초 전 자동 갱신."""

    _RETRY_STATUSES = {401, 403}

    def __init__(self, cfg: AppConfig) -> None:
        self._cfg = cfg
        self._token: str | None = None
        self._expires_at: float = 0.0

    def token(self) -> str:
        if self._token and time.time() < self._expires_at - 60:
            return self._token
        self._refresh()
        return self._token  # type: ignore[return-value]

    def invalidate(self) -> None:
        """강제 토큰 무효화 — 401 수신 시 호출."""
        self._token = None
        self._expires_at = 0.0

    def _refresh(self) -> None:
        logger.debug("Adobe IMS 토큰 갱신 중…")
        resp = requests.post(
            IMS_TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": self._cfg.adobe_client_id,
                "client_secret": self._cfg.adobe_client_secret,
                "scope": "openid,AdobeID,user_management_sdk",
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        self._expires_at = time.time() + data.get("expires_in", 3600)
        logger.debug("Adobe 토큰 갱신 완료, 유효 %ds", data.get("expires_in", 3600))

    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token()}",
            "x-api-key": self._cfg.adobe_client_id,
            "Content-Type": "application/json",
        }

    def get(self, url: str, **kwargs) -> requests.Response:
        """토큰 만료(401) 시 1회 자동 갱신 후 재시도."""
        resp = requests.get(url, headers=self.headers(), **kwargs)
        if resp.status_code == 401:
            self.invalidate()
            resp = requests.get(url, headers=self.headers(), **kwargs)
        return resp

    def post(self, url: str, **kwargs) -> requests.Response:
        resp = requests.post(url, headers=self.headers(), **kwargs)
        if resp.status_code == 401:
            self.invalidate()
            resp = requests.post(url, headers=self.headers(), **kwargs)
        return resp


def list_users(cfg: AppConfig, session: AdobeSession) -> list[AdobeUser]:
    users: list[AdobeUser] = []
    page = 0
    while True:
        url = f"{UMAPI_BASE}/{cfg.adobe_org_id}/users"
        resp = session.get(url, params={"page": page}, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        for u in data.get("users", []):
            profiles = [
                p.get("productProfileName", "")
                for p in u.get("products", [])
            ]
            users.append(
                AdobeUser(
                    email=u.get("email", ""),
                    first_name=u.get("firstname", ""),
                    last_name=u.get("lastname", ""),
                    identity_type=u.get("type", ""),
                    status=u.get("status", ""),
                    product_profiles=profiles,
                )
            )
        if data.get("lastPage", True):
            break
        page += 1
    return users


def get_license_info(cfg: AppConfig, session: AdobeSession) -> list[LicenseInfo]:
    url = f"{UMAPI_BASE}/{cfg.adobe_org_id}/products"
    resp = session.get(url, timeout=30)
    resp.raise_for_status()
    result: list[LicenseInfo] = []
    for p in resp.json().get("products", []):
        for profile in p.get("productProfiles", []):
            result.append(
                LicenseInfo(
                    product_name=profile.get("productProfileName", p.get("productName", "")),
                    total=profile.get("licenseQuota", 0),
                    assigned=profile.get("userCount", 0),
                )
            )
    return result


def _action(
    cfg: AppConfig,
    session: AdobeSession,
    payload: list[dict],
) -> None:
    url = f"{UMAPI_BASE}/action/{cfg.adobe_org_id}"
    resp = session.post(url, json=payload, timeout=30)
    resp.raise_for_status()
    errors = resp.json().get("errors", [])
    if errors:
        raise RuntimeError(f"UMAPI 오류: {errors}")


def add_user(
    cfg: AppConfig,
    session: AdobeSession,
    email: str,
    first_name: str,
    last_name: str,
    product_profile: str | None = None,
    dry_run: bool = False,
) -> Literal["created", "skipped", "failed"]:
    try:
        profile = product_profile or cfg.adobe_product_profile
        if dry_run:
            logger.info("[DRY-RUN] Adobe 추가 예정: %s", email)
            return "created"

        do_list: list[dict] = [
            {
                "createFederatedID": {
                    "email": email,
                    "country": cfg.adobe_country_code,
                    "firstname": first_name,
                    "lastname": last_name,
                    "option": "ignoreIfAlreadyExists",
                }
            }
        ]
        if profile:
            do_list.append({"add": {"productConfiguration": [profile]}})

        payload = [{"user": email, "do": do_list}]
        _retry_action(lambda: _action(cfg, session, payload))
        logger.info("[OK] Adobe 사용자 추가: %s", email)
        return "created"
    except Exception as e:
        logger.error("[FAIL] Adobe 사용자 추가 (%s): %s", email, e)
        if "error code 3" in str(e).lower() or "user already exists" in str(e).lower():
            return "skipped"
        return "failed"


def update_license(
    cfg: AppConfig,
    session: AdobeSession,
    email: str,
    add_profiles: list[str] | None = None,
    remove_profiles: list[str] | None = None,
) -> bool:
    try:
        do_list: list[dict] = []
        if add_profiles:
            do_list.append({"add": {"productConfiguration": add_profiles}})
        if remove_profiles:
            do_list.append({"remove": {"productConfiguration": remove_profiles}})
        if not do_list:
            return True

        payload = [{"user": email, "do": do_list}]
        _retry_action(lambda: _action(cfg, session, payload))
        logger.info("[OK] Adobe 라이선스 수정: %s", email)
        return True
    except Exception as e:
        logger.error("[FAIL] Adobe 라이선스 수정 (%s): %s", email, e)
        return False


def remove_user(
    cfg: AppConfig,
    session: AdobeSession,
    email: str,
    dry_run: bool = False,
) -> bool:
    try:
        if dry_run:
            logger.info("[DRY-RUN] Adobe 삭제 예정: %s", email)
            return True

        payload = [
            {
                "user": email,
                "do": [{"removeFromOrg": {"deleteAccount": False}}],
            }
        ]
        _retry_action(lambda: _action(cfg, session, payload))
        logger.info("[OK] Adobe 사용자 제거: %s", email)
        return True
    except Exception as e:
        logger.error("[FAIL] Adobe 사용자 제거 (%s): %s", email, e)
        return False


def _retry_action(fn, attempts: int = 2, delay: float = 2.0):
    last_exc = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as e:
            last_exc = e
            if i < attempts - 1:
                time.sleep(delay)
    raise last_exc  # type: ignore[misc]
