"""설정 도움말 다이얼로그."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QTabWidget, QTextBrowser, QDialogButtonBox
)
from PySide6.QtCore import Qt

_GOOGLE_HELP = """
<h2>Google Workspace API 설정 가이드</h2>

<h3>1단계 — Google Cloud Console 프로젝트</h3>
<ol>
  <li><a href="https://console.cloud.google.com/">console.cloud.google.com</a> 접속</li>
  <li>상단 프로젝트 선택 → <b>새 프로젝트</b> 생성</li>
  <li><b>API 및 서비스 → 라이브러리</b> 검색창에서 <b>Admin SDK API</b> → 사용 설정</li>
</ol>

<h3>2단계 — 서비스 계정 생성</h3>
<ol>
  <li><b>IAM 및 관리자 → 서비스 계정</b> → <b>서비스 계정 만들기</b></li>
  <li>이름 입력 후 완료</li>
  <li>생성된 서비스 계정 클릭 → <b>키</b> 탭 → <b>키 추가 → JSON</b></li>
  <li>다운로드된 JSON 파일을 안전한 위치에 저장하고, 설정 창에서 경로를 지정하세요</li>
</ol>

<h3>3단계 — Domain-Wide Delegation 설정</h3>
<ol>
  <li><a href="https://admin.google.com/">admin.google.com</a> → <b>보안 → API 제어</b></li>
  <li><b>도메인 위임 관리</b> → <b>새로 추가</b></li>
  <li>서비스 계정의 <b>클라이언트 ID</b> 입력 (JSON 파일 내 <code>client_id</code> 값)</li>
  <li>OAuth 범위 입력:<br>
      <code>https://www.googleapis.com/auth/admin.directory.user,https://www.googleapis.com/auth/admin.directory.orgunit</code></li>
</ol>

<h3>4단계 — WAM 설정</h3>
<ul>
  <li><b>서비스 계정 파일</b>: 2단계에서 다운받은 JSON 파일 경로</li>
  <li><b>관리자 이메일</b>: Google Workspace 도메인 관리자 계정 이메일</li>
  <li><b>도메인</b>: 학교 도메인 (예: e-mirim.hs.kr)</li>
</ul>

<h3>자주 묻는 질문</h3>
<b>Q. "권한 없음" 오류가 발생합니다</b><br>
A. Domain-Wide Delegation 설정이 완료되었는지 확인하세요. 설정 후 최대 수 분이 소요될 수 있습니다.<br><br>

<b>Q. 서비스 계정 JSON 파일은 어디에 두어야 하나요?</b><br>
A. 프로젝트 폴더 내 <code>credentials/</code> 폴더를 권장합니다. 이 폴더는 .gitignore에 포함되어 있어 Git에 업로드되지 않습니다.
"""

_ADOBE_HELP = """
<h2>Adobe Creative Cloud API 설정 가이드</h2>

<h3>필수 권한</h3>
<p>Adobe Admin Console에서 <b>시스템 관리자</b> 권한이 필요합니다.</p>

<h3>1단계 — Adobe Developer Console 프로젝트</h3>
<ol>
  <li><a href="https://developer.adobe.com/console/">developer.adobe.com/console</a> 접속</li>
  <li><b>새 프로젝트 만들기</b></li>
  <li><b>프로젝트에 API 추가</b> → <b>User Management API</b> 선택</li>
  <li>인증 방식으로 <b>OAuth 서버 간(Server-to-Server)</b> 선택</li>
</ol>

<h3>2단계 — 자격증명 확인</h3>
<ol>
  <li>프로젝트 페이지에서 <b>OAuth 서버 간 자격증명</b> 클릭</li>
  <li><b>Client ID</b>와 <b>Client Secret</b> 복사 → WAM 설정에 입력</li>
</ol>

<h3>3단계 — Org ID 확인</h3>
<ol>
  <li><a href="https://adminconsole.adobe.com/">adminconsole.adobe.com</a> → <b>설정 → 조직 정보</b></li>
  <li><b>조직 ID</b> 복사 (형식: XXXXXXXX@AdobeOrg)</li>
</ol>

<h3>4단계 — 제품 프로필 이름 확인</h3>
<ol>
  <li>Adobe Admin Console → <b>제품</b> → 원하는 제품 클릭</li>
  <li>제품 프로필 이름 확인 (예: "All Apps", "Creative Cloud All Apps")</li>
  <li>WAM 설정의 <b>제품 프로필</b> 항목에 정확히 입력</li>
</ol>

<h3>자주 묻는 질문</h3>
<b>Q. "403 Forbidden" 오류가 발생합니다</b><br>
A. Adobe Developer Console 프로젝트에 User Management API가 추가되었는지 확인하세요.<br><br>

<b>Q. 라이선스 수가 표시되지 않습니다</b><br>
A. Admin Console에서 제품이 올바르게 구매·할당되어 있는지 확인하세요.<br><br>

<b>Q. Federated ID와 Enterprise ID의 차이는?</b><br>
A. 학교 도메인(@e-mirim.hs.kr 등)을 소유하고 있다면 Federated ID를 사용하세요. WAM은 기본적으로 Federated ID를 사용합니다.
"""


class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("도움말 — API 설정 가이드")
        self.resize(700, 550)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        tabs = QTabWidget()

        google_browser = QTextBrowser()
        google_browser.setOpenExternalLinks(True)
        google_browser.setHtml(_GOOGLE_HELP)
        tabs.addTab(google_browser, "Google Workspace")

        adobe_browser = QTextBrowser()
        adobe_browser.setOpenExternalLinks(True)
        adobe_browser.setHtml(_ADOBE_HELP)
        tabs.addTab(adobe_browser, "Adobe Creative Cloud")

        layout.addWidget(tabs)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.accept)
        layout.addWidget(buttons)
