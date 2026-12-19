# book-tracker

> 이 파일이 canonical 작업 지침이다. `CLAUDE.md`(Claude Code)와 `AGENTS.md`(Codex)는 같은 파일이다(symlink). Claude Code·Codex 공통.

## 모델 역할과 검수 범위 (2026-11-18)

사용자 첨부 `image(20261027-023447).png`의 「추천하는 4단계 AI 작업 구조」를 이 프로젝트의 작업 배분 기준으로 적용한다.

| 모델 | 이미지의 역할 | 담당 범위 | 권장 업무 건수 비율 |
| --- | --- | --- | --- |
| Astra 6.3 | 총괄 책임자 | 전체 계획·작업 배분·아키텍처·최종 검수 | 5% |
| Sol 6.2 | 수석 개발자 | 복잡한 로직·DB·버그 | 20% |
| Terra 6.1 | 주력 개발자 | UI·페이지·일반 코딩 | 55% |
| Luna | 반복 작업 담당 | 분류·형식 변환·단순 생성 | 20% |

- 주 모델이 Astra 6.3이든 Sol 6.2든 계획·배분과 최종 검수는 주 모델이 맡는다. 짧은 일은 직접 처리하고, 독립적으로 나눌 수 있는 일은 필요한 부분만 수행할 수 있는 가장 가벼운 모델에 맡겨 토큰을 아낀다. 주 모델은 같은 결과를 동일 모델에 다시 검토시키지 않고 담당 모델이 보고한 결과와 테스트 근거를 통합한다. 표의 비율은 업무 건수 기준 권장 시작점이다.
- Astra·Sol·Terra의 기본 모델 ID는 `gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-6.1-terra`다. 작업 시작 시 실행 도구의 선택 가능 모델 목록에서 같은 계열의 더 최신 정식 버전이 확인되면 해당 역할에 자동 배정한다. 사용자가 버전을 지정하면 그 지시를 우선한다.
- Terra는 개별 문서 수정·UI 개선·링크 점검 등 일반 작업과 해당 변경의 상세 코드 검수·자동 테스트를 맡는다. Sol은 여러 파일에 걸친 복잡한 개발·DB·버그와 그 범위의 상세 검수·테스트를 맡는다. Luna는 반복 작업의 결과를 먼저 자체 확인하고 필요한 자동 테스트를 실행한다.
- 기존 프로젝트의 영역별 검증 역할·독립 검증·품질 게이트는 유지하며, 해당 검증은 작업에 맞는 실행 모델에 배정한다. 검증 보고에는 변경 범위, 실행 명령과 결과, 남은 실패·중대 위험 및 판단이 필요한 사항을 간결하게 담는다.
- 주 모델의 최종 검수는 보고된 근거에 대한 핵심 판단, 중대 위험 확인, 최종 요약으로 제한한다. 사소한 변경마다 코드를 줄 단위로 다시 읽거나, 이미 통과한 상세 점검·테스트를 반복하거나, 전체 감사를 재수행하지 않는다.
- 테스트 실패, 중요한 로직 변경, 실행 모델이 판단하기 어려운 사안만 주 모델에 올린다. 추가 상세 검증이 필요하면 해당 실행 모델에 구체적인 범위를 지정하고 결과를 받는다. 새 실패나 변경된 근거 없이 반복 점검 루프를 만들지 않는다.
- 모델을 선택·위임할 수 없는 환경에서는 실제 실행 모델과 제약을 보고한다. 다른 모델이 수행한 것처럼 기록하거나 역할만으로 검증 통과를 선언하지 않는다.

## 프로젝트 개요

- 서비스명: 맘스북스 / book-tracker
- 형태: 프레임워크 없는 순수 HTML/CSS/JavaScript 모바일 우선 독서기록 웹앱
- 호스팅: Vercel 정적 사이트
- 책 검색: 카카오 API + 알라딘 API Cloudflare Worker 프록시
- 로그인/동기화: Supabase Auth + DB

주요 화면:

- `index.html`: 내 서재, 그리드/목록 토글, 검색
- `scan.html`: 바코드 스캔 + 책 검색
- `detail.html`: 책 상세, 별점, 한줄평, AR 사다리
- `recommendations.html`: 추천 도서, 출처별/연령별, 다중 선택 후 일괄 담기
- `stats.html`: 통계, 캘린더, 월간 리포트
- `share.html`: 랭킹, 공유 카드, 프로필 편집
- `settings.html`: 공개 범위, 다크모드 등

## 외부 리소스

### GitHub

- 저장소: `https://github.com/Namkicheol/book-tracker`
- 기본 브랜치: `main`
- GitHub 사용자: `Namkicheol`

### Vercel

- Production URL: `https://book-tracker-git-main-namkicheols-projects.vercel.app`
- `main` push는 production 배포, 다른 브랜치 push는 preview 배포
- 정적 사이트라 별도 빌드 명령은 없다.

### Cloudflare Worker

