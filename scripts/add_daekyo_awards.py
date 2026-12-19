#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
눈높이아동문학상 수상작 수집 스크립트
출처: Aladin 타이틀 프로벤스 탐색 ("눈높이아동문학상" 포함 타이틀)

주의:
- 공식 Aladin award 페이지(empty) 없음 → title-provenance 방식
- 수집 범위: 제13·15·19·20·24~32회 확인 (1~12회 대부분 단행본 미출판 추정)
- 그림책/판타지/동화 장르는 raw 제목의 부문 표기에서 추출
- 거짓말 노트: 두 ISBN(9791168251090·9788939571761) → 기존 ISBN(9791168251090) 유지, 태그만 추가
"""

import json, urllib.request, urllib.parse, time, re, datetime, os

KAKAO_KEY = "2d06d393fabebae4fab202af55a80379"
WORKER    = "https://book-tracker-aladin.obangti.workers.dev"
BASE      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE, "data", "book-recommendations.json")

AWARD_ID  = "daekyo-award"
AWARD_URL = "https://www.aladin.co.kr/search/wsearchresult.aspx?SearchTarget=Book&SearchWord=%EB%88%88%EB%86%92%EC%9D%B4%EC%95%84%EB%8F%99%EB%AC%B8%ED%95%99%EC%83%81"
NEW_SOURCE = {
    "id":          "daekyo-award",
    "name":        "눈높이아동문학상",
    "fullName":    "눈높이아동문학상 수상작",
    "url":         AWARD_URL,
    "description": "대교가 주관하는 어린이 동화·그림책·판타지 공모 수상작",
    "badge":       {"text": "눈높이아동문학상", "color": "#e67e22"}
}

# ── 수상작 목록 ───────────────────────────────────────────────────
# 형식: (isbn13, raw_aladin_title, round_label)
# raw_aladin_title: 알라딘 검색에서 확인된 원본 제목 (장르 추출 용도)
# round_label: 보고용
AWARD_BOOKS = [
    # ── 제13회 ──────────────────────────────────────────────────
    ("9788939530928", "꼬리 빵즈 - 제13회 눈높이아동문학상 수상작",                                "13회"),

    # ── 제15회 ──────────────────────────────────────────────────
    ("9788968306020", "마음으로 새기는 글자, 직지 - 제15회 눈높이아동문학상 장편 동화 부문 대상 수상작", "15회 장편 대상"),

    # ── 제19회 ──────────────────────────────────────────────────
    ("9788939532687", "별통 아저씨의 선물 - 제19회 눈높이아동문학상 당선작",                         "19회 당선"),

    # ── 제20회 ──────────────────────────────────────────────────
    ("9788939536234", "비밀 씨앗 공방 - 제20회 눈높이아동문학상 장편동화 부문 당선작",                "20회 장편 당선"),
    ("9788939536265", "악어가 쿵, 작은 새가 포르르 - 제20회 눈높이아동문학상 그림책 부문 당선작",     "20회 그림책 당선"),
    ("9791168250987", "재오비 수사대 - 제20회 눈높이아동문학상 당선작",                             "20회 당선"),

    # ── 제24회 ──────────────────────────────────────────────────
    ("9788939570665", "수몽조의 특별한 선물 - 제24회 눈높이아동문학상 장편부문 대상 수상작",           "24회 장편 대상"),

    # ── 제25회 ──────────────────────────────────────────────────
    ("9791168252141", "까칠한 아이 - 제25회 눈높이아동문학상 장편 부문 대상 수상작",                  "25회 장편 대상"),

    # ── 제26회 ──────────────────────────────────────────────────
    ("9788939571426", "혹부리 영감이 도깨비를 고소했대 - 제26회 눈높이아동문학상 장편 부문 대상 수상작", "26회 장편 대상"),
    ("9788939571495", "마법이 필요한 순간 - 제26회 눈높이아동문학상 동화 부문 우수상 수상작",          "26회 동화 우수"),

    # ── 제27회 ──────────────────────────────────────────────────
    # 거짓말 노트: 기존 9791168251090이 이미 있음 → 그것에 태그 추가
    # 9788939571761은 2026 재판 → 중복 스킵
    ("9791168251090", "거짓말 노트 - 제27회 눈높이아동문학상 동화 부문 대상 수상작",                  "27회 동화 대상"),
    ("9788939571754", "우투리 숲으로 간 아이들 - 제27회 눈높이아동문학상 동화 부문 우수상 수상작",     "27회 동화 우수"),

    # ── 제28회 ──────────────────────────────────────────────────
    ("9791168250529", "좋아, 하는 - 제28회 눈높이아동문학상 대상 수상작",                           "28회 대상"),
    ("9788939572096", "닐스 바이러스 - 제28회 눈높이아동문학상 동화 부문 우수상 수상작",              "28회 동화 우수"),
    ("9791168252769", "붉은 눈의 라엘 - 제28회 눈높이아동문학상 동화 우수상 수상작",                 "28회 동화 우수2"),

    # ── 제29회 ──────────────────────────────────────────────────
    ("9791168252882", "눈물 파는 아이, 곡비 - 제29회 눈높이아동문학상 대상 수상작",                  "29회 대상"),
    ("9791168254121", "진홍이 아니라 분홍 - 제29회 눈높이아동문학상 동화 부문 우수상 수상작",          "29회 동화 우수"),
    ("9791168252790", "끼였네 끼였어 - 제29회 눈높이아동문학상 그림책 대상 수상작",                   "29회 그림책 대상"),
    ("9791168252875", "이안의 멋진 집 - 제29회 눈높이아동문학상 그림책 우수상 수상작",                "29회 그림책 우수"),

    # ── 제30회 ──────────────────────────────────────────────────
    ("9791169941433", "라곰 패밀리 - 제30회 눈높이아동문학상 동화 우수상 수상작",                    "30회 동화 우수"),
    ("9791169941464", "그림자 낚시 - 제30회 눈높이아동문학상 우수상 수상작",                        "30회 우수"),
    ("9791169941457", "복희의 키친 - 제30회 눈높이아동문학상 그림책 대상 수상작",                    "30회 그림책 대상"),
    ("9791169942003", "훼야의 춤 - 제30회 눈높이아동문학상 판타지 부문 대상",                       "30회 판타지 대상"),

    # ── 제31회 ──────────────────────────────────────────────────
    ("9791169942485", "시간을 묻는 소년, 모나리자 - 제31회 눈높이아동문학상 동화 대상작",             "31회 동화 대상"),
    ("9791169942522", "벽란도의 마로, 변경에 가다 - 제31회 눈높이아동문학상 동화 우수상 수상작",      "31회 동화 우수"),
    ("9791169942515", "악당을 지켜라 - 제31회 눈높이아동문학상 판타지 동화 부문 우수상",              "31회 판타지 우수"),
    ("9788939572584", "찾았다! 구름 방울 - 제31회 눈높이아동문학상 그림책 대상 수상작",               "31회 그림책 대상"),

    # ── 제32회 ──────────────────────────────────────────────────
    ("9791169942973", "내 친구가 하고 싶은 말 - 제32회 눈높이아동문학상 그림책 대상 수상작",          "32회 그림책 대상"),
    ("9791169943109", "마음을 잇는 아이 목단이 - 제32회 눈높이아동문학상 동화 우수상 수상작",         "32회 동화 우수"),
    ("9791169946674", "돌 머리 돌석구 돌 잔치 - 제32회 눈높이아동문학상 우수상 수상작",              "32회 우수"),
]

# 9788939571761 (거짓말 노트 2026 재판) → 명시적 스킵
SKIP_DUPLICATE = {"9788939571761"}   # 기존 9791168251090으로 병합


# ── 유틸리티 ──────────────────────────────────────────────────────

def extract_genre_from_raw(raw_title):
    """raw 제목의 부문 표기에서 장르·targetAge 추출"""
    if "그림책" in raw_title:
        return "그림책", "유아"
    if "동시" in raw_title:
        return "동시", "초등 저학년"
    if "판타지" in raw_title:
        return "동화", "초등 고학년"
    return "동화", None   # targetAge는 categoryName으로 결정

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
        print(f"  [Aladin err] {e}")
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

def infer_target_age_from_cat(cat, genre_default):
    """Aladin categoryName → targetAge"""
    if not cat:
        if genre_default == "그림책":
            return "유아"
        return "초등 중학년"
    if "초등1~2" in cat or "저학년" in cat or "1~2학년" in cat:
        return "초등 저학년"
    if "초등3~4" in cat or "3~4학년" in cat:
        return "초등 중학년"
    if "초등5~6" in cat or "5~6학년" in cat:
        return "초등 고학년"
    if ">청소년>" in cat:
        return "청소년"
    if "유아" in cat or "그림책" in cat:
        return "유아"
    if genre_default == "그림책":
        return "유아"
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


# ── 메인 ──────────────────────────────────────────────────────────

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

    added    = 0
    merged   = 0
    skipped  = []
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

    for (isbn13, raw_title, round_label) in AWARD_BOOKS:

        # 명시적 중복 스킵
        if isbn13 in SKIP_DUPLICATE:
            skipped.append((raw_title[:40], round_label, isbn13, "명시적 중복(재판)"))
            continue

        print(f"  처리: {normalize_title(raw_title)[:35]} ({round_label})", end=" ... ", flush=True)

        # 한국 ISBN 게이트
        if not is_korean_isbn(isbn13):
            unresolved.append((raw_title[:40], round_label, isbn13, "비한국 ISBN"))
            print(f"미해결(비한국 ISBN)")
            continue

        # ── 장르/targetAge: raw 제목에서 먼저 추출 ───────────────────
        genre_from_raw, target_age_from_raw = extract_genre_from_raw(raw_title)

        # ── 중복 체크 (ISBN exact → title fallback) ─────────────────
        existing_key = isbn_idx.get(isbn13)
        if not existing_key:
            nt = normalize_title(raw_title)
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

        # ── 신규: Kakao enrichment ────────────────────────────────────
        kakao_doc = kakao_by_isbn(isbn13)
        throttle()

        aladin_item = None
        if not kakao_doc:
            aladin_item = aladin_by_isbn(isbn13)
            throttle()

        # title 검증
        source_title = (kakao_doc.get("title","") if kakao_doc
                        else aladin_item.get("title","") if aladin_item else "")
        if source_title:
            norm_src  = normalize_title(source_title)
            norm_hint = normalize_title(raw_title)
            if norm_hint not in norm_src and norm_src not in norm_hint:
                # 부제 제거 후 재확인
                clean_src  = normalize_title(clean_title(source_title))
                clean_hint = normalize_title(clean_title(raw_title))
                if clean_hint not in clean_src and clean_src not in clean_hint:
                    print(f"제목 불일치: '{source_title[:30]}' ≠ '{clean_title(raw_title)[:30]}'")
                    skipped.append((raw_title[:40], round_label, isbn13,
                                    f"제목불일치: {source_title[:30]}"))
                    continue

        if not kakao_doc and not aladin_item:
            unresolved.append((raw_title[:40], round_label, isbn13, "enrichment 실패"))
            print("미해결(enrichment 실패)")
            continue

        # 세트/빅북 차단
        bad_words = ["세트", "빅북", "체험판", "전2권", "전3권"]
        if any(w in (source_title or raw_title) for w in bad_words):
            skipped.append((raw_title[:40], round_label, isbn13, "세트/빅북"))
            print("스킵(세트/빅북)")
            continue

        # Aladin categoryName으로 targetAge 보완
        cat = aladin_item.get("categoryName","") if aladin_item else ""
        target_age = (target_age_from_raw
                      if target_age_from_raw
                      else infer_target_age_from_cat(cat, genre_from_raw))

        if target_age == "청소년":
            teen_flags.append((raw_title[:40], round_label, isbn13, cat))
            print(f"청소년 플래그 → 포함하되 표기")

        # 신규 book 구성
        if kakao_doc:
            raw_t   = kakao_doc.get("title", raw_title)
            authors = kakao_doc.get("authors", [])
            pub     = kakao_doc.get("publisher", "")
            dt      = kakao_doc.get("datetime", "")
            thumb   = kakao_doc.get("thumbnail", "")
            year    = int(dt[:4]) if dt and len(dt) >= 4 else None
            contents = (kakao_doc.get("contents") or "").strip()
        else:
            raw_t   = aladin_item.get("title", raw_title)
            authors = re.split(r",\s*", aladin_item.get("author", ""))
            pub     = aladin_item.get("publisher", "")
            dt      = aladin_item.get("pubDate", "")
            thumb   = aladin_item.get("cover", "")
            year    = int(dt[:4]) if dt and len(dt) >= 4 else None
            contents = (aladin_item.get("description") or "").strip()

        ct = clean_title(raw_t) or clean_title(raw_title)
        ca = (clean_author(authors) if kakao_doc else
              re.sub(r"\s*\(지은이\)|\s*\(그림\)|\s*\(옮긴이\)", "",
                     authors[0] if authors else "").strip())

        genre_label = {"그림책": "그림책", "동시": "동시"}.get(genre_from_raw, "동화")
        age_label   = {"유아": "유아", "초등 저학년": "초등 저학년",
                       "초등 중학년": "초등 중학년",
                       "초등 고학년": "초등 고학년"}.get(target_age, "초등 중학년")

        # why 생성
        genre_kor = {"그림책": "그림책", "동시": "동시집", "동화": "동화"}.get(genre_from_raw, "동화")
        if contents and len(contents) > 20:
            first = contents.split(".")[0].strip()
            if 15 < len(first) < 80:
                why = f"눈높이아동문학상 {round_label}. {first}."
            else:
                why = f"눈높이아동문학상 {round_label}. 대교 주관 어린이 창작 {genre_kor} 수상작."
        else:
            why = f"눈높이아동문학상 {round_label}. 대교 주관 어린이 창작 {genre_kor} 수상작."

        new_book = {
            "isbn":      isbn13,
            "title":     ct,
            "author":    ca,
            "publisher": pub,
            "lists":     [AWARD_ID],
            "year":      year,
            "targetAge": age_label,
            "genre":     genre_label,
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

    # 저장
    d["meta"]["lastUpdated"] = datetime.date.today().isoformat()
    after_count = len(books)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

    print("\n" + "="*60)
    print(f"books: {before_count} → {after_count}  (+{after_count - before_count})")
    print(f"신규: {added} / 병합: {merged} / 스킵: {len(skipped)} / 미해결: {len(unresolved)}")

    if teen_flags:
        print("\n[청소년 플래그]")
        for t, r, i, c in teen_flags:
            print(f"  {i} {t} [{r}]")

    if skipped:
        print("\n[스킵]")
        for t, r, i, reason in skipped:
            print(f"  - {t} [{r}] {reason}")

    if unresolved:
        print("\n[미해결]")
        for t, r, i, reason in unresolved:
            print(f"  - {t} [{r}] {reason}")

    print("\n[수집 범위 메모]")
    print("  확인 회차: 13·15·19·20·24~32회")
    print("  1~12·14·16~18·21~23회: 단행본 미출판 또는 탐색 결과 없음")
    print("  공식 award 페이지 empty → Aladin 타이틀 프로벤스 방식 사용")


if __name__ == "__main__":
    main()
