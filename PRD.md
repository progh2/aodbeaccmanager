# PRD — Workspace & Adobe Manager (WAM)

**버전** 0.1 | **작성일** 2026-08-06 | **작성자** Gihun Ham

---

## 1. 배경 및 목적

학교 IT 관리자는 매 학기 수백 명의 학생 계정을 Google Workspace와 Adobe Creative Cloud에 동시에 등록·삭제해야 한다. 현재는 Google Admin Console과 Adobe Admin Console을 각각 수작업으로 오가며 처리하고 있어 시간 낭비와 실수가 잦다.

**WAM**은 두 플랫폼을 하나의 데스크톱 앱으로 통합해 계정 생성·수정·삭제·라이선스 관리를 자동화한다. 누구나 자신의 학교 API 키를 설정 창에 입력하기만 하면 바로 사용할 수 있도록 설계한다.

---

## 2. 사용자

| 역할 | 설명 |
|------|------|
| 학교 IT 관리자 | 주 사용자. Google·Adobe 계정을 관리하는 담당자 |
| 행정 직원 | CSV로 학생 명단을 올려 일괄 처리하는 보조 사용자 |

---

## 3. 범위 (Scope)

### In-Scope
- Google Workspace 계정 CRUD (생성·조회·수정·삭제)
- Google 조직 단위(Organizational Unit, OU) 지정 및 변경
- Adobe Creative Cloud 사용자 등록 / 라이선스 부여·회수·삭제
- Adobe 라이선스 잔여량 현황 조회
- CSV 일괄 가져오기 / 결과 내보내기
- 설정 UI (API 자격증명, 학교 도메인, 제품 프로필)
- 도움말 (설정 가이드, API 신청 방법)
- Windows / macOS / Linux 실행 파일 빌드

### Out-of-Scope (v1 기준)
- Microsoft 365 연동
- 모바일 앱
- 다중 학교 동시 관리 (단일 도메인 전제)

---

## 4. 기능 요구사항

### 4-1. Google Workspace 관리 (탭 1)

| 기능 | 설명 | 우선순위 |
|------|------|----------|
| 계정 목록 조회 | 전체 사용자 목록을 테이블로 표시 (이름·이메일·OU·최근 로그인) | P0 |
| 계정 검색 | 이름·이메일·OU 기준 필터 | P0 |
| 계정 생성 | 단건 폼 입력 / CSV 일괄 | P0 |
| 계정 수정 | 이름·OU·임시 비밀번호 변경 | P1 |
| 계정 삭제 | 단건 또는 선택 다중 삭제 | P0 |
| OU 관리 | OU 목록 조회, 계정 일괄 이동 | P1 |
| 비밀번호 초기화 | 선택 계정에 임시 비밀번호 설정 | P1 |
| CSV 내보내기 | 현재 목록을 CSV로 저장 | P1 |

### 4-2. Adobe CC 관리 (탭 2)

| 기능 | 설명 | 우선순위 |
|------|------|----------|
| 사용자 목록 조회 | Adobe 조직 전체 사용자 + 제품 프로필 표시 | P0 |
| 라이선스 현황 | 제품별 총 시트 수 / 사용 중 / 잔여 | P0 |
| 사용자 추가 | Federated ID로 추가 + 라이선스 부여 | P0 |
| 라이선스 부여 / 회수 | 기존 사용자에게 제품 프로필 추가·제거 | P0 |
| 사용자 삭제 | 단건 또는 선택 다중 삭제 | P0 |
| Google 연동 추가 | Google 탭 선택 계정을 Adobe에 일괄 등록 | P1 |

### 4-3. 설정 (메뉴 → 환경설정)

| 항목 | 설명 |
|------|------|
| Google 서비스 계정 파일 | JSON 키 파일 경로 선택기 |
| Google 관리자 이메일 | Domain-Wide Delegation 위임 계정 |
| 학교 도메인 | 예: e-mirim.hs.kr |
| Adobe Client ID / Secret | OAuth Server-to-Server 자격증명 |
| Adobe Org ID | Admin Console → 설정 → 조직 정보 |
| Adobe 제품 프로필 | 예: All Apps |
| 자격증명 저장 방식 | OS 키체인 (권장) 또는 로컬 암호화 파일 |

### 4-4. 도움말 (설정 창 내 탭)

- Google Cloud Console 서비스 계정 생성 + Domain-Wide Delegation 단계별 가이드
- Adobe Developer Console OAuth Server-to-Server 자격증명 생성 가이드
- FAQ (공통 오류 메시지 → 해결책)

---

## 5. 비기능 요구사항

| 항목 | 기준 |
|------|------|
| 플랫폼 | Windows 10+, macOS 12+, Ubuntu 22.04+ |
| 런타임 | Python 3.10+ / 배포 시 단독 실행 파일 (PyInstaller) |
| UI 프레임워크 | PySide6 |
| API 재시도 | 오류 시 1회 재시도, 실패 시 UI에 오류 메시지 표시 |
| 보안 | 자격증명을 로그·화면에 노출하지 않음. OS 키체인 우선 저장 |
| 응답성 | API 호출은 별도 스레드(QThread)로 처리, UI 블로킹 없음 |
| 국제화 | 한국어 기본, 향후 다국어 확장 고려 (Qt i18n 구조 준비) |

---

## 6. 마일스톤

| 버전 | 목표 | 예상 완료 |
|------|------|-----------|
| v0.1 | 프로젝트 기반 + 설정 UI + 도움말 | M1 |
| v0.2 | Google Workspace 관리 전체 | M2 |
| v0.3 | Adobe CC 관리 전체 | M3 |
| v1.0 | 통합 테스트 + 배포 빌드 + 릴리스 | M4 |

---

## 7. 기술 스택

```
PySide6            — UI
google-api-python-client + google-auth — Google Admin SDK
requests           — Adobe UMAPI HTTP
keyring            — OS 키체인 자격증명 저장
PyInstaller        — 단독 실행 파일 빌드
```

---

## 8. 데이터 흐름

```
[CSV / 폼 입력]
      │
      ▼
[WAM 앱 (PySide6)]
  ├── Google Admin SDK ──► Google Workspace
  └── Adobe UMAPI ────────► Adobe Admin Console
      │
      ▼
[result_YYYYMMDD.csv / UI 결과 표시]
```