- Worker 이름: `book-tracker-aladin`
- Worker URL: `https://book-tracker-aladin.obangti.workers.dev`
- 코드: `worker/aladin-proxy.js`
- 설정: `worker/wrangler.toml`
- 배포: `cd worker && wrangler deploy`
- 알라딘 TTBKey는 Worker secret으로만 관리한다. 클라이언트나 지침 파일에 새로 노출하지 않는다.

### Supabase

- Project URL: `https://fjmiimpidlwuzuvnsduh.supabase.co`
- Project ref: `fjmiimpidlwuzuvnsduh`
- 클라이언트 설정: `js/config.js`의 `SUPABASE_URL`, `SUPABASE_ANON_KEY`
- `js/config.js`는 환경별 로컬 설정 파일로 취급한다.
- 스키마/마이그레이션: `SUPABASE_SCHEMA.sql`, `migrations/*.sql`

### 카카오 / 알라딘 API

- 카카오 API 키는 `js/config.js`에서 사용한다.
- 알라딘 OpenAPI 호출은 반드시 Cloudflare Worker를 경유한다. TTBKey를 브라우저 코드에 넣지 않는다.

## 로컬 개발

```bash
python3 -m http.server 8080
```

브라우저에서 `http://localhost:8080`을 연다.

- 별도 프레임워크나 번들러가 없다.
- `package.json`은 현재 앱 실행용 스크립트를 제공하지 않는다.
- `js/config.js`가 없거나 새 머신이면 `js/config.example.js`를 참고해 만든다.
- iCloud Drive 경로라 line-ending noise가 생길 수 있다. diff에서 의도하지 않은 CRLF/LF 변경을 조심한다.

## 코드 구조

- `css/`: 공통 스타일
- `js/config.js`: API 키와 환경 설정. 민감값 취급, 로컬 설정 우선
- `js/storage.js`: localStorage 기반 책/폴더/프로필 저장
- `js/supabase.js`: Supabase Auth 래퍼
- `js/sync.js`: localStorage와 Supabase 동기화
- `js/auth-ui.js`: 우상단 프로필 원 + 로그인 픽커
- `js/theme.js`: 다크모드
- `js/api.js`: 카카오/알라딘 Worker 호출
- `js/library-api.js`: 도서관정보나루 연동 스캐폴딩
- `js/recommendations.js`: 추천 페이지
- `js/detail.js`: 책 상세
- `js/stats.js`: 통계
- `js/share.js`: 공유/랭킹
- `data/`: 추천 큐레이션 JSON
- `migrations/`: Supabase SQL
- `worker/`: Cloudflare Worker

## 작업 원칙

- 사용자 요청 범위만 해결한다. 추측성 기능, 과한 설정 가능성, 불필요한 추상화는 넣지 않는다.
- 변경 전 `git status`로 사용자 WIP를 확인한다.
- 다수 파일이 이미 modified면 학교/집 iCloud 동기화 WIP일 수 있다. 본 세션 변경만 골라 작업하고, 관련 없는 변경은 건드리지 않는다.
- `git add -A`를 쓰지 않는다. 커밋 요청 시 의도한 파일만 명시적으로 stage한다.
- 인접 코드 포맷 정리, 죽은 코드 삭제, 대규모 리팩터링은 요청 없이는 하지 않는다.
- 본인이 만든 미사용 import/변수/함수는 제거한다.
- 작은 HTML/JS 수정은 브라우저 또는 정적 서버로 직접 확인한다.

## 캐시 버스터 규칙

HTML에서 JS/CSS 참조를 바꿀 때는 다음 형식을 유지한다.

```html
<script src="js/foo.js?v=YYYYMMDDa"></script>
```

- 같은 날짜에 두 번째 변경이면 `a -> b -> c`처럼 letter를 올린다.
- 신규 파일도 같은 포맷을 사용한다.

## 배포 / 커밋 워크플로

사용자가 "커밋", "배포", "Vercel 확인" 등을 요청하면 가능한 한 끝까지 수행한다.

1. `git status`, `git diff`로 변경 범위를 확인한다.
2. 의도한 파일만 `git add path/to/file`로 stage한다.
3. `main` 직접 push는 정책상 막힐 수 있으므로 PR 경로를 기본으로 한다.
4. feature 브랜치 prefix는 사용하는 도구 관례를 따른다 (Claude Code: `claude/`, Codex: `codex/`).
5. `git push -u origin <branch>`, `gh pr create`, `gh pr merge` 순서로 main에 반영한다.
6. Vercel 배포는 production deployment SHA가 main HEAD와 일치하고 state가 READY인지 확인한다.

충돌이나 미동기화 WIP가 보이면 먼저 사용자 변경을 보호한다. destructive 명령은 명시 요청 없이는 쓰지 않는다.

커밋 트레일러(`Co-Authored-By: Claude…`)는 도구 기본 동작을 따르되 강제하지 않는다. Codex 커밋에는 넣지 않는다.

## 에이전트 환경 메모

