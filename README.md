# Workspace & Adobe Manager (WAM)

학교 **Google Workspace** 계정과 **Adobe Creative Cloud** 라이선스를 하나의 데스크톱 앱으로 통합 관리하는 도구입니다.

> Windows · macOS · Linux 지원 | Python 3.10+ / PySide6

---

## 주요 기능

| 기능 | 설명 |
|------|------|
| Google 계정 관리 | 생성·수정·삭제, 조직 단위(OU) 지정 |
| Adobe 라이선스 관리 | CC 사용자 추가·삭제, 라이선스 부여·회수, 잔여 시트 현황 |
| CSV 일괄 처리 | 학생 명단을 CSV로 한 번에 등록·내보내기 |
| 설정 UI | API 자격증명을 앱 내에서 입력·저장 (OS 키체인 사용) |
| 도움말 | API 신청 단계별 가이드, FAQ |
| Dry-run 모드 | 실제 변경 없이 사전 검증 |

---

## 빠른 시작

### 1. 저장소 복제

```bash
git clone https://github.com/progh2/aodbeaccmanager.git
cd aodbeaccmanager
```

### 2. 환경 설정

```bash
# 가상환경 생성 (권장)
python -m venv .venv

# 활성화
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 의존성 설치
pip install -r requirements.txt
```

### 3. 자격증명 설정

앱을 실행한 뒤 **메뉴 → 환경설정** 에서 입력하거나, 환경변수 파일로 설정할 수 있습니다.

```bash
cp .env.example .env
# .env 파일을 열어 값을 채워 넣으세요
```

### 4. 실행

```bash
# Windows
run.cmd

# macOS / Linux
bash run.sh
```

또는 직접 실행:

```bash
python src/main.py
```

---

## 사전 준비 사항

### Google Workspace API

1. [Google Cloud Console](https://console.cloud.google.com/) 접속
2. 프로젝트 생성 → **API 및 서비스 → 라이브러리** → `Admin SDK API` 사용 설정
3. **IAM 및 관리자 → 서비스 계정** → 서비스 계정 생성
4. 서비스 계정 → **키 추가 → JSON** 다운로드 → `credentials/google-sa.json` 에 저장
5. Google Admin Console → **보안 → API 제어 → 도메인 위임 관리** → 서비스 계정 클라이언트 ID 등록
   - 허용 범위: `https://www.googleapis.com/auth/admin.directory.user`
6. **환경설정** 에서 서비스 계정 파일 경로와 관리자 이메일 입력

### Adobe Creative Cloud API

1. [Adobe Developer Console](https://developer.adobe.com/console/) 접속 (System Administrator 권한 필요)
2. 프로젝트 생성 → **API 추가 → User Management API** 선택
3. **OAuth Server-to-Server** 자격증명 선택
4. `Client ID`, `Client Secret` 복사
5. Adobe Admin Console → **설정 → 조직 정보** 에서 `Org ID` 확인
6. **환경설정** 에서 위 세 값 입력

---

## 환경변수 (`.env`)

| 변수 | 설명 | 예시 |
|------|------|------|
| `GOOGLE_SERVICE_ACCOUNT_FILE` | 서비스 계정 JSON 경로 | `credentials/google-sa.json` |
| `GOOGLE_ADMIN_EMAIL` | 관리자 계정 이메일 | `admin@e-mirim.hs.kr` |
| `GOOGLE_DOMAIN` | 학교 도메인 | `e-mirim.hs.kr` |
| `ADOBE_CLIENT_ID` | Adobe OAuth Client ID | `abc123...` |
| `ADOBE_CLIENT_SECRET` | Adobe OAuth Client Secret | `p8e-...` |
| `ADOBE_ORG_ID` | Adobe 조직 ID | `ABCD1234@AdobeOrg` |
| `ADOBE_PRODUCT_PROFILE` | 제품 프로필 이름 | `All Apps` |

---

## CSV 형식

일괄 등록 시 사용하는 CSV 파일 형식입니다.

```csv
이름,이메일,임시비밀번호,학과,학년
홍길동,hong@e-mirim.hs.kr,Temp1234!,소프트웨어과,1
```

결과 파일 (`result_YYYYMMDD.csv`) 에는 `google_status`, `adobe_status` 열이 추가됩니다.

---

## 릴리스 실행 파일

GitHub Releases 탭에서 운영체제별 단독 실행 파일을 내려받을 수 있습니다.

| 파일 | 운영체제 |
|------|---------|
| `WAM-windows.exe` | Windows 10+ |
| `WAM-macos` | macOS 12+ |
| `WAM-linux` | Ubuntu 22.04+ |

---

## 기여 방법

1. 이슈 탭에서 버그 / 기능 요청 등록
2. `feature/이슈번호-설명` 브랜치 생성 후 PR

---

## 라이선스

MIT License
