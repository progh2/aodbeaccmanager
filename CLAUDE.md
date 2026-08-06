# WAM — Workspace & Adobe Manager

## 프로젝트 개요
학교 Google Workspace + Adobe Creative Cloud 계정 통합 관리 PySide6 데스크톱 앱.

## 컨텍스트 앵커
- intent: PySide6 GUI 앱 기반 구조 완성 + GitHub 이슈 단위 개발
- changes_made: PRD, README, 코드 뼈대(src/), GitHub Actions 빌드 파이프라인
- decisions: QThread Worker로 API 비동기 처리, OS 키체인(keyring)으로 자격증명 저장
- next_steps: GitHub 저장소 공개 push → 마일스톤/이슈 등록 → M2(Google 탭 완성)부터 이슈 단위 개발

## 디렉토리 구조
```
src/
  main.py              # 진입점
  config.py            # 설정 로딩·저장 (keyring)
  google_admin.py      # Google Directory API
  adobe_umapi.py       # Adobe UMAPI
  ui/
    main_window.py     # 메인 윈도우 + 메뉴
    google_tab.py      # Google 관리 탭
    adobe_tab.py       # Adobe 관리 탭
    settings_dialog.py # 환경설정 다이얼로그
    help_dialog.py     # API 설정 도움말
    workers.py         # QThread 백그라운드 워커
.github/workflows/
  build.yml            # PyInstaller 3-OS 빌드
```

## 실행
```bash
bash run.sh          # macOS/Linux
run.cmd              # Windows
python src/main.py   # 직접 실행
```

## 마일스톤
- M1 v0.1: 기반 구조 + 설정 UI (완료)
- M2 v0.2: Google Workspace 관리 전체
- M3 v0.3: Adobe CC 관리 전체
- M4 v1.0: 릴리스 빌드