- 로컬 웹 확인이 필요하면 정적 서버를 띄운 뒤 Playwright/Browser 계열 도구로 확인한다.
- 파일 검색: rg/Grep 계열 도구를 사용한다.
- 파일 수정: apply_patch/Edit·Write 계열 도구를 사용한다.
- 플러그인/스킬은 실제 가치가 있을 때만 사용한다. 단순 조회나 소규모 수정에는 강제 적용하지 않는다.
- 네트워크가 필요한 `gh`, `wrangler`, Vercel 확인 등은 권한 승인이 필요할 수 있다. 실패하면 사용자에게 알린 뒤 재시도한다.
- 전역 지침은 `~/.claude/CLAUDE.md`(Claude Code) / `~/.codex/AGENTS.md`(Codex)를 참고한다.

## 개인정보 / 표시 정책

- 사용자 실명을 UI에 노출하지 않는다.
- 공개 표시 가능: 축약 사용자 ID, 닉네임, 아바타
- 카카오에서 가져온 닉네임도 사용자가 별명으로 변경할 수 있는 현재 구조를 유지한다.
- 랭킹 카드, 친구 리스트, 서재 헤더의 표기 규칙을 일관되게 유지한다.

## 현재 우선순위 백로그

### A. 구글 로그인 활성화

코드는 `js/supabase.js`의 `signInWithGoogle` 및 로그인 픽커 버튼까지 준비되어 있다. 남은 일은 외부 설정이다.

- Google Cloud Console OAuth Client ID 생성
- 승인된 리디렉션 URI: `https://fjmiimpidlwuzuvnsduh.supabase.co/auth/v1/callback`
- Supabase Dashboard에서 Google provider 활성화 후 Client ID/Secret 입력
- OAuth 동의 화면 테스트 사용자 등록

### B. 도서관정보나루 API 연동

참고 문서:

- `LIBRARY_API_GUIDE.md`
- `LIBRARY_API_DETAILED.md`

남은 작업:

- `LIBRARY_API_KEY` 도입 방식 결정. 도메인 제한이 어렵다면 Worker 경유 검토
- `detail.html`에 "가까운 도서관 찾기" UI 추가
- 대출 가능 여부 배지
- 사용자 위치 기반 도서관 리스트

### C. books/folders Supabase 동기화

- 신규 테이블: `books`, `folders`
- RLS: 자기 행만 read/write
- 로그인 상태에서는 `js/storage.js`가 Supabase에도 dual-write
- 비로그인 상태에서는 localStorage만 유지
- `js/sync.js`는 첫 로그인 시 books/folders도 업로드
- 충돌 해결은 `updated_at` 기준 last-write-wins
- 마이그레이션: `migrations/2026-05-27_books_folders_sync.sql` 적용됨

### D. 실제 랭킹

- `monthly_ranking` view 추가
- `share.js`의 mock ranking을 실데이터로 교체
- 기존 friends 관련 migration은 `migrations/2026-05-10_phase2-5_friends.sql` 참고

### E. 추천 데이터 수집

- 행복한아침독서 2025
- 학교도서관저널 2024-2025
- 책따세 전체

## Obsidian 운영 노트 연계 (2026-09-04)

- 보관함: `/Users/namgicheol/Documents/Obsidian/내 노트`. 공통 안내는 보관함의 `90 운영/자료 관리 원칙.md`, 이 레포의 운영 요약은 `10 교육/교육 프로젝트 목록.md` 안 `book-tracker` 프로젝트 구역을 사용한다.
- 원본 콘텐츠·코드, 이 레포의 `AGENTS.md`·`docs/`, 검증·발행 기록이 기준이다. Obsidian은 탐색·개인 메모·요약용이며 원본이나 작업 지침을 대체하지 않는다.
- 관련 작업 시작 시 위 노트를 참고하되, 오래된 요약과 현재 원본이 다르면 현재 원본을 우선한다. 사용자 요청에 따른 콘텐츠·코드·운영 변경을 완료한 경우에만 해당 프로젝트 구역에 확인일, 검증된 변경·결과, 원본 링크, 남은 일을 짧게 날짜별로 누적한다. 단순 조회·진단·검토 요청에는 노트를 쓰지 않는다.
- 공용 노트의 개인 메모·다른 프로젝트 구역·기존 기록을 덮어쓰지 않는다. 로컬 기록, 실제 확인한 상태, 미확인 사항을 구분하며 발행·배포 완료를 로컬 기록만으로 단정하지 않는다.
- 임용 개념·답안·교재 내용을 복사하거나 새로 번역하지 않고 검증된 원본 링크 위주로 연결한다. 이 레포의 용어·저작권 규칙은 그대로 적용한다.
- 토큰·세션·개인정보·구독자 데이터·대용량 미디어를 보관함에 복사하지 않는다. 원본 파일을 이동하거나 원본 폴더를 보관함 안에 symlink로 노출하지 않는다.
- 보관함이 없거나 접근할 수 없어도 원본 작업은 계속하고 노트를 갱신하지 못했음을 보고한다. 대체 보관함 생성, Sync·Publish·플러그인 설정은 별도 요청 없이 하지 않는다.
- 이 연계 방침은 외부 발행·배포·commit·push 권한을 추가하지 않는다. 기존 승인·검증·Git 정책을 따른다.
