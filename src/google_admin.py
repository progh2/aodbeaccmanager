"""Google Admin SDK Directory API 래퍼."""

import logging
import time
from dataclasses import dataclass
from typing import Literal

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import AppConfig

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/admin.directory.user",
    "https://www.googleapis.com/auth/admin.directory.orgunit",
]


@dataclass
class GoogleUser:
    primary_email: str
    full_name: str
    family_name: str
    given_name: str
    org_unit_path: str
    suspended: bool = False
    last_login: str = ""
    creation_time: str = ""


def _build_service(cfg: AppConfig):
    creds = service_account.Credentials.from_service_account_file(
        cfg.google_service_account_file, scopes=SCOPES
    )
    creds = creds.with_subject(cfg.google_admin_email)
    return build("admin", "directory_v1", credentials=creds)


def _parse_user(raw: dict) -> GoogleUser:
    name = raw.get("name", {})
    return GoogleUser(
        primary_email=raw.get("primaryEmail", ""),
        full_name=name.get("fullName", ""),
        family_name=name.get("familyName", ""),
        given_name=name.get("givenName", ""),
        org_unit_path=raw.get("orgUnitPath", "/"),
        suspended=raw.get("suspended", False),
        last_login=raw.get("lastLoginTime", ""),
        creation_time=raw.get("creationTime", ""),
    )


def list_users(cfg: AppConfig, query: str = "") -> list[GoogleUser]:
    """도메인의 전체 사용자 목록 반환."""
    service = _build_service(cfg)
    results: list[GoogleUser] = []
    params: dict = {
        "domain": cfg.google_domain,
        "maxResults": 500,
        "orderBy": "email",
    }
    if query:
        params["query"] = query

    while True:
        resp = service.users().list(**params).execute()
        for u in resp.get("users", []):
            results.append(_parse_user(u))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
        params["pageToken"] = page_token

    return results


def get_user(cfg: AppConfig, email: str) -> GoogleUser | None:
    service = _build_service(cfg)
    try:
        raw = service.users().get(userKey=email).execute()
        return _parse_user(raw)
    except HttpError as e:
        if e.resp.status == 404:
            return None
        raise


def create_user(
    cfg: AppConfig,
    email: str,
    full_name: str,
    temp_password: str,
    org_unit_path: str = "/",
    dry_run: bool = False,
) -> Literal["created", "skipped", "failed"]:
    try:
        service = _build_service(cfg)
        if get_user(cfg, email):
            logger.info("[SKIP] Google 계정 이미 존재: %s", email)
            return "skipped"

        name_parts = full_name.strip()
        family = name_parts[0] if len(name_parts) >= 2 else name_parts
        given = name_parts[1:] if len(name_parts) >= 2 else "-"

        body = {
            "primaryEmail": email,
            "name": {"familyName": family, "givenName": given, "fullName": full_name},
            "password": temp_password,
            "changePasswordAtNextLogin": True,
            "orgUnitPath": org_unit_path,
        }

        if dry_run:
            logger.info("[DRY-RUN] Google 계정 생성 예정: %s", email)
            return "created"

        _retry(lambda: service.users().insert(body=body).execute())
        logger.info("[OK] Google 계정 생성: %s", email)
        return "created"
    except Exception as e:
        logger.error("[FAIL] Google 계정 생성 (%s): %s", email, e)
        return "failed"


def update_user(
    cfg: AppConfig,
    email: str,
    full_name: str | None = None,
    org_unit_path: str | None = None,
    new_password: str | None = None,
    suspended: bool | None = None,
) -> bool:
    try:
        service = _build_service(cfg)
        body: dict = {}
        if full_name is not None:
            family = full_name[0] if len(full_name) >= 2 else full_name
            given = full_name[1:] if len(full_name) >= 2 else "-"
            body["name"] = {"familyName": family, "givenName": given, "fullName": full_name}
        if org_unit_path is not None:
            body["orgUnitPath"] = org_unit_path
        if new_password is not None:
            body["password"] = new_password
            body["changePasswordAtNextLogin"] = True
        if suspended is not None:
            body["suspended"] = suspended

        if not body:
            return True

        _retry(lambda: service.users().update(userKey=email, body=body).execute())
        logger.info("[OK] Google 계정 수정: %s", email)
        return True
    except Exception as e:
        logger.error("[FAIL] Google 계정 수정 (%s): %s", email, e)
        return False


def delete_user(cfg: AppConfig, email: str, dry_run: bool = False) -> bool:
    try:
        service = _build_service(cfg)
        if dry_run:
            logger.info("[DRY-RUN] Google 계정 삭제 예정: %s", email)
            return True
        _retry(lambda: service.users().delete(userKey=email).execute())
        logger.info("[OK] Google 계정 삭제: %s", email)
        return True
    except Exception as e:
        logger.error("[FAIL] Google 계정 삭제 (%s): %s", email, e)
        return False


def list_org_units(cfg: AppConfig) -> list[dict]:
    service = _build_service(cfg)
    resp = (
        service.orgunits()
        .list(customerId="my_customer", type="all")
        .execute()
    )
    return resp.get("organizationUnits", [])


def _retry(fn, attempts: int = 2, delay: float = 2.0):
    last_exc = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as e:
            last_exc = e
            if i < attempts - 1:
                time.sleep(delay)
    raise last_exc  # type: ignore[misc]
