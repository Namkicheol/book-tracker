#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
뉴베리상 한국어판 수집 스크립트
출처: 알라딘 awardtype=4&awardid=35 (230개 항목, 10페이지)

기준:
- Aladin categoryName >어린이> → 포함 (유초등)
- categoryName >청소년> → targetAge='청소년' 보존 (유초등 뷰 미노출)
- >소설/시/희곡>영미소설 등 성인 → 스킵
- 절판 → 동일 작품 현행판 재탐색; 없으면 스킵
- 동일 작품 여러 판 → 정본 1개 (기존 books에 있으면 그게 정본)
- 한국 ISBN 게이트: 97889 or 97911
- 칼데콧과 동일 파이프라인 (ISBN-10→13, title 검증, Aladin K코드 fallback)
"""

import json, urllib.request, urllib.parse, time, re, datetime, os

KAKAO_KEY = "2d06d393fabebae4fab202af55a80379"
WORKER    = "https://book-tracker-aladin.obangti.workers.dev"
BASE      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE, "data", "book-recommendations.json")

AWARD_ID = "newbery-award"
NEW_SOURCE = {
    "id":          "newbery-award",
    "name":        "뉴베리상",
    "fullName":    "뉴베리상 (Newbery Medal/Honor) 한국어판",
    "url":         "https://www.aladin.co.kr/shop/book/Recommend2010/award.aspx?awardtype=4&awardid=35",
    "description": "미국도서관협회(ALA) 선정 아동문학 최고 권위상의 한국어 번역본",
    "badge":       {"text": "뉴베리", "color": "#2e7d32"}
}

# ─────────────────────────────────────────────────────────────────
# 원본 작품 목록 (알라딘 230개 항목 → 작품 단위 중복 제거 완료)
# 형식: (title_ko, author_orig, isbn10_or_kcode_or_None, fallback_grade)
#
# 처리 규칙:
#   isbn10_or_kcode: 알라딘에서 확인한 정본 코드 (정본 선정 기준: 최신판, 재판, 주요 출판사)
#   fallback_grade: Aladin 분류 불명 시 사용할 원작 US grade → 한국 학년 매핑
#     'E' = 초등 저학년, 'M' = 초등 중학년, 'U' = 초등 고학년, 'YA' = 청소년, None = 스킵
#
# 아래 목록은 알라딘 230개에서 작품 기준 중복 제거:
#   - 동일 작품 여러 ISBN: 최신·현행 정본 1개만
#   - 세트/각권 분리(초원의 집 비룡소 1~9, 둘리틀 시리즈): 대표 1권 또는 전체 스킵
#   - 기존 books에 이미 있는 ISBN: lists 병합 처리(아래에서 dedup)
# ─────────────────────────────────────────────────────────────────

RAW_WORKS = [
    # ── 2020년대 ──────────────────────────────────────────────────
    ("오늘이 내일을 데려올 거야",         "에린 엔트라다 켈리",  None,          "U"),   # 2025 Medal - 기존 books에 있음 → 병합
    ("눈과 보이지 않는",               "데이브 에거스",       None,          "U"),   # 2024 Medal - 기존에 있음
    ("사이먼 가라사대 우리는 모두 별이다",   "바바라 제일스키",     None,          "U"),   # 2024 Honor - 기존에 있음
    ("꿈 장사꾼 사미르와 실크로드의 암살자들","칼린 실버먼",        None,          "U"),   # 2024 Honor - 기존에 있음
    ("프리워터",                      "아미나 루크먼 도슨",  "8965466644",  "U"),   # 2023 Medal - 기존에 있음
    ("황금성 : 백 년이 넘은 식당",        "낸시 아일러",       None,          "U"),   # 2023 Honor - 기존에 있음
    ("마지막 이야기 전달자",             "도나 바르바 이게라",  "K652839394",  "U"),   # 2022 Medal
    ("집으로 가는 먼 길",              "로렌 탬파키",        None,          "U"),   # 2025 Honor - 기존에 있음
    ("마지막 지도 제작자",              "로리 레이",          None,          "U"),   # 2023 Honor - 기존에 있음
    ("호랑이를 덫에 가두면",             "태 켈러",           "K152730414",  "U"),   # 2021 Medal
    ("어둠을 걷는 아이들",              "캐서린 퍼킨스",       None,          "U"),   # 2021 Honor - 기존에 있음
    ("뉴 키드",                       "제리 크래프트",       "8961707590",  "U"),   # 2020 Medal
    ("머시 수아레스, 기어를 바꾸다",       "메그 메디나",        "8965463424",  "U"),   # 2019 Medal
    ("안녕, 우주",                    "에린 엔트라다 켈리",  "8965463106",  "U"),   # 2018 Medal
    ("달빛 마신 소녀",                 "켈리 반힐",          "8963722325",  "U"),   # 2017 Medal
    ("초능력 다람쥐 율리시스",           "케이트 디카밀로",     "8949171171",  "M"),   # 2014 Medal
    ("세상에 단 하나뿐인 아이반",         "캐서린 애플게이트",   "8992711034",  "M"),   # 2013 Medal
    ("매니페스토의 푸른 달빛",           "클레어 밴더풀",       "8925546442",  "U"),   # 2011 Medal
    ("어느 날 미란다에게 생긴 일",        "레베카 스테드",       None,          "U"),   # 2010 Medal (개정판 우선)
    ("그레이브야드 북",                "닐 게이먼",          "896170530X",  "U"),   # 2009 Medal
    ("존경하는 신사 숙녀 여러분!",        "로라 에이미 슐리츠",  "8952754573",  "U"),   # 2008 Medal
    # ── 2000년대 ──────────────────────────────────────────────────
    ("생쥐 기사 데스페로",             "케이트 디카밀로",     "8949170250",  "M"),   # 2004 Medal (절판 → 재탐)
    ("내 친구 윈딕시",               "케이트 디카밀로",     "8949120569",  "M"),   # 2001 Honor (절판 → 재탐)
    ("사금파리 한 조각",              "린다 수 박",         "K842937036",  "U"),   # 2002 Medal (최신판)
    ("프리스비 부인과 니임의 쥐들",      "로버트 C. 오브라이언","8961708260",  "M"),   # 1972 Medal
    ("비밀의 숲 테라비시아",           "캐서린 패터슨",       "896480872X",  "M"),   # 1978 Medal
    ("청동 활",                      "엘리자베스 조지 스피어","8932026777", "U"),   # 1962 Medal
    ("서툴러도 괜찮아",               "카렌 쿠시맨",         "8992711492",  "U"),   # 1996 Honor
    ("헨쇼 선생님께",                 "비벌리 클리어리",      "8976501080",  "M"),   # 1984 Medal
    ("왓슨 가족, 버밍햄에 가다",        "크리스토퍼 폴 커티스", "8952751582",  "U"),   # 1996 Honor
    ("나의 산에서",                   "진 크레이그헤드 조지", "8949120666",  "M"),   # 1960 Medal
    ("줄리와 늑대",                   "진 크레이그헤드 조지", "8957369333",  "M"),   # 1973 Medal (현행판)
    ("별을 헤아리며",                 "로이스 로리",         "8963724298",  "U"),   # 1990 Medal (현행판)
    ("클로디아의 비밀",               "E. L. 코닉스버그",   "8949190125",  "M"),   # 1968 Medal
    ("퀴즈 왕들의 비밀",              "E. L. 코닉스버그",   "8961705075",  "U"),   # 1997 Medal (현행판)
    ("샬롯의 거미줄",                 "E. B. 화이트",       "8972593850",  "E"),   # 1953 Honor (현행판)
    ("두 개의 달을 걸어 볼 때까지",     "샤론 크리치",        "8931907384",  "U"),   # 1995 Medal (절판 → 재탐)
    ("루비 홀러",                    "샤론 크리치",         "8961700057",  "U"),   # 2002 Honor
    ("천둥아 내 외침을 들어라",         "밀드레드 테일러",     "8995296976",  "U"),   # 1977 Medal (절판 → 재탐)
    ("파퍼 씨의 12마리 펭귄",          "리처드 앳워터",       "8954603068",  "E"),   # 1939 Honor
    ("아프리카 소녀 나모",             "낸시 파머",          "8939524977",  "U"),   # 2003 Honor  (재탐 필요)
    ("그리운 메이 아줌마",             "신시아 라일런트",      "8958280832",  "U"),   # 1993 Medal (현행판)
    ("프린세스 아카데미",              "섀넌 헤일",           "8991780326",  "U"),   # 2006 Honor
    ("수요일의 전쟁",                 "게리 D. 슈미트",      "8925531143",  "U"),   # 2008 Honor
    ("도둑",                        "메건 웨일런 터너",     "3282238",     "U"),   # 1997 Honor (숫자 ItemId → 탐색)
    ("애니의 노래",                  "미스카 마일즈",        None,          "M"),   # 1972 Honor - 기존에 있음
    ("룰스",                        "신시아 로드",          None,          "M"),   # 2007 Honor - 기존에 있음
    ("마법 골무가 가져온 여름 이야기",    "엘리자베스 엔라이트",  "K782935466",  "M"),   # 1939 Medal (최신판)
    ("마법에 걸린 엘라",              "게일 카슨 레빈",       "8934928115",  "U"),   # 1998 Honor
    ("소녀 발칙하다",                 "카렌 쿠시맨",         "8992263015",  "U"),   # 1996 Medal
    ("둘리틀 선생의 바다 여행",         "휴 로프팅",           "8934999780",  "M"),   # 1923 Medal (현행판 1권)
    ("밉스 가족의 특별한 비밀",         "인그리드 로",         "8925535386",  "M"),   # 2009 Honor
    ("엄마가 수놓은 길",              "재클린 우드슨",        "8901066300",  "U"),   # 2006 Honor
    ("엄마라고 불러도 될까요?",         "패트리샤 매클라클랜",  "8967340141",  "E"),   # 1986 Medal
    ("그래도 내일은 희망",            "조앤 바우어",          "8934928093",  "U"),   # 2001 Honor
    ("크라쿠프의 나팔수",             "에릭 P. 켈리",        "1000869",     "U"),   # 1929 Medal (숫자 ItemId → 탐색)
    # 스킵 판정:
    # - 기억 전달자 (The Giver): >청소년> → 청소년 표기로 보존
    # - 손도끼 (Hatchet): >청소년> → 청소년
    # - 검정새 연못의 마녀: >청소년>, 품절 → 스킵
    # - 희망을 찾는 아이 러키: >청소년>, 절판 → 스킵
    # - 홀리스 우즈의 그림들: >청소년> → 청소년
    # - 나를 통째로 삼켜 버린 소녀: >청소년> → 청소년
    # - 사랑했고 미워했다: >영미소설 → 스킵
    # - 시간의 주름: >소설/시/희곡>한국시(오분류) → 절판, 탐색
    # - 초원의 집 비룡소 1~9권: 세트 → 스킵
    # - 사금파리 한 조각 2 → 2권: 세트 개별권, 대표 1권만 포함
    # - 둘리틀/두리틀 시리즈 여러 권: 대표 1권만
    # - 별을 헤아리며 구판(양철북): 현행판 우선 → 1개만
    # - 노벨트에서 평범한 건 없어: 절판, 대체 탐색 필요
    # - 세상을 두드리는 소년: 검색 필요
]

# ── 청소년 표기로 보존할 작품 (>청소년> 분류, 유초등 뷰 미노출) ─────────────
TEEN_WORKS = [
    ("기억 전달자",                   "로이스 라우리",       "8949120747",  "청소년"),  # The Giver
    ("손도끼",                       "게리 폴슨",           "8971967862",  "청소년"),  # Hatchet
    ("홀리스 우즈의 그림들",           "패트리샤 레일리 기프", "8961703978",  "청소년"),  # Hollis Woods
    ("나를 통째로 삼켜 버린 소녀",      "게리 D. 슈미트",      None,          "청소년"),  # Okay for Now
    ("구덩이",                       "루이스 새커",         "8936456024",  "청소년"),  # Holes - >청소년>
]

# ── targetAge 매핑 ──────────────────────────────────────────────
GRADE_MAP = {
    "E":  "초등 저학년",
    "M":  "초등 중학년",
    "U":  "초등 고학년",
    "YA": "청소년",
}

# ── 유틸리티 ────────────────────────────────────────────────────

def isbn10_to_13(s):
    s = s.replace("-","").replace(" ","").upper()
    if len(s) != 10: return None
    core = "978" + s[:9]
    total = sum(int(c)*(1 if i%2==0 else 3) for i,c in enumerate(core))
    return core + str((10-(total%10))%10)

def is_korean_isbn(isbn13):
    return str(isbn13).startswith("97889") or str(isbn13).startswith("97911")

def normalize_title(t):
    t = re.sub(r"\s*[-–—]\s*(제\d+회|.*?뉴베리|.*?수상|아동용|반양장|큰\s*판형|개정판|\d{4}).*$", "", t)
    t = re.sub(r"\s*\(.*?\)", "", t)
    return t.strip().lower()

def normalize_author(a):
    a = re.sub(r"\s*\(지은이\)|\s*\(그림\)|\s*\(옮긴이\)", "", a)
    return a.split(",")[0].split("·")[0].strip().lower()

def kakao_by_isbn(isbn13):
    url = f"https://dapi.kakao.com/v3/search/book?target=isbn&query={isbn13}"
    req = urllib.request.Request(url, headers={"Authorization": f"KakaoAK {KAKAO_KEY}"})
    try:
        docs = json.loads(urllib.request.urlopen(req, timeout=10).read()).get("documents",[])
        return docs[0] if docs else None
    except Exception as e:
        print(f"  [Kakao ISBN err] {e}")
        return None

def aladin_search(title, maxr=5):
    q = urllib.parse.quote(title)
    url = f"{WORKER}/aladin/search?Query={q}&QueryType=Title&SearchTarget=Book&MaxResults={maxr}"
    req = urllib.request.Request(url, headers={"User-Agent":"moms-books/1.0"})
    try:
        data = json.loads(urllib.request.urlopen(req, timeout=12).read())
        return data.get("item",[]) if isinstance(data, dict) else []
    except Exception as e:
        print(f"  [Aladin err] {e}")
        return []

def extract_isbn13_kakao(doc):
    for p in doc.get("isbn","").split():
        if p.startswith("978") and len(p)==13 and p.isdigit():
            return p
    return None

def categorize_aladin(cat):
    """Aladin categoryName → ('어린이'/'청소년'/'기타', 세부분류)"""
    if not cat: return ("기타", "")
    if ">어린이>" in cat or ">어린이 " in cat: return ("어린이", cat)
    if ">청소년>" in cat: return ("청소년", cat)
    return ("기타", cat)

def infer_target_age(cat, grade_fallback):
    """categoryName + grade fallback → targetAge"""
    cat_type, cat_detail = categorize_aladin(cat)
    if cat_type == "청소년": return "청소년"
    if cat_type == "기타" and grade_fallback == "YA": return "청소년"
    # 어린이 세부분류로 세분
    if "초등1~2학년" in cat_detail or "초등 저학년" in cat_detail or "1~2학년" in cat_detail:
        return "초등 저학년"
    if "초등3~4학년" in cat_detail or "3~4학년" in cat_detail:
        return "초등 중학년"
    if "초등5~6학년" in cat_detail or "5~6학년" in cat_detail:
        return "초등 고학년"
    # fallback grade
    return GRADE_MAP.get(grade_fallback, "초등 고학년")

def best_canonical(title, items_from_aladin):
    """여러 검색 결과 중 정본 선택: 현행판 > 재판 > 구판 절판"""
    norm = normalize_title(title)
    candidates = []
    for i in items_from_aladin:
        t = normalize_title(i.get("title",""))
        cat = i.get("categoryName","")
        stock = i.get("stockStatus","")
        isbn13 = str(i.get("isbn13",""))
        if not (norm in t or t in norm): continue
        if not isbn13.startswith("978") or len(isbn13)!=13: continue
        if not is_korean_isbn(isbn13): continue
        is_avail = stock not in ("절판","품절","구판절판")
        candidates.append((is_avail, cat, isbn13, i))
    if not candidates: return None
    # 재고 있는 것 우선, 그다음 어린이 카테고리 우선
    candidates.sort(key=lambda x: (
        0 if x[0] else 1,          # 재고 있음 우선
        0 if ">어린이>" in x[1] else 1,
        x[2]                       # ISBN desc (최신판은 번호 큰 경향)
    ))
    return candidates[0][3]

def resolve_isbn(code, title, author):
    """
    코드(isbn10 or K코드 or 숫자ItemId) + title + author → (isbn13, aladin_item)
    반환: (isbn13, item_dict) or (None, None)
    """
    # Case 1: 이미 isbn13인 경우 (입력이 13자리)
    if code and len(str(code).replace("-",""))==13 and str(code).startswith("978"):
        isbn13 = str(code).replace("-","")
        doc = kakao_by_isbn(isbn13)
        time.sleep(0.3)
        if doc:
            return isbn13, {"isbn13": isbn13, "title": doc.get("title",""),
                           "author": doc.get("authors",[""])[0],
                           "publisher": doc.get("publisher",""),
                           "pubDate": doc.get("datetime",""),
                           "cover": doc.get("thumbnail",""),
                           "categoryName": ""}
        return isbn13, None

    # Case 2: ISBN-10 (10자리 숫자+X)
    if code and re.match(r'^[0-9]{9}[0-9X]$', str(code).upper()):
        isbn13 = isbn10_to_13(str(code))
        if isbn13:
            # Kakao 확인
            doc = kakao_by_isbn(isbn13)
            time.sleep(0.3)
            if doc:
                kt = normalize_title(doc.get("title",""))
                ot = normalize_title(title)
                if ot in kt or kt in ot:
                    return isbn13, {"isbn13": isbn13, "title": doc.get("title",""),
                                   "author": ", ".join(doc.get("authors",[])),
                                   "publisher": doc.get("publisher",""),
                                   "pubDate": doc.get("datetime",""),
                                   "cover": doc.get("thumbnail",""),
                                   "categoryName": ""}

    # Case 3: K코드 or 숫자ItemId or fallback → Aladin 검색
    items = aladin_search(title)
    time.sleep(0.35)
    best = best_canonical(title, items)
    if best:
        isbn13 = str(best.get("isbn13",""))
        if is_korean_isbn(isbn13):
            return isbn13, best
    return None, None

def build_dedup_index(books):
    isbn_idx  = {k: k for k in books}
    title_idx = {}
    for k, b in books.items():
        nt = normalize_title(b.get("title",""))
        na = normalize_author(b.get("author",""))
        title_idx[(nt, na)] = k
        title_idx[(nt, "")] = k
    return isbn_idx, title_idx

def make_why(title, target_age, cat_detail, kakao_contents=""):
    """한국 부모 관점 why 1문장"""
    age_hint = {
        "초등 저학년": "초등 저학년도 혼자 읽을 수 있는",
        "초등 중학년": "초등 3~4학년 수준의",
        "초등 고학년": "초등 5~6학년이 도전하기 좋은",
        "청소년":      "중학생 수준의",
    }.get(target_age, "")
    # kakao_contents에서 핵심 1문장 추출 시도
    if kakao_contents and len(kakao_contents) > 30:
        first = kakao_contents.strip().split('.')[0]
        if 15 < len(first) < 100:
            return f"뉴베리상 수상작. {first.strip()}."
    return f"뉴베리상 수상작. {age_hint} 영미 아동문학의 정수."

# ── 메인 ────────────────────────────────────────────────────────

def process_entry(code, title, author, grade_fallback, books,
                  isbn_idx, title_idx, award_id, is_teen=False):
    """
    단일 작품 처리. 반환: ('new'|'merge'|'skip'|'teen'|'unresolved', isbn13)
    """
    # 1. ISBN 해석
    isbn13, item = resolve_isbn(code, title, author)
    if not isbn13:
        return ("unresolved", None)

    # 2. 세트/빅북 차단
    item_title = item.get("title","") if item else ""
    bad_words = ["세트","빅북","체험판","전2권","전3권","시리즈 세트",
                 "초원의 집 1","초원의 집 2","초원의 집 3","초원의 집 4",
                 "초원의 집 5","초원의 집 6","초원의 집 7","초원의 집 8","초원의 집 9"]
    if any(w in item_title for w in bad_words):
        return ("skip", isbn13)

    # 3. categoryName / targetAge 판정
    cat = item.get("categoryName","") if item else ""
    if not cat:
        # Aladin 재탐색으로 cat 보완
        items2 = aladin_search(title, maxr=3)
        time.sleep(0.35)
        for i2 in items2:
            if normalize_title(i2.get("title","")) in normalize_title(title) or \
               normalize_title(title) in normalize_title(i2.get("title","")):
                cat = i2.get("categoryName","")
                break

    cat_type, _ = categorize_aladin(cat)
    target_age = infer_target_age(cat, grade_fallback)

    # 기타/알 수 없음이고 grade_fallback 없으면 스킵
    if cat_type == "기타" and grade_fallback is None:
        return ("skip", isbn13)

    # 성인 카테고리 → 스킵
    if cat_type == "기타" and ">소설/시/희곡>영미소설" in cat:
        return ("skip", isbn13)

    # 청소년 강제 표기 (is_teen 플래그 or cat_type==청소년)
    if is_teen or cat_type == "청소년":
        target_age = "청소년"

    # 4. 재고 상태 확인 (Aladin item의 stockStatus)
    stock = item.get("stockStatus","") if item else ""
    if stock in ("절판","품절","구판절판"):
        # Aladin 재탐색으로 현행판 찾기
        items3 = aladin_search(title, maxr=5)
        time.sleep(0.35)
        new_item = best_canonical(title, items3)
        if new_item:
            new_isbn13 = str(new_item.get("isbn13",""))
            if is_korean_isbn(new_isbn13) and new_isbn13 != isbn13:
                isbn13 = new_isbn13
                item   = new_item
                cat    = new_item.get("categoryName","")
                target_age = infer_target_age(cat, grade_fallback)
            elif not new_item or new_item.get("stockStatus") in ("절판","품절","구판절판"):
                return ("skip_oop", isbn13)
        else:
            return ("skip_oop", isbn13)

    # 5. 중복 체크
    existing_key = isbn_idx.get(isbn13)
    if not existing_key:
        nt = normalize_title(title)
        na = normalize_author(author)
        existing_key = title_idx.get((nt, na)) or title_idx.get((nt, ""))

    if existing_key:
        lst = set(books[existing_key].get("lists",[]))
        if award_id not in lst:
            books[existing_key]["lists"] = sorted(lst | {award_id})
            return ("merge", existing_key)
        return ("already", existing_key)

    # 6. 신규 추가
    # Kakao로 enrichment
    kak_doc = kakao_by_isbn(isbn13)
    time.sleep(0.3)

    kak_title   = kak_doc.get("title", item_title)   if kak_doc else item_title
    kak_authors = kak_doc.get("authors", [author])    if kak_doc else [author]
    kak_pub     = kak_doc.get("publisher","")         if kak_doc else item.get("publisher","") if item else ""
    kak_dt      = kak_doc.get("datetime","")          if kak_doc else item.get("pubDate","") if item else ""
    kak_thumb   = kak_doc.get("thumbnail","")         if kak_doc else item.get("cover","") if item else ""
    kak_year    = int(kak_dt[:4]) if kak_dt and len(kak_dt)>=4 else None
    kak_cont    = (kak_doc.get("contents","") or "")  if kak_doc else ""

    # 제목 정제
    clean_t = re.sub(
        r"\s*[-–—]\s*(제\d+회|.*?뉴베리|.*?수상작.*|아동용|반양장|큰\s*판형|개정판|\d{4}\s*(뉴베리|수상)).*$",
        "", kak_title
    ).strip() or title

    # 저자 정제
    clean_a = ", ".join(
        re.sub(r"\s*\(지은이\)|\s*\(그림\)|\s*\(옮긴이\)","",a).strip()
        for a in kak_authors
    ).strip(", ") or author

    # genre: Kakao 카테고리 기반
    if "그래픽" in cat or "만화" in cat:
        genre = "만화"
    elif "동화" in cat or "명작" in cat:
        genre = "동화"
    elif "소설" in cat:
        genre = "소설"
    else:
        genre = "동화"

    why = make_why(clean_t, target_age, cat, kak_cont)

    new_book = {
        "isbn":      isbn13,
        "title":     clean_t,
        "author":    clean_a,
        "publisher": kak_pub,
        "lists":     [award_id],
        "year":      kak_year,
        "targetAge": target_age,
        "genre":     genre,
        "why":       why,
    }
    if kak_thumb:
        new_book["thumbnail"] = kak_thumb

    books[isbn13] = new_book
    isbn_idx[isbn13] = isbn13
    nt2 = normalize_title(clean_t)
    na2 = normalize_author(clean_a)
    title_idx[(nt2, na2)] = isbn13
    title_idx[(nt2, "")] = isbn13

    return ("new", isbn13)


def main():
    d = json.load(open(DATA_PATH, encoding="utf-8"))
    books = d["books"]
    before_count = len(books)
    print(f"시작 books: {before_count}")

    # source 추가
    existing_src_ids = {s["id"] for s in d["meta"]["sources"]}
    if AWARD_ID not in existing_src_ids:
        d["meta"]["sources"].append(NEW_SOURCE)
        print(f"소스 추가: {AWARD_ID}")

    isbn_idx, title_idx = build_dedup_index(books)

    stats = {"new":0, "merge":0, "teen":0, "skip":0, "skip_oop":0,
             "already":0, "unresolved":0}
    unresolved_list = []
    skipped_list    = []
    teen_list       = []
    call_cnt        = 0

    def throttle():
        nonlocal call_cnt
        call_cnt += 1
        if call_cnt % 50 == 0:
            print(f"  [배치 {call_cnt}건] 1초 대기...")
            time.sleep(1.0)

    # ── 유초등 작품 처리 ────────────────────────────────────────
    all_works = [(t, a, c, g, False) for t, a, c, g in RAW_WORKS] + \
                [(t, a, c, None, True) for t, a, c, _ in TEEN_WORKS]

    for (title, author, code, grade_fallback, is_teen) in all_works:
        label = f"{title} ({author})"
        print(f"  처리: {label[:45]}", end=" ... ", flush=True)
        result, key = process_entry(
            code, title, author, grade_fallback,
            books, isbn_idx, title_idx, AWARD_ID, is_teen
        )
        throttle()

        if result == "new":
            print(f"신규 → {key}")
            stats["new"] += 1
        elif result == "merge":
            print(f"병합 → {key}")
            stats["merge"] += 1
        elif result == "already":
            print(f"이미 태깅됨 → {key}")
            stats["already"] += 1
        elif result == "teen":
            b = books.get(key,{})
            print(f"청소년 보존 → {key} | {b.get('title','')[:30]}")
            stats["teen"] += 1
            teen_list.append((title, key))
        elif result == "skip":
            print(f"스킵(세트/성인분류)")
            stats["skip"] += 1
            skipped_list.append((title, "세트/성인분류", key))
        elif result == "skip_oop":
            print(f"스킵(절판+현행판없음)")
            stats["skip_oop"] += 1
            skipped_list.append((title, "절판+현행판없음", key))
        elif result == "unresolved":
            print(f"미해결(ISBN 없음)")
            stats["unresolved"] += 1
            unresolved_list.append((title, author, code))

    # 청소년 targetAge 보정: TEEN_WORKS 중 신규 추가된 항목의 targetAge → '청소년'
    for tw_title, tw_author, tw_code, tw_age in TEEN_WORKS:
        nt = normalize_title(tw_title)
        for isbn_key, b in books.items():
            if AWARD_ID in b.get("lists", []) and nt in normalize_title(b.get("title", "")):
                if b.get("targetAge") != "청소년":
                    b["targetAge"] = "청소년"

    # lastUpdated
    d["meta"]["lastUpdated"] = datetime.date.today().isoformat()
    after_count = len(books)

    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

    print("\n" + "="*60)
    print(f"books: {before_count} → {after_count}  (신규 +{after_count-before_count})")
    print(f"신규: {stats['new']} / 병합: {stats['merge']} / 청소년보존: {stats['teen']} / "
          f"이미태깅: {stats['already']} / 스킵: {stats['skip']+stats['skip_oop']} / "
          f"미해결: {stats['unresolved']}")

    if unresolved_list:
        print("\n[미해결]")
        for t, a, c in unresolved_list:
            print(f"  - {t} ({a}) code={c}")

    if skipped_list:
        print("\n[스킵]")
        for t, reason, k in skipped_list:
            print(f"  - {t}: {reason} isbn={k}")


if __name__ == "__main__":
    main()
