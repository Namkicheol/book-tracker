#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
칼데콧상 한국어판 수집 스크립트
출처: 알라딘 awardtype=4&awardid=36 (두 페이지 직접 확인)

규칙:
- ISBN-10 → ISBN-13 변환 후 Kakao 확인
- K코드 → Aladin Worker title 검색
- 한국 ISBN 게이트: 97889 또는 97911 시작 아니면 미해결
- 빌리 밀러 제외 (Caldecott 아닌 소설)
- 워터 프로텍터 K코드 중복, 곰이강 빅북, 그랜드캐니언 개정판 중복 제외
- HEAD(5230) 순서 유지, 신규는 끝에 추가
"""

import json, urllib.request, urllib.parse, time, re, datetime, os

KAKAO_KEY = "2d06d393fabebae4fab202af55a80379"
WORKER    = "https://book-tracker-aladin.obangti.workers.dev"
BASE      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE, "data", "book-recommendations.json")

# ── 원본 목록 (알라딘 2페이지 직접 확인, 중복/제외 처리 완료) ──────────────
# (isbn10_or_kcode, title_ko, author_orig, targetAge, why)
# 빌리밀러 제외, 워터프로텍터 K312839540 중복 제외, 곰이강 빅북 K392630709 제외
# 그랜드캐니언 개정판 K122035890 제외 (K272532823 기준)
RAW = [
    # ── Page 1 ────────────────────────────────────────────────────
    ("K012138539", "불꽃놀이",                    "매슈 버제스",           "유아",        "칼데콧상 수상 그림책. 축제의 불꽃처럼 화려한 색채가 어린이 마음을 환하게 밝힌다."),
    ("8925569388", "우리들의 호수",                "앤지 강",              "유아",        "칼데콧상 수상 그림책. 잔잔한 호수처럼 평화롭고 따뜻한 세계를 담았다."),
    ("8961709925", "자전거를 탄 국수",             "쿄 매클리어",           "유아",        "칼데콧상 수상 그림책. 자전거와 국수라는 엉뚱한 조합으로 일상의 즐거움을 담았다."),
    ("K752030806", "나의 특별한 도시락",            "체리 모",              "유아",        "칼데콧상 수상 그림책. 도시락 한 통에 담긴 가족의 사랑과 문화 자부심을 그렸다."),
    ("K282933016", "용을 찾아서",                  "줄리 렁",              "유아",        "칼데콧상 수상 그림책. 상상 속 용을 찾아 떠나는 아이의 모험을 섬세하게 담았다."),
    ("8901270196", "모두가 축복이에요",             "말라 프레이지",          "유아",        "칼데콧상 수상 그림책. 세상 모든 생명이 축복이라는 따뜻한 메시지를 전한다."),
    ("K702934463", "나는 크고 아름다워요",           "배슈티 해리슨",          "유아",        "칼데콧상 수상 그림책. 있는 그대로의 자신을 사랑하는 자존감 그림책."),
    ("8965466792", "모두 타 버린 것은 아니야",       "제이슨 레이놀즈",        "초등 저학년", "칼데콧상 수상 그림책. 슬픔 속에서도 희망의 불씨를 찾는 시적인 그림책."),
    ("K552830692", "열매의 노래",                  "미카엘라 고드",          "유아",        "칼데콧상 수상 그림책. 자연과 공동체의 연결을 아름다운 그림으로 풀어낸다."),
    ("8949105543", "올빼미 기사",                  "크리스토퍼 데니스",       "초등 저학년", "칼데콧상 수상 그림책. 밤을 지키는 올빼미 기사의 용기 있는 이야기."),
    ("8961709267", "핫 도그",                     "더그 살라티",           "유아",        "칼데콧상 수상 그림책. 유머와 에너지 넘치는 개의 하루를 역동적 그림으로 담았다."),
    ("K602836123", "나 진짜 궁금해!",              "미카 아처",             "유아",        "칼데콧상 수상 그림책. 끝없이 호기심을 품는 아이의 질문이 상상력을 키운다."),
    ("K912836553", "간다아아!",                    "코리 R. 테이버",        "유아",        "칼데콧상 수상 그림책. 쿵쾅거리며 어디론가 달려가는 에너지 넘치는 그림책."),
    ("8979381530", "물냉이",                      "안드레아 왕",           "유아",        "칼데콧상 수상 그림책. 이민 가정의 식탁에 담긴 정체성과 가족의 온기를 담았다."),
    ("8983097221", "꽃을 보았니?",                 "숀 해리스",             "유아",        "칼데콧상 수상 그림책. 흑인 소녀의 일상을 밝고 따뜻하게 그린 그림책."),
    ("8979381417", "자연이 우리에게 손짓해!",        "데보라 언더우드",        "유아",        "칼데콧상 수상 그림책. 자연이 우리를 부르는 소리를 감각적인 그림으로 전한다."),
    ("8939572203", "워터 프로텍터",                "캐롤 린드스트롬",        "초등 저학년", "칼데콧상 수상 그림책. 물을 지키려는 원주민 소녀의 용기 있는 행동을 담았다."),
    ("8949114038", "행복한 고양이 아저씨",           "아이린 래섬",           "유아",        "칼데콧상 수상 그림책. 고양이를 사랑하는 아저씨의 따뜻하고 유쾌한 이야기."),
    ("8961707973", "우리는 패배하지 않아",           "콰미 알렉산더",          "초등 저학년", "칼데콧상 수상 그림책. 시와 그림이 어우러진 힘찬 메시지를 담은 그림책."),
    ("K872738183", "위대한 가족의 고향",             "켈리 스탈링 라이언스",    "초등 저학년", "칼데콧상 수상 그림책. 대이동 시대 흑인 가족의 희망 여정을 담은 역사 그림책."),
    ("K162638736", "곰이 강을 따라갔을 때",          "리처드 T. 모리스",       "유아",        "칼데콧상 수상 그림책. 강을 따라 여행하는 곰의 아름다운 계절 그림책."),
    ("8962471825", "할머니의 식탁",                "오게 모라",             "유아",        "칼데콧상 수상 그림책. 할머니 손맛 가득한 식탁에서 나누는 가족의 사랑."),
    ("8979381344", "나의 이야기, 알마",             "후아나 마르티네즈-닐",    "유아",        "칼데콧상 수상 그림책. 이름 하나에 담긴 가족 역사와 자신만의 이야기를 찾아가는 그림책."),
    # ── Page 2 ────────────────────────────────────────────────────
    ("8965463521", "망가진 정원",                  "브라이언 라이스",        "초등 저학년", "칼데콧상 수상 그림책. 망가진 정원을 함께 일구는 공동체의 회복 이야기."),
    ("8961707116", "달케이크",                    "그레이스 린",           "유아",        "칼데콧상 수상 그림책. 달을 재료로 케이크를 만드는 판타지 가득한 그림책."),
    ("8965463181", "또 다른 연못",                 "바오 파이",             "초등 저학년", "칼데콧상 수상 그림책. 베트남 출신 소년의 기억과 가족을 연결하는 시적 그림책."),
    ("8914020517", "크라운: 내가 최고가 되는 순간",  "데릭 반스",             "유아",        "칼데콧상 수상 그림책. 흑인 소년의 자부심과 왕관 같은 헤어를 담은 자존감 그림책."),
    ("K272532823", "그랜드 캐니언",                "제이슨 친",             "초등 저학년", "칼데콧상 수상 그림책. 광대한 자연 유산 그랜드 캐니언을 과학과 예술로 담았다."),
    ("8952786556", "큰 고양이, 작은 고양이",         "엘리샤 쿠퍼",           "유아",        "칼데콧상 수상 그림책. 크고 작음이 어우러지는 고양이들의 유쾌한 일상."),
    ("8949113694", "세상에서 가장 용감한 소녀",       "매튜 코델",             "유아",        "칼데콧상 수상 그림책. 자신만의 방식으로 용감함을 정의하는 소녀의 이야기."),
    ("8965462967", "콩고 광장의 자유",              "캐럴 보스턴 위더포드",    "초등 저학년", "칼데콧상 수상 그림책. 미국 흑인 음악의 뿌리와 자유를 담은 역사 그림책."),
    ("8901218879", "홀라홀라 추추추",               "카슨 엘리스",           "유아",        "칼데콧상 수상 그림책. 알 수 없는 언어로 나누는 낯선 생명체들의 교감."),
    ("8937844133", "날 좀 그냥 내버려 둬!",          "베라 브로스골",          "유아",        "칼데콧상 수상 그림책. 혼자만의 시간을 원하는 곰의 솔직한 감정을 담았다."),
    ("8967814631", "어떤 고양이가 보이니?",          "브랜든 웬젤",           "유아",        "칼데콧상 수상 그림책. 보는 이에 따라 달라지는 고양이를 통해 다양한 시선을 배운다."),
    ("8994449817", "세상 모든 소리를 연주하는 트롬본 쇼티", "트로이 앤드류스",  "초등 저학년", "칼데콧상 수상 그림책. 뉴올리언스 재즈 뮤지션의 어린 시절 꿈과 음악 열정."),
    ("8949112620", "조금만 기다려 봐",              "케빈 헹크스",           "유아",        "칼데콧상 수상 그림책. 기다림의 의미를 유머와 따뜻함으로 풀어낸 그림책."),
    ("K252434524", "위니를 찾아서",                 "린지 매틱",             "초등 저학년", "칼데콧상 수상 그림책. 곰 인형 위니와 밀른 부자의 실화를 담은 감동 그림책."),
    ("8949112655", "행복을 나르는 버스",             "맷 데 라 페냐",          "유아",        "칼데콧상 수상 그림책. 버스 안에서 할머니와 손자가 나누는 따뜻한 행복의 의미."),
    ("8974997754", "도시에 사는 우리 할머니",         "로렌 카스티요",          "유아",        "칼데콧상 수상 그림책. 도시 할머니와 손녀가 함께 발견하는 도시의 아름다움."),
    ("8994449701", "프리다 칼로 나는 살아 있어요",    "유이 모랄레스",          "초등 저학년", "칼데콧상 수상 그림책. 프리다 칼로의 삶과 예술 정신을 아이 눈높이로 담았다."),
    ("8962474344", "소리 나는 물감 상자",            "바브 로젠스톡",          "초등 저학년", "칼데콧상 수상 그림책. 색을 소리로 느꼈던 화가 세자르 플레이슈만의 이야기."),
    ("8952780337", "샘과 데이브가 땅을 팠어요",       "맥 바넷",               "유아",        "칼데콧상 수상 그림책. 땅을 파고 또 파도 목적지를 못 찾는 유머러스한 그림책."),
    ("6000837808", "비클의 모험",                  "댄 샌탯",               "초등 저학년", "칼데콧상 수상 그림책. 무서움을 극복하고 날아오르는 고양이의 용감한 모험."),
    ("8901166429", "머나먼 여행",                  "에런 베커",             "유아",        "칼데콧상 수상 그림책. 글 없이 그림만으로 마법 같은 모험을 펼치는 판타지 걸작."),
    ("8949112515", "이봐요, 까망 씨!",              "데이비드 위즈너",        "유아",        "칼데콧상 수상 그림책. 개구리 탐험대와 고양이의 우연한 만남을 그린 유머 그림책."),
    ("8994407758", "증기기관차 대륙을 달리다",        "브라이언 플로카",        "초등 저학년", "칼데콧상 수상 그림책. 미국 최초의 대륙횡단 철도 개통을 역동적으로 담았다."),
    # 빌리밀러(K092434031) 제외: Caldecott 소설 부문, 그림책 아님
]

AWARD_ID = "caldecott-award"
NEW_SOURCE = {
    "id":          "caldecott-award",
    "name":        "칼데콧상",
    "fullName":    "칼데콧상 (Caldecott Medal/Honor) 한국어판",
    "url":         "https://www.aladin.co.kr/shop/book/Recommend2010/award.aspx?awardtype=4&awardid=36",
    "description": "미국도서관협회(ALA) 선정 그림책 최고 권위상의 한국어 번역본",
    "badge":       {"text": "칼데콧", "color": "#b8860b"}
}


# ── 유틸리티 ──────────────────────────────────────────────────────

def isbn10_to_13(s):
    s = s.replace("-", "").replace(" ", "").upper()
    if len(s) != 10:
        return None
    core = "978" + s[:9]
    total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(core))
    return core + str((10 - (total % 10)) % 10)


def is_korean_isbn(isbn13):
    """한국 ISBN 게이트: 97889 또는 97811 시작"""
    return str(isbn13).startswith("97889") or str(isbn13).startswith("97811")


def normalize_title(t):
    t = re.sub(r"\s*[-–—]\s*(제\d+회|.*?칼데콧|.*?수상|.*?문학상|아동용|반양장|큰\s*판형|개정판).*", "", t)
    t = re.sub(r"\s*\(.*?\)", "", t)
    return t.strip().lower()


def normalize_author(a):
    a = re.sub(r"\s*\(지은이\)|\s*\(그림\)|\s*\(옮긴이\)", "", a)
    return a.split(",")[0].split("·")[0].strip().lower()


def kakao_by_isbn(isbn13):
    url = f"https://dapi.kakao.com/v3/search/book?target=isbn&query={isbn13}"
    req = urllib.request.Request(url, headers={"Authorization": f"KakaoAK {KAKAO_KEY}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            d = json.loads(r.read())
        docs = d.get("documents", [])
        return docs[0] if docs else None
    except Exception as e:
        print(f"  [Kakao ISBN] 실패: {e}")
        return None


def kakao_by_title(title, author=""):
    url = f"https://dapi.kakao.com/v3/search/book?query={urllib.parse.quote(title)}&size=10"
    req = urllib.request.Request(url, headers={"Authorization": f"KakaoAK {KAKAO_KEY}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            d = json.loads(r.read())
        docs = d.get("documents", [])
        nt = normalize_title(title)
        na = normalize_author(author)
        for doc in docs:
            td = normalize_title(doc.get("title", ""))
            ad = " ".join(doc.get("authors", [])).lower()
            if nt in td or td in nt:
                if not na or na in ad:
                    return doc
        # 저자 무시 title exact
        for doc in docs:
            if normalize_title(doc.get("title", "")) == nt:
                return doc
        return None
    except Exception as e:
        print(f"  [Kakao title] 실패: {e}")
        return None


def aladin_by_title(title):
    q = urllib.parse.quote(title)
    url = f"{WORKER}/aladin/search?Query={q}&QueryType=Title&SearchTarget=Book&MaxResults=5"
    req = urllib.request.Request(url, headers={"User-Agent": "moms-books/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read())
        items = data.get("item", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        nt = normalize_title(title)
        for item in items:
            td = normalize_title(item.get("title", ""))
            isbn13 = str(item.get("isbn13", ""))
            if (nt in td or td in nt) and isbn13.startswith("978") and len(isbn13) == 13:
                return isbn13
        return None
    except Exception as e:
        print(f"  [Aladin] 실패: {e}")
        return None


def extract_isbn13_from_kakao(doc):
    isbn_field = doc.get("isbn", "")
    for p in isbn_field.split():
        p = p.strip()
        if p.startswith("978") and len(p) == 13 and p.isdigit():
            return p
    return None


def build_dedup_index(books):
    isbn_idx  = {k: k for k in books}
    title_idx = {}
    for k, b in books.items():
        nt = normalize_title(b.get("title", ""))
        na = normalize_author(b.get("author", ""))
        title_idx[(nt, na)] = k
        title_idx[(nt, "")] = k
    return isbn_idx, title_idx


# ── 메인 ─────────────────────────────────────────────────────────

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
    else:
        print(f"소스 이미 존재: {AWARD_ID}")

    isbn_idx, title_idx = build_dedup_index(books)

    added    = 0
    merged   = 0
    unresolved = []
    call_cnt = 0

    def throttle():
        nonlocal call_cnt
        call_cnt += 1
        time.sleep(0.35)
        if call_cnt % 50 == 0:
            print(f"  [배치 {call_cnt}건] 1초 대기...")
            time.sleep(1.0)

    for (code, title, author, target_age, why) in RAW:
        print(f"  처리: {title} ({author})", end=" ... ", flush=True)

        isbn13    = None
        kakao_doc = None
        is_k      = not (code[:4].isdigit() or (len(code) == 10 and code[:-1].isdigit()))

        # ── ISBN-13 해석 ──────────────────────────────
        if not is_k and code.startswith("6"):
            # 6으로 시작 = 알라딘 내부코드처럼 보임 → title 검색
            is_k = True

        if not is_k:
            isbn13_cand = isbn10_to_13(code)
            if isbn13_cand:
                kakao_doc = kakao_by_isbn(isbn13_cand)
                throttle()
                if kakao_doc:
                    kakao_t = normalize_title(kakao_doc.get("title", ""))
                    our_t   = normalize_title(title)
                    if our_t in kakao_t or kakao_t in our_t:
                        isbn13 = extract_isbn13_from_kakao(kakao_doc) or isbn13_cand
                    else:
                        print(f"제목불일치(ISBN조회)→title검색", end=" ", flush=True)
                        kakao_doc = kakao_by_title(title, author)
                        throttle()
                        if kakao_doc:
                            isbn13 = extract_isbn13_from_kakao(kakao_doc)
                else:
                    kakao_doc = kakao_by_title(title, author)
                    throttle()
                    if kakao_doc:
                        isbn13 = extract_isbn13_from_kakao(kakao_doc)
            else:
                is_k = True  # 변환 실패 → title 검색

        if is_k or not isbn13:
            # K코드 or ISBN 미확보 → Aladin Worker
            aladin_isbn13 = aladin_by_title(title)
            throttle()
            if aladin_isbn13:
                isbn13 = aladin_isbn13
                # Aladin ISBN13으로 Kakao enrichment
                kakao_doc = kakao_by_isbn(isbn13)
                throttle()
                if kakao_doc:
                    kakao_t = normalize_title(kakao_doc.get("title", ""))
                    our_t   = normalize_title(title)
                    if not (our_t in kakao_t or kakao_t in our_t):
                        print(f"[Aladin→Kakao 제목불일치: {kakao_doc.get('title','')[:20]}]", end=" ", flush=True)
                        kakao_doc = None

        # ── 한국 ISBN 게이트 ───────────────────────────
        if isbn13 and not is_korean_isbn(isbn13):
            unresolved.append((title, author, isbn13, "비한국 ISBN"))
            print(f"미해결(비한국 ISBN: {isbn13})")
            continue

        if not isbn13:
            unresolved.append((title, author, None, "ISBN-13 확보 실패"))
            print("미해결(ISBN 없음)")
            continue

        # ── 중복 체크 ────────────────────────────────
        existing_key = isbn_idx.get(isbn13)
        if not existing_key:
            nt = normalize_title(title)
            na = normalize_author(author)
            existing_key = title_idx.get((nt, na)) or title_idx.get((nt, ""))

        if existing_key:
            lst = set(books[existing_key].get("lists", []))
            if AWARD_ID not in lst:
                books[existing_key]["lists"] = sorted(lst | {AWARD_ID})
                print(f"병합 → {existing_key}")
                merged += 1
            else:
                print(f"이미 태깅됨 → {existing_key}")
            continue

        # ── 신규 추가 ────────────────────────────────
        kak_title   = kakao_doc.get("title", title)    if kakao_doc else title
        kak_authors = kakao_doc.get("authors", [])     if kakao_doc else [author]
        kak_pub     = kakao_doc.get("publisher", "")   if kakao_doc else ""
        kak_dt      = kakao_doc.get("datetime", "")    if kakao_doc else ""
        kak_thumb   = kakao_doc.get("thumbnail", "")   if kakao_doc else ""
        kak_year    = int(kak_dt[:4]) if kak_dt and len(kak_dt) >= 4 else None

        # 제목 정제
        clean_t = re.sub(
            r"\s*[-–—]\s*(제\d+회|.*?칼데콧|.*?수상작.*|아동용|반양장|큰\s*판형|개정판).*$",
            "", kak_title
        ).strip() or title

        # 저자 정제
        clean_a = ", ".join(
            re.sub(r"\s*\(지은이\)|\s*\(그림\)|\s*\(옮긴이\)", "", a).strip()
            for a in kak_authors
        ).strip(", ") or author

        # 세트/빅북/체험판 경보
        if any(w in clean_t for w in ["세트", "빅북", "체험판", "전2권", "전3권", "시리즈"]):
            unresolved.append((title, author, isbn13, f"세트/빅북 의심: {clean_t}"))
            print(f"미해결(세트/빅북 의심: {clean_t})")
            continue

        new_book = {
            "isbn":      isbn13,
            "title":     clean_t,
            "author":    clean_a,
            "publisher": kak_pub,
            "lists":     [AWARD_ID],
            "year":      kak_year,
            "targetAge": target_age,
            "genre":     "그림책",
            "why":       why,
        }
        if kak_thumb:
            new_book["thumbnail"] = kak_thumb

        books[isbn13] = new_book
        isbn_idx[isbn13] = isbn13
        nt2 = normalize_title(clean_t)
        na2 = normalize_author(clean_a)
        title_idx[(nt2, na2)] = isbn13
        title_idx[(nt2, "")]  = isbn13

        print(f"신규 → {isbn13} ({clean_t})")
        added += 1

    # lastUpdated
    d["meta"]["lastUpdated"] = datetime.date.today().isoformat()
    # books 순서: 기존 순서 유지 (재정렬 안 함)
    # 이미 books dict에 in-place 반영됨

    after_count = len(books)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print(f"books: {before_count} → {after_count}  (신규 +{after_count - before_count})")
    print(f"신규 추가: {added} / 기존 병합: {merged} / 미해결: {len(unresolved)}")

    if unresolved:
        print("\n[미해결]")
        for t, a, i, r in unresolved:
            print(f"  - {t} ({a}): {r} (ISBN={i})")

    return after_count


if __name__ == "__main__":
    main()
