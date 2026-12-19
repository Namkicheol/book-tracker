#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tier-1 수상작 수집 스크립트
대상: bir-award / moonji-award / changbi-award / maehaesong-award / sagyejeol-award (4·5회 갭)

규칙:
- ISBN-10 → ISBN-13 변환 후 Kakao로 title 검증 (match 실패 → 미해결)
- K코드 → Kakao title+author 검색으로 ISBN-13 해석
- 기존 books와 ISBN-13 exact 또는 정규화된 title+author로 dedup
- 청소년/성인 targetAge 판단되면 버림
- 배치 50건마다 ~1s 대기
"""

import json, urllib.request, urllib.parse, time, os, sys, re, unicodedata

KAKAO_KEY = "2d06d393fabebae4fab202af55a80379"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE, "data", "book-recommendations.json")

# ──────────────────────────────────────────
# Tier-1 원본 데이터 (이전 리서치 세션에서 알라딘 페이지 직접 확인된 것만)
# 형식: (isbn10_or_None, title, author, award_id, targetAge, genre, why)
# isbn10=None 이면 K코드나 미확인 → Kakao title+author 검색으로 해결
# ──────────────────────────────────────────

BIR_AWARD_BOOKS = [
    # ── 동화 부문 ──────────────────────────────────
    ("8949122073", "언제나 다정 죽집",         "우신영",     "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 죽집을 하는 할머니와 아이의 따뜻한 일상 동화."),
    ("8949122081", "호랑이를 부탁해",           "설상록",     "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 호랑이를 돌보게 된 아이의 유쾌한 모험."),
    ("8949122030", "핼러윈 마을에 캐럴이 울리면","성요셉",   "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 핼러윈과 크리스마스가 뒤섞인 마을의 유머러스한 이야기."),
    ("8949121999", "천하제일 치킨쇼",           "이희정",     "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 치킨 가게를 둘러싼 동네 아이들의 유쾌한 경쟁기."),
    ("8949121948", "일곱 번째 노란 벤치",       "은영",       "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 공원 벤치에서 시작되는 이웃과의 작은 연결."),
    ("8949121964", "단어의 여왕",               "신소영",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 단어를 모으는 소녀의 상상력 가득한 이야기."),
    ("8949121921", "강남 사장님",               "이지음",     "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 아파트 단지 꼬마 사장님의 좌충우돌 창업기."),
    ("8949121859", "담을 넘은 아이",            "김정민",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 담장 하나로 나뉜 두 아이의 우정 이야기."),
    ("8949121840", "신통방통 홈쇼핑",           "이분희",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 홈쇼핑을 모방한 아이들의 웃음 가득한 놀이."),
    ("8949121816", "바꿔!",                     "박상기",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 서로 바꾸고 싶은 두 아이의 엉뚱한 실험."),
    ("8949101874", "차마고도를 넘어",           "유재숙",     "bir-award", "초등 고학년", "동화",   "황금도깨비상 동화 대상. 차마고도 역사 배경의 소년 성장 이야기."),
    ("8949121484", "으랏차차 뚱보 클럽",        "전현정",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 체중 때문에 속상한 아이들이 함께 성장하는 유쾌한 동화."),
    ("8949121336", "빨강 연필",                 "신수현",     "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 빨간 연필 하나로 벌어지는 신비한 이야기."),
    ("8949121069", "건방진 도도군",             "강정연",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 거만한 척하지만 속은 여린 도도군의 성장기."),
    ("8949120186", "흐린 후 차차 갬",           "김선희",     "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 흐린 날처럼 복잡한 감정을 풀어가는 아이 이야기."),
    ("8949180197", "영모가 사라졌다",           "공지희",     "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 갑자기 사라진 친구 영모를 찾는 과정의 심리 동화."),
    ("8949100487", "이모의 결혼식",             "선현경",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 이모 결혼식 준비 과정에서 가족의 따뜻함을 배우는 이야기."),
    ("894910153X", "어처구니 이야기",           "박연철",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 옛이야기 속 어처구니들의 유쾌하고 신나는 모험."),
    ("8949100401", "바람 부는 날",              "정순희",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 바람 부는 날 아이들의 일상을 따뜻하게 그린 동화."),
    ("8949101580", "입이 똥꼬에게",             "박경효",     "bir-award", "초등 저학년", "동화",   "황금도깨비상 동화 대상. 몸속 기관들의 엉뚱한 대화로 배우는 유머 동화."),
    ("8949101742", "양들을 부탁해",             "김세진",     "bir-award", "초등 중학년", "동화",   "황금도깨비상 동화 대상. 양 떼를 지키는 목동 소년의 책임감 성장기."),
    ("8949101645", "비야, 안녕!",               "한자영",     "bir-award", "유아",       "그림책",  "황금도깨비상 그림책 대상. 비와 아이의 따뜻한 만남을 그린 그림책."),
    ("8949101629", "진짜 나무가 된다면",        "김진철",     "bir-award", "초등 저학년", "그림책",  "황금도깨비상 그림책 대상. 나무가 되고 싶은 아이의 상상력을 담은 그림책."),
    ("894910170X", "행복한 두더지",             "김명석",     "bir-award", "유아",       "그림책",  "황금도깨비상 그림책 대상. 두더지의 소소한 일상에서 찾는 행복 그림책."),
    # ── 그림책 부문 ───────────────────────────────
    ("8949102676", "치코",                      "김순현",     "bir-award", "유아",       "그림책",  "황금도깨비상 그림책 대상. 작은 치코의 존재감을 따뜻하게 담은 그림책."),
    ("8949102552", "친구를 만지지 않아요",      "육월식",     "bir-award", "유아",       "그림책",  "황금도깨비상 그림책 대상. 경계와 배려를 자연스럽게 알려주는 그림책."),
    ("8949102609", "일곱 할머니와 놀이터",      "구돌",       "bir-award", "유아",       "그림책",  "황금도깨비상 그림책 대상. 놀이터를 둘러싼 할머니들의 유쾌한 이야기."),
    ("8949102544", "그들은 결국 브레멘에 가지 못했다", "루리", "bir-award", "초등 저학년","그림책", "황금도깨비상 그림책 대상. 브레멘 음악대 이야기를 비튼 위트 넘치는 그림책."),
    ("9788949102511", "이상한 하루",            "연수",       "bir-award", "유아",       "그림책",  "황금도깨비상 그림책 대상. 일상 속 이상한 일들을 유머러스하게 담은 그림책."),  # ISBN-13 직접 입력
    ("8949102528", "보이니?",                   "김은영",     "bir-award", "유아",       "그림책",  "황금도깨비상 그림책 대상. 숨바꼭질처럼 찾아보는 재미있는 그림책."),
    ("8949101904", "사소한 소원만 들어주는 두꺼비", "전금자", "bir-award", "초등 저학년","그림책", "황금도깨비상 그림책 대상. 작은 소원만 들어주는 두꺼비와 아이의 이야기."),
    ("894910184X", "벽",                        "정진호",     "bir-award", "초등 저학년", "그림책",  "황금도깨비상 그림책 대상. 벽이라는 소재로 편견과 경계를 이야기하는 그림책."),
]

MOONJI_AWARD_BOOKS = [
    # 알라딘 페이지 2페이지 합산 (회차 확인된 것)
    ("8954690181", "마스크 요정과 꼬마꽃벌",     "정범종",   "moonji-award", "초등 저학년", "동화",  "문학동네어린이문학상 수상. 마스크 쓴 요정과 꽃벌의 우정을 담은 동화."),
    ("8954690696", "리보와 앤",                   "어윤정",   "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 대상. 이름 없는 존재들의 따뜻한 연대 이야기."),
    ("8954682081", "오늘부터 배프! 베프!",        "지안",     "moonji-award", "초등 저학년", "동화",  "문학동네어린이문학상 대상. 단짝 친구가 되는 설레고 짠한 과정을 담은 동화."),
    ("8954684033", "긴긴밤",                      "루리",     "moonji-award", "초등 저학년", "동화",  "문학동네어린이문학상 대상. 흰긴수염고래와 북극곰 새끼의 긴 밤을 그린 동화."),
    ("8954674631", "5번 레인",                    "은소홀",   "moonji-award", "초등 고학년", "동화",  "문학동네어린이문학상 대상. 수영 선수 소녀의 성장과 우정을 담은 스포츠 동화."),
    ("8954653502", "순재와 키완",                 "오하림",   "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 수상. 한국 아이와 에티오피아 아이의 우정 이야기."),
    ("8954649955", "와우의 첫 책",                "주미경",   "moonji-award", "유아",        "그림책","문학동네어린이문학상 수상. 책을 처음 만나는 아이의 설렘을 담은 그림책."),
    ("8954642950", "제후의 선택",                 "김태호",   "moonji-award", "초등 고학년", "동화",  "문학동네어린이문학상 수상. 중요한 결정 앞에 선 소년의 성장 이야기."),
    ("8954644317", "쿵푸 아니고 똥푸",            "차영아",   "moonji-award", "초등 저학년", "동화",  "문학동네어린이문학상 수상. 무술 대신 엉뚱한 기술을 개발하는 아이의 유쾌한 이야기."),
    ("8954638112", "여름이 반짝",                 "김수빈",   "moonji-award", "초등 저학년", "동화",  "문학동네어린이문학상 수상. 잊지 못할 여름의 순간들을 담은 동화."),
    ("8954634745", "노잣돈 갚기 프로젝트",        "김진희",   "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 수상. 할머니 노잣돈을 갚기 위한 아이의 따뜻한 프로젝트."),
    ("8954623751", "삼백이의 칠일장",             "천효정",   "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 수상. 개 삼백이와 함께한 칠 일간의 소중한 이야기."),
    ("8954622003", "방학 탐구 생활",              "김선정",   "moonji-award", "초등 저학년", "동화",  "문학동네어린이문학상 수상. 방학을 탐구하듯 보내는 아이의 일상 동화."),
    ("8954620264", "시간 가게",                   "이나영",   "moonji-award", "초등 저학년", "동화",  "문학동네어린이문학상 수상. 시간을 파는 가게에서 벌어지는 판타지 동화."),
    ("8954617352", "열세 번째 아이",              "이은용",   "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 수상. 열세 번째로 태어난 아이의 특별한 이야기."),
    ("8954617891", "몬스터 바이러스 도시",        "최양선",   "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 수상. 도시를 위협하는 바이러스 몬스터에 맞선 아이들."),
    ("8954612881", "봉주르, 뚜르",                "한윤섭",   "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 수상. 프랑스를 배경으로 한 소년의 성장과 자전거 여행."),
    ("8954613667", "곰의 아이들",                 "류화선",   "moonji-award", "초등 저학년", "동화",  "문학동네어린이문학상 수상. 곰 아이들과 함께하는 신비로운 숲 이야기."),
    ("8954604048", "내 가슴에 해마가 산다",       "김려령",   "moonji-award", "초등 고학년", "동화",  "문학동네어린이문학상 수상. 기억과 감정을 상징하는 해마를 통한 성장 이야기."),
    # K코드 항목 (title+author Kakao 검색)
    (None,          "컵라면은 절대로 불어선 안 돼", "김지완",  "moonji-award", "초등 저학년", "동화",  "문학동네어린이문학상 수상. 컵라면처럼 딱 맞는 타이밍의 소중함을 담은 동화."),
    (None,          "리플레이",                    "이윤정",  "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 수상. 시간을 되감을 수 있다면을 상상하는 SF 동화."),
    (None,          "어느 날 문이 사라졌다",        "김은영",  "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 수상. 갑자기 모든 문이 사라진 세계에서 벌어지는 이야기."),
    (None,          "나비도감",                    "최현진",  "moonji-award", "초등 중학년", "동화",  "문학동네어린이문학상 수상. 나비를 채집하며 떠나는 과학과 성장의 여정."),
]

CHANGBI_AWARD_BOOKS = [
    # 창비 좋은어린이책 원고 공모 수상작 (어린이 부문만, 알라딘 CID=181890 확인)
    ("8936443232", "루호",                         "채은하",  "changbi-award", "초등 고학년", "동화",  "창비 좋은어린이책 대상. 특별한 능력을 가진 아이의 정체성과 우정."),
    ("8936443178", "마지막 레벨 업",               "윤영주",  "changbi-award", "초등 고학년", "동화",  "창비 좋은어린이책 대상. 게임 속 마지막 레벨을 향해 달리는 아이들의 성장."),
    ("8936443038", "우주로 가는 계단",             "전수경",  "changbi-award", "초등 고학년", "동화",  "창비 좋은어린이책 대상. 우주를 꿈꾸는 소녀의 계단 하나하나 오르는 이야기."),
    ("8936442929", "도깨비폰을 개통하시겠습니까?", "박하익",  "changbi-award", "초등 고학년", "동화",  "창비 좋은어린이책 대상. 도깨비와 연결된 스마트폰으로 벌어지는 유쾌한 이야기."),
    ("8936414089", "나는 3학년 2반 7번 애벌레",    "김원아",  "changbi-award", "초등 저학년", "동화",  "창비 좋은어린이책 대상. 애벌레처럼 천천히 자라는 아이의 학교 적응기."),
    ("8936414011", "내 모자야",                    "임선영",  "changbi-award", "유아",        "그림책","창비 좋은어린이책 대상. 자기 것에 대한 집착과 나눔을 배우는 그림책."),
    ("8936442767", "앵무새 돌려주기 대작전",       "임지윤",  "changbi-award", "초등 중학년", "동화",  "창비 좋은어린이책 대상. 앵무새를 돌려주기 위한 유쾌한 소동 이야기."),
    ("8936442716", "기호 3번 안석뽕",              "진형민",  "changbi-award", "초등 중학년", "동화",  "창비 좋은어린이책 대상. 학급 선거에 뛰어든 엉뚱한 후보의 선거 도전기."),
    ("8936451332", "엄마 사용법",                  "김성진",  "changbi-award", "초등 저학년", "동화",  "창비 좋은어린이책 대상. 엄마를 다루는 법을 고민하는 아이의 유머러스한 이야기."),
    ("8936451510", "지우개 똥 쪼물이",             "조규영",  "changbi-award", "초등 저학년", "동화",  "창비 좋은어린이책 대상. 지우개 똥으로 만든 캐릭터와 벌어지는 재미있는 이야기."),
    # 창비어린이 신인문학상 동화 부문 (단행본 출판 확인된 것 — Kakao title 검색)
    (None, "여우 자전거",   "임혜령", "changbi-award", "초등 저학년", "동화",  "창비어린이 신인문학상 동화 대상. 여우와 함께 자전거를 타는 신나는 모험."),
    (None, "새아빠",        "신남례", "changbi-award", "초등 중학년", "동화",  "창비어린이 신인문학상 동화 대상. 새아빠와 함께 새로운 가족이 되어가는 이야기."),
    (None, "기다려!",       "김태호", "changbi-award", "초등 저학년", "동화",  "창비어린이 신인문학상 동화 대상. 기다림의 의미를 배우는 유쾌한 동화."),
    (None, "너도 늑대 봤지?","심정희","changbi-award", "초등 저학년", "동화",  "창비어린이 신인문학상 동화 대상. 늑대를 봤다는 소문으로 벌어지는 소동."),
    (None, "별명왕",        "이연지", "changbi-award", "초등 저학년", "동화",  "창비어린이 신인문학상 동화 대상. 별명을 짓는 것이 특기인 아이의 이야기."),
]

MAEHAESONG_AWARD_BOOKS = [
    # 문학과지성사 공식 발표 + 웹 검색 확인된 것만
    # 21회(2024.12 발표, 2025 출간): 비로와 호랑할배/조은주 → 이미 보유(9788932044200)
    # 20회(2023.12 발표, 2024 출간): 아일랜드/김지완 → 이미 보유(9788932043210)
    # 이 두 권은 이미 있으므로 lists 태그 추가만 필요. 신규 없음 — 하지만
    # 더 이전 회차들을 Kakao title+author 검색으로 추가
    # 출처: moonji.com + 웹 검색에서 언급된 수상작 (확인된 것만)
    (None, "나 혼자 사춘기",  "오늘",   "maehaesong-award", "초등 고학년", "동화", "마해송문학상 수상(제19회). 혼자 사춘기를 보내는 아이의 내면 성장기."),
    # 이전 회차들 — moonji.com 검색에서 언급된 작품 (제목+저자 확인된 것)
    (None, "겨울 해바라기",   "유영소", "maehaesong-award", "초등 중학년", "동화", "마해송문학상 수상(제1회). 겨울 속 해바라기처럼 꿋꿋이 자라는 아이의 이야기."),
]

# 사계절어린이문학상 4·5회 갭
# 4회(행운이 구르는 속도/김성운) → 이미 보유(9791169813341) — lists 태그 확인만
# 5회(현진에게/이수진) — K코드 K622031854, title+author Kakao 검색
SAGYEJEOL_GAP_BOOKS = [
    (None, "현진에게", "이수진", "sagyejeol-award", "초등 중학년", "동화",
     "사계절어린이문학상 제5회 수상. 현진에게 쓰는 편지 형식의 성장 동화."),
    # 6회 (박나현 하이 큐 / 이빛 우리 동네 줍기 철학자) — 범위 밖, 수집 안 함
]


# ──────────────────────────────────────────
# 유틸리티
# ──────────────────────────────────────────

def isbn10_to_13(s):
    s = s.replace("-", "").replace(" ", "").upper()
    if len(s) != 10:
        return None
    core = "978" + s[:9]
    total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(core))
    check = (10 - (total % 10)) % 10
    return core + str(check)


def normalize_title(t: str) -> str:
    """부제·수상명·판형 괄호 제거 후 소문자화"""
    t = re.sub(r"\s*[-–—]\s*(제\d+회|.*?문학상|.*?수상|.*?년|아동용|반양장|큰\s*판형).*", "", t)
    t = re.sub(r"\s*\(.*?\)", "", t)
    t = t.strip().lower()
    return t


def normalize_author(a: str) -> str:
    a = re.sub(r"\s*\(지은이\)|\s*\(그림\)|\s*글·그림|\s*글\s*·|\s*·\s*그림", "", a)
    a = a.split(",")[0].split("·")[0].strip()
    return a.lower()


def kakao_search_isbn(isbn13):
    url = f"https://dapi.kakao.com/v3/search/book?target=isbn&query={urllib.parse.quote(isbn13)}"
    req = urllib.request.Request(url, headers={"Authorization": f"KakaoAK {KAKAO_KEY}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            d = json.loads(r.read())
        docs = d.get("documents", [])
        return docs[0] if docs else None
    except Exception as e:
        print(f"  Kakao ISBN 조회 실패: {e}")
        return None


def kakao_search_title(title, author):
    q = urllib.parse.quote(title)
    url = f"https://dapi.kakao.com/v3/search/book?query={q}&size=10"
    req = urllib.request.Request(url, headers={"Authorization": f"KakaoAK {KAKAO_KEY}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            d = json.loads(r.read())
        docs = d.get("documents", [])
        norm_title = normalize_title(title)
        norm_author = normalize_author(author)
        for doc in docs:
            t_doc = normalize_title(doc.get("title", ""))
            a_doc = " ".join(doc.get("authors", [])).lower()
            if norm_title in t_doc or t_doc in norm_title:
                if not norm_author or norm_author in a_doc:
                    return doc
        # 저자 무시하고 제목만 매칭 (느슨한 매칭)
        for doc in docs:
            t_doc = normalize_title(doc.get("title", ""))
            if norm_title == t_doc:
                return doc
        return None
    except Exception as e:
        print(f"  Kakao 제목 검색 실패: {e}")
        return None


WORKER = "https://book-tracker-aladin.obangti.workers.dev"


def extract_isbn13(doc):
    """Kakao 문서에서 ISBN-13 추출 (K코드는 무시)"""
    isbn_field = doc.get("isbn", "")
    parts = isbn_field.split()
    for p in parts:
        p = p.strip()
        if p.startswith("978") and len(p) == 13 and p.isdigit():
            return p
    return None


def aladin_search_title(title, author=""):
    """Aladin Worker title 검색으로 ISBN-13 반환 (K코드 fallback용)"""
    q = urllib.parse.quote(title)
    url = f"{WORKER}/aladin/search?Query={q}&QueryType=Title&SearchTarget=Book&MaxResults=5"
    req = urllib.request.Request(url, headers={"User-Agent": "moms-books/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read())
        items = data.get("item", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        norm = normalize_title(title)
        for item in items:
            t = normalize_title(item.get("title", ""))
            if norm in t or t in norm:
                isbn13 = item.get("isbn13", "")
                if isbn13 and str(isbn13).startswith("978") and len(str(isbn13)) == 13:
                    return str(isbn13)
        return None
    except Exception as e:
        print(f"  Aladin 검색 실패: {e}")
        return None


def build_dedup_index(books):
    """ISBN-13 → isbn key, 정규화 title+author → isbn key"""
    isbn_idx = {}   # isbn13 → existing_isbn_key
    title_idx = {}  # (norm_title, norm_author) → existing_isbn_key
    for isbn_key, b in books.items():
        isbn_idx[isbn_key] = isbn_key
        nt = normalize_title(b.get("title", ""))
        na = normalize_author(b.get("author", ""))
        title_idx[(nt, na)] = isbn_key
        # 저자 없이도 색인
        title_idx[(nt, "")] = isbn_key
    return isbn_idx, title_idx


def age_is_adult(age: str) -> bool:
    return age in ("청소년", "성인") or "청소년" in age or "성인" in age


def genre_for_age(genre: str, age: str) -> str:
    if genre:
        return genre
    return "그림책" if age in ("유아",) else "동화"


# ──────────────────────────────────────────
# 메인 로직
# ──────────────────────────────────────────

def process_books(all_raw: list, books: dict, isbn_idx: dict, title_idx: dict) -> tuple:
    added = 0
    merged = 0
    discarded = 0
    unresolved = []
    call_count = 0

    def throttle():
        nonlocal call_count
        call_count += 1
        time.sleep(0.35)
        if call_count % 50 == 0:
            print(f"  [배치 {call_count}건] 1초 대기...")
            time.sleep(1.0)

    for (isbn10, title, author, award_id, target_age, genre, why) in all_raw:
        print(f"  처리: {title} ({author})", end=" ... ", flush=True)

        if age_is_adult(target_age):
            print("버림(청소년/성인)")
            discarded += 1
            continue

        # 1단계: ISBN-13 해석
        isbn13 = None
        kakao_doc = None

        if isbn10:
            if isbn10.startswith("978") and len(isbn10) == 13:
                isbn13_candidate = isbn10  # 이미 ISBN-13
            else:
                isbn13_candidate = isbn10_to_13(isbn10)

            if isbn13_candidate:
                kakao_doc = kakao_search_isbn(isbn13_candidate)
                throttle()
                if kakao_doc:
                    # 제목 검증
                    kakao_title_norm = normalize_title(kakao_doc.get("title", ""))
                    our_title_norm = normalize_title(title)
                    if our_title_norm in kakao_title_norm or kakao_title_norm in our_title_norm:
                        isbn13 = extract_isbn13(kakao_doc) or isbn13_candidate
                    else:
                        print(f"제목 불일치(ISBN조회): '{kakao_doc.get('title','')}' ≠ '{title}' → title 재검색")
                        kakao_doc = kakao_search_title(title, author)
                        throttle()
                        if kakao_doc:
                            isbn13 = extract_isbn13(kakao_doc)
                else:
                    # ISBN-13으로 못 찾으면 title 검색 fallback
                    kakao_doc = kakao_search_title(title, author)
                    throttle()
                    if kakao_doc:
                        isbn13 = extract_isbn13(kakao_doc)
            else:
                unresolved.append((title, author, award_id, "ISBN-10 변환 실패"))
                print("미해결(ISBN-10 변환 실패)")
                continue
        else:
            # K코드 또는 미제공 → title+author 검색
            kakao_doc = kakao_search_title(title, author)
            throttle()
            if kakao_doc:
                isbn13 = extract_isbn13(kakao_doc)

        if not isbn13:
            # Aladin Worker fallback
            isbn13 = aladin_search_title(title, author)
            throttle()
            if not isbn13:
                unresolved.append((title, author, award_id, "ISBN-13 확보 실패"))
                print("미해결(ISBN-13 없음)")
                continue
            print(f"[Aladin fallback → {isbn13}]", end=" ", flush=True)

        # 2단계: 중복 체크 (ISBN-13 exact 우선, 그다음 title+author)
        existing_key = isbn_idx.get(isbn13)
        if not existing_key:
            nt = normalize_title(title)
            na = normalize_author(author)
            existing_key = title_idx.get((nt, na)) or title_idx.get((nt, ""))

        if existing_key:
            # 기존 책 — lists에 award_id 추가
            existing_lists = set(books[existing_key].get("lists", []))
            if award_id not in existing_lists:
                books[existing_key]["lists"] = sorted(existing_lists | {award_id})
                print(f"병합 → {existing_key}")
                merged += 1
            else:
                print(f"이미 태깅됨 → {existing_key}")
            continue

        # 3단계: 신규 추가
        # Kakao에서 enrichment 데이터 수집
        kak_title    = kakao_doc.get("title", title) if kakao_doc else title
        kak_authors  = kakao_doc.get("authors", []) if kakao_doc else [author]
        kak_publisher= kakao_doc.get("publisher", "") if kakao_doc else ""
        kak_datetime = kakao_doc.get("datetime", "") if kakao_doc else ""
        kak_thumbnail= kakao_doc.get("thumbnail", "") if kakao_doc else ""
        kak_year     = int(kak_datetime[:4]) if kak_datetime and len(kak_datetime) >= 4 else None

        # 제목 정제: 부제 유지하되 알라딘식 "- 제N회..." 꼬리만 제거
        clean_title = re.sub(r"\s*-\s*(제\d+회|.*?문학상.*|.*?수상작.*|아동용|반양장|큰\s*판형).*$", "", kak_title).strip()

        # 저자 정제: "(지은이)" 등 태그 제거
        clean_author = ", ".join(
            a.replace("(지은이)", "").replace("(글)", "").replace("(그림)", "").strip()
            for a in kak_authors
        ).strip(", ")

        new_book = {
            "isbn":      isbn13,
            "title":     clean_title or title,
            "author":    clean_author or author,
            "publisher": kak_publisher,
            "lists":     [award_id],
            "year":      kak_year,
            "targetAge": target_age,
            "genre":     genre_for_age(genre, target_age),
            "why":       why,
        }
        if kak_thumbnail:
            new_book["thumbnail"] = kak_thumbnail

        books[isbn13] = new_book
        isbn_idx[isbn13] = isbn13
        nt2 = normalize_title(clean_title or title)
        na2 = normalize_author(clean_author or author)
        title_idx[(nt2, na2)] = isbn13
        title_idx[(nt2, "")] = isbn13

        print(f"신규 → {isbn13} ({clean_title})")
        added += 1

    return added, merged, discarded, unresolved


def main():
    print("=== Tier-1 수상작 수집 시작 ===")
    d = json.load(open(DATA_PATH, encoding="utf-8"))
    books = d["books"]

    before_count = len(books)
    print(f"시작 books 수: {before_count}")

    print("\n[1] dedup 인덱스 빌드...")
    isbn_idx, title_idx = build_dedup_index(books)
    print(f"  ISBN 인덱스: {len(isbn_idx)}개, 제목+저자 인덱스: {len(title_idx)}개")

    # [버그 수정] 하이큐!! 45 (9791136299574) 의 잘못된 sagyejeol-award 태그 제거
    # 6회 사계절어린이문학상 수상작 "하이, 큐!"(박나현)와 완전히 다른 만화책
    haikyu_isbn = "9791136299574"
    if haikyu_isbn in books:
        lst = books[haikyu_isbn].get("lists", [])
        if "sagyejeol-award" in lst:
            books[haikyu_isbn]["lists"] = sorted(set(lst) - {"sagyejeol-award"})
            # lists가 비면 해당 book을 아예 제거 (단일 오태깅 book)
            if not books[haikyu_isbn]["lists"]:
                del books[haikyu_isbn]
                print(f"  하이큐!! 45 — sagyejeol-award 오태깅 제거 + lists 비어 book 삭제")
            else:
                print(f"  하이큐!! 45 — sagyejeol-award 오태깅 제거 (다른 lists 유지)")

    # 사계절 4회 기존 books 태그 확인 (행운이 구르는 속도)
    sagyejeol_4th_isbn = "9791169813341"
    if sagyejeol_4th_isbn in books:
        lst = books[sagyejeol_4th_isbn].get("lists", [])
        if "sagyejeol-award" not in lst:
            books[sagyejeol_4th_isbn]["lists"] = sorted(set(lst) | {"sagyejeol-award"})
            print(f"  사계절 4회(행운이 구르는 속도) sagyejeol-award 태그 추가")
        else:
            print(f"  사계절 4회(행운이 구르는 속도) 이미 태깅됨")

    # 마해송 20·21회 기존 books 태그 확인
    for mhs_isbn, mhs_title in [("9788932043210", "아일랜드"), ("9788932044200", "비로와 호랑할배")]:
        if mhs_isbn in books:
            lst = books[mhs_isbn].get("lists", [])
            if "maehaesong-award" not in lst:
                books[mhs_isbn]["lists"] = sorted(set(lst) | {"maehaesong-award"})
                print(f"  마해송 {mhs_title} maehaesong-award 태그 추가")
            else:
                print(f"  마해송 {mhs_title} 이미 태깅됨")

    stats = {}
    total_added = 0
    total_merged = 0
    total_discarded = 0
    all_unresolved = []

    all_batches = [
        ("bir-award",          BIR_AWARD_BOOKS),
        ("moonji-award",       MOONJI_AWARD_BOOKS),
        ("changbi-award",      CHANGBI_AWARD_BOOKS),
        ("maehaesong-award",   MAEHAESONG_AWARD_BOOKS),
        ("sagyejeol-award(갭)", SAGYEJEOL_GAP_BOOKS),
    ]

    for batch_name, batch in all_batches:
        print(f"\n[처리] {batch_name} ({len(batch)}건)")
        added, merged, discarded, unresolved = process_books(
            batch, books, isbn_idx, title_idx
        )
        stats[batch_name] = {"신규": added, "병합": merged, "버림": discarded, "미해결": len(unresolved)}
        total_added += added
        total_merged += merged
        total_discarded += discarded
        all_unresolved.extend(unresolved)

    # meta.lastUpdated 갱신
    import datetime
    d["meta"]["lastUpdated"] = datetime.date.today().isoformat()

    # books를 ISBN 오름차순으로 정렬
    d["books"] = dict(sorted(books.items()))

    after_count = len(d["books"])

    # 저장
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

    print("\n" + "="*60)
    print("=== 완료 ===")
    print(f"books: {before_count} → {after_count} (신규 +{after_count - before_count})")
    print(f"총 신규 추가: {total_added}권")
    print(f"총 기존 병합(태그 추가): {total_merged}권")
    print(f"총 버림(청소년/성인): {total_discarded}권")
    print(f"총 미해결: {len(all_unresolved)}권")

    print("\n[소스별 통계]")
    for name, s in stats.items():
        print(f"  {name}: 신규 {s['신규']} / 병합 {s['병합']} / 버림 {s['버림']} / 미해결 {s['미해결']}")

    if all_unresolved:
        print("\n[미해결 목록]")
        for title, author, award, reason in all_unresolved:
            print(f"  - {title} ({author}) [{award}]: {reason}")

    return after_count


if __name__ == "__main__":
    main()
