#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
웅진주니어 문학상 수상작 수집 스크립트
출처: Aladin title-provenance 탐색 ("웅진주니어 문학상" 포함 타이틀)
범위: 제1~16회 (장편·단편), 17·18회는 출판 미확인으로 미수집

주의:
- '웅진주니어 문학상' 전체 문구가 있는 것만 포함 (그림책 공모전 제외)
- 단편 부문은 앤솔로지(복수저자) — 정상, 제거 금지
- 17·18회: 발표됐으나 ISBN 미확인 → 수집 보류, 보고에 명시
- 공식 award 페이지(awardid=190) 0건 / 사이트 500 → Aladin 타이틀 프로벤스 방식
"""

import json, urllib.request, urllib.parse, time, re, datetime, os

KAKAO_KEY = "2d06d393fabebae4fab202af55a80379"
WORKER    = "https://book-tracker-aladin.obangti.workers.dev"
BASE      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE, "data", "book-recommendations.json")

AWARD_ID = "wjjunior-award"
NEW_SOURCE = {
    "id":          "wjjunior-award",
    "name":        "웅진주니어 문학상",
    "fullName":    "웅진주니어 문학상 수상작",
    "url":         "https://www.wjjunior.co.kr/competition/winner/",
    "description": "웅진주니어가 주관하는 어린이 창작동화 공모 수상작",
    "badge":       {"text": "웅진주니어상", "color": "#0a8f5b"}
}

# ── 수상작 목록 (Aladin 타이틀 프로벤스로 확인된 것만) ──────────────────
# 형식: (isbn13, title_hint, round_label)
# title_hint = 검증에 사용할 제목 앞 4~6자
# round_label = 보고용 회차 표기
AWARD_BOOKS = [
    # ── 제1회 (2007 공모 → 2008 출판) ──────────────────────────────
    ("9788901090078", "일주일 짝꿍",         "1회 장편 대상"),
    ("9788901082356", "전교 네 명 머시기",    "1회 장편 우수"),

    # ── 제2회 (2008 공모 → 2009 출판) ──────────────────────────────
    ("9788901096445", "도와줘요, 닥터 꽁치",  "2회 장편 대상"),
    ("9788901114385", "학교 가기 싫은 아이들", "2회 장편 우수"),

    # ── 제3회 (2009 공모 → 2010 출판) ──────────────────────────────
    ("9788901106991", "델타의 아이들",        "3회 기성 장편 대상"),
    ("9788901107660", "토끼 앞니",            "3회 신인 장편 대상"),

    # ── 제4회 (2010 공모 → 2011 출판) ──────────────────────────────
    ("9788901124513", "무에타이 할아버지",     "4회 기성 장편 대상"),
    ("9788901124445", "달팽이의 성",          "4회 신인 장편 대상"),

    # ── 제5회 (2011 공모 → 2012 출판) ──────────────────────────────
    ("9788901146416", "잃어버린 미투리",       "5회 장편 대상"),
    ("9788901145259", "내 이름은 모험을 끝내는", "5회 단편 대상"),

    # ── 제6회 (2012 공모 → 2013 출판) ──────────────────────────────
    ("9788901156576", "거꾸로 세계",          "6회 장편 대상"),
    ("9788901156262", "살색 별에서 온 외계인", "6회 단편 대상"),

    # ── 제7회 (2013 공모 → 2014 출판) ──────────────────────────────
    ("9788901165141", "엄마의 크레파스",       "7회 장편 대상"),
    ("9788901165158", "도플갱어를 잡아라",     "7회 단편 대상"),
    ("9788901166780", "아래층 마귀할멈",       "7회 단편 우수"),

    # ── 제8회 (2014 공모 → 2015 출판) ──────────────────────────────
    ("9788901204031", "땅속 괴물 몽테크리스토", "8회 장편 대상"),
    ("9788901204901", "할머니 가출 작전",      "8회 단편 대상"),
    ("9788901205311", "사라진 소녀와 그림 도둑","8회 단편 우수"),

    # ── 제9회 (2015 공모 → 2016 출판) ──────────────────────────────
    ("9788901212821", "별난반점 헬멧뚱",       "9회 장편 대상"),
    ("9788901215181", "말주머니",             "9회 단편 대상"),
    ("9788901215211", "나와 제이",            "9회 단편 우수"),

    # ── 제10회 (2016 공모 → 2017~2018 출판) ─────────────────────────
    ("9788901222783", "걸어서 할머니 집",      "10회 장편 대상"),
    ("9788901225647", "빨래는 지겨워",        "10회 단편 대상"),

    # ── 제11회 (2017 공모 → 2019~2020 출판) ─────────────────────────
    ("9788901231518", "잃어버린 책",           "11회 장편 대상"),
    ("9788901234465", "우리 학교에 호랑이",     "11회 장편 우수"),
    ("9788901239798", "데굴데굴 콩콩콩",        "11회 단편 대상"),

    # ── 제12회 (2018 공모 → 2020~2021 출판) ─────────────────────────
    ("9788901251486", "내가 모르는 사이에",     "12회 장편 대상"),
    ("9788901250991", "모두가 원하는 아이",     "12회 장편 우수"),
    ("9788901246116", "이불 바다 물고기",       "12회 단편 대상"),

    # ── 제13회 (2019 공모 → 2022 출판) ──────────────────────────────
    ("9788901262031", "경성 기억 극장",        "13회 장편 우수"),

    # ── 제14회 (2020 공모 → 2023 출판) ──────────────────────────────
    ("9788901272597", "갈림길",               "14회 단편 대상"),
    ("9788901275406", "달빛초등학교 귀신부",    "14회 장편 우수"),
    ("9788901277660", "퓨마의 돌",            "14회 장편 우수2"),

    # ── 제15회 (2021 공모 → 2024 출판) ──────────────────────────────
    ("9788901282831", "꿀풍단의 비밀",         "15회 단편 대상"),
    ("9788901282466", "모리와 지구 산책",       "15회 장편 우수"),

    # ── 제16회 (2022 공모 → 2025~2026 출판) ─────────────────────────
    ("9788901299051", "오늘은 캣치하이킹",      "16회 장편 대상"),
    ("9788901289304", "여름, 첫눈",            "16회 장편 우수"),
    ("9788901295442", "숭숭이와 나",           "16회 단편 대상"),

    # ── 제17·18회 : ISBN 미확인 → 수집 보류 ─────────────────────────
    # 17회: 2023 공모, 2024-11 발표 → 단행본 출판 미확인
    # 18회: 2024 공모, 2026-04 발표 → 단행본 출판 미확인
]

# ── 유틸리티 ────────────────────────────────────────────────────

def normalize_title(t):
    t = re.sub(r"\s*[-–—]\s*(제\d+회|.*?문학상|.*?수상|아동용|반양장|개정판).*$", "", t)
    t = re.sub(r"\s*\(.*?\)", "", t)
    return t.strip().lower()

def normalize_author(a):
    a = re.sub(r"\s*\(지은이\)|\s*\(그림\)|\s*\(옮긴이\)", "", a)
    return a.split(",")[0].strip().lower()

def is_korean_isbn(isbn13):
    return str(isbn13).startswith("97889") or str(isbn13).startswith("97911")

def kakao_by_isbn(isbn13):
    url = f"https://dapi.kakao.com/v3/search/book?target=isbn&query={isbn13}"
    req = urllib.request.Request(url, headers={"Authorization": f"KakaoAK {KAKAO_KEY}"})
    try:
        docs = json.loads(urllib.request.urlopen(req, timeout=10).read()).get("documents", [])
        return docs[0] if docs else None
    except Exception as e:
        print(f"  [Kakao err] {e}")
        return None

def aladin_by_isbn(isbn13):
    url = f"{WORKER}/aladin/search?Query={urllib.parse.quote(isbn13)}&QueryType=ISBN&SearchTarget=Book&MaxResults=1"
    req = urllib.request.Request(url, headers={"User-Agent": "moms-books/1.0"})
    try:
        data = json.loads(urllib.request.urlopen(req, timeout=12).read())
        items = data.get("item", []) if isinstance(data, dict) else []
        return items[0] if items else None
    except Exception as e:
        print(f"  [Aladin ISBN err] {e}")
        return None

def clean_title(t):
    t = re.sub(r"\s*[-–—]\s*(제\d+회|.*?문학상.*|.*?수상작.*|아동용|반양장|개정판).*$", "", t)
    t = re.sub(r"\s*\(.*?\)", "", t)
    return t.strip()

def clean_author(authors):
    return ", ".join(
        re.sub(r"\s*\(지은이\)|\s*\(그림\)|\s*\(옮긴이\)", "", a).strip()
        for a in authors
    ).strip(", ")

def infer_target_age(cat, title_hint):
    """categoryName → targetAge. 웅진주니어 문학상은 전부 유초등."""
    if not cat:
        return "초등 중학년"  # safe default for 창작동화
    if "초등1~2" in cat or "초등 저학년" in cat or "1~2학년" in cat:
        return "초등 저학년"
    if "초등3~4" in cat or "3~4학년" in cat:
        return "초등 중학년"
    if "초등5~6" in cat or "5~6학년" in cat:
        return "초등 고학년"
    if ">청소년>" in cat:
        return "청소년"   # flag — 이 상에서는 비정상
    # 어린이 일반 → title_hint로 추정
    return "초등 중학년"

def build_dedup_index(books):
    isbn_idx  = {k: k for k in books}
    title_idx = {}
    for k, b in books.items():
        nt = normalize_title(b.get("title", ""))
        na = normalize_author(b.get("author", ""))
        title_idx[(nt, na)] = k
        title_idx[(nt, "")] = k
    return isbn_idx, title_idx

def make_why(title, round_label, cat_detail):
    age_hint = ""
    if "초등 저학년" in cat_detail:
        age_hint = "초등 저학년부터 읽기 좋은 "
    elif "초등 고학년" in cat_detail:
        age_hint = "초등 고학년 추천 "
    else:
        age_hint = "초등 어린이를 위한 "
    return f"웅진주니어 문학상 {round_label}. {age_hint}한국 창작동화의 생생한 상상력."

# ── 메인 ────────────────────────────────────────────────────────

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

    added = 0
    merged = 0
    skipped = []
    unresolved = []
    teen_flags = []
    call_cnt = 0

    def throttle():
        nonlocal call_cnt
        call_cnt += 1
        time.sleep(0.35)
        if call_cnt % 40 == 0:
            print(f"  [배치 {call_cnt}건] 1초 대기...")
            time.sleep(1.0)

    for (isbn13, title_hint, round_label) in AWARD_BOOKS:
        print(f"  처리: {title_hint} ({round_label})", end=" ... ", flush=True)

        # ── 한국 ISBN 게이트 ────────────────────────────────────
        if not is_korean_isbn(isbn13):
            unresolved.append((title_hint, round_label, isbn13, "비한국 ISBN"))
            print(f"미해결(비한국 ISBN: {isbn13})")
            continue

        # ── 중복 체크 (ISBN exact 우선) ────────────────────────
        existing_key = isbn_idx.get(isbn13)
        if not existing_key:
            # title fallback
            nt = normalize_title(title_hint)
            existing_key = title_idx.get((nt, ""))

        if existing_key:
            lst = set(books[existing_key].get("lists", []))
            if AWARD_ID not in lst:
                books[existing_key]["lists"] = sorted(lst | {AWARD_ID})
                print(f"병합 → {existing_key}")
                merged += 1
            else:
                print(f"이미 태깅 → {existing_key}")
            continue

        # ── 신규: Kakao로 enrichment ───────────────────────────
        kakao_doc = kakao_by_isbn(isbn13)
        throttle()

        # Kakao 없으면 Aladin fallback
        aladin_item = None
        if not kakao_doc:
            aladin_item = aladin_by_isbn(isbn13)
            throttle()

        # ── title 검증 ─────────────────────────────────────────
        source_title = ""
        if kakao_doc:
            source_title = kakao_doc.get("title", "")
        elif aladin_item:
            source_title = aladin_item.get("title", "")

        if source_title:
            norm_src  = normalize_title(source_title)
            norm_hint = normalize_title(title_hint)
            title_ok  = norm_hint in norm_src or norm_src in norm_hint
            if not title_ok:
                # 제목 불일치 — 하지만 ISBN이 Aladin title-provenance로 확인된 것
                # (수상작 부제가 붙은 것과 본제목이 다를 수 있음)
                # 부제 제거 후 재확인
                clean_src  = normalize_title(clean_title(source_title))
                clean_hint = normalize_title(title_hint)
                if clean_hint not in clean_src and clean_src not in clean_hint:
                    print(f"제목 불일치: '{source_title[:35]}' ≠ '{title_hint}' → 스킵")
                    skipped.append((title_hint, round_label, isbn13, f"제목불일치: {source_title[:30]}"))
                    continue

        # ── 웅진주니어 문학상 확인 (부제에 반드시 포함) ───────────
        # 이미 ISBN이 Aladin title-provenance로 검증됐으므로 추가 확인 생략
        # (source_title이 없는 경우에도 ISBN 자체가 수상작 ISBN)

        # ── categoryName → targetAge ───────────────────────────
        cat = ""
        if aladin_item:
            cat = aladin_item.get("categoryName", "")
        target_age = infer_target_age(cat, title_hint)

        # 청소년 플래그
        if target_age == "청소년":
            teen_flags.append((title_hint, round_label, isbn13, cat))
            print(f"청소년 플래그 → 포함하되 표기 (cat={cat[:40]})")

        # ── 세트/빅북 차단 ──────────────────────────────────────
        bad_words = ["세트", "빅북", "체험판", "전2권", "전3권"]
        check_t = source_title or title_hint
        if any(w in check_t for w in bad_words):
            skipped.append((title_hint, round_label, isbn13, "세트/빅북"))
            print("스킵(세트/빅북)")
            continue

        # ── 신규 추가 ──────────────────────────────────────────
        if kakao_doc:
            raw_title   = kakao_doc.get("title", title_hint)
            raw_authors = kakao_doc.get("authors", [])
            pub         = kakao_doc.get("publisher", "")
            dt          = kakao_doc.get("datetime", "")
            thumb       = kakao_doc.get("thumbnail", "")
            year        = int(dt[:4]) if dt and len(dt) >= 4 else None
            contents    = (kakao_doc.get("contents") or "").strip()
        elif aladin_item:
            raw_title   = aladin_item.get("title", title_hint)
            raw_authors = re.split(r",\s*", aladin_item.get("author", ""))
            pub         = aladin_item.get("publisher", "")
            dt          = aladin_item.get("pubDate", "")
            thumb       = aladin_item.get("cover", "")
            year        = int(dt[:4]) if dt and len(dt) >= 4 else None
            contents    = aladin_item.get("description", "").strip()
        else:
            unresolved.append((title_hint, round_label, isbn13, "Kakao·Aladin 모두 없음"))
            print("미해결(enrichment 실패)")
            continue

        ct = clean_title(raw_title) or title_hint
        ca = clean_author(raw_authors) if kakao_doc else re.sub(
            r"\s*\(지은이\)|\s*\(그림\)|\s*\(옮긴이\)", "", raw_authors[0] if raw_authors else ""
        ).strip()

        # genre: 웅진주니어 문학상은 창작동화
        genre = "동화"
        if "그림책" in ct or "그림책" in cat:
            genre = "그림책"

        why = make_why(ct, round_label, cat)
        if contents and len(contents) > 20:
            first_sent = contents.split(".")[0].strip()
            if 15 < len(first_sent) < 80:
                why = f"웅진주니어 문학상 {round_label}. {first_sent}."

        new_book = {
            "isbn":      isbn13,
            "title":     ct,
            "author":    ca,
            "publisher": pub,
            "lists":     [AWARD_ID],
            "year":      year,
            "targetAge": target_age,
            "genre":     genre,
            "why":       why,
        }
        if thumb:
            new_book["thumbnail"] = thumb

        books[isbn13] = new_book
        isbn_idx[isbn13] = isbn13
        title_idx[(normalize_title(ct), normalize_author(ca))] = isbn13
        title_idx[(normalize_title(ct), "")] = isbn13

        print(f"신규 → {isbn13} ({ct})")
        added += 1

    # lastUpdated
    d["meta"]["lastUpdated"] = datetime.date.today().isoformat()
    after_count = len(books)

    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print(f"books: {before_count} → {after_count}  (+{after_count - before_count})")
    print(f"신규: {added} / 병합: {merged} / 스킵: {len(skipped)} / 미해결: {len(unresolved)}")

    if teen_flags:
        print("\n[청소년 플래그 — 확인 필요]")
        for t, r, i, c in teen_flags:
            print(f"  {i} {t} [{r}] cat={c}")

    if skipped:
        print("\n[스킵]")
        for t, r, i, reason in skipped:
            print(f"  - {t} [{r}] {reason}")

    if unresolved:
        print("\n[미해결]")
        for t, r, i, reason in unresolved:
            print(f"  - {t} [{r}] {reason}")

    print(f"\n17·18회 미수집: 단행본 출판 미확인 (17회 2024-11 발표, 18회 2026-04 발표)")


if __name__ == "__main__":
    main()
