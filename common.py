"""두 앱(체험 앱, 안내 사이트)이 같이 쓰는 문항, 설명글, 데이터 저장 코드."""
from __future__ import annotations

import os
import random
from datetime import datetime, timezone, timedelta

import pandas as pd
import streamlit as st

# 검사 문항: (번호, 문장, 영역, 역문항 여부). 영역은 성격 5요인이며 화면에는 보이지 않는다.
DOMAINS = ["외향성", "개방성", "성실성", "친화성", "정서 안정성"]

QUESTIONS = [
    (1, "처음 보는 사람에게 먼저 말을 거는 편이다.", "외향성", False),
    (2, "쉬는 시간에는 혼자 있기보다 친구들과 이야기하며 보낸다.", "외향성", False),
    (3, "모둠 발표를 할 때 내가 앞에 나서서 말하는 편이다.", "외향성", False),
    (4, "주말에 약속이 연달아 있으면 기운이 빠진다.", "외향성", True),
    (5, "처음 가 본 식당에서는 안 먹어 본 메뉴를 고른다.", "개방성", False),
    (6, "수업과 상관없는 주제라도 궁금하면 찾아본다.", "개방성", False),
    (7, "영화나 노래를 접할 때 숨은 의미를 생각해 본다.", "개방성", False),
    (8, "익숙한 방법이 있으면 새로운 방법은 시도하지 않는다.", "개방성", True),
    (9, "시험 공부를 시작할 때 계획표부터 짠다.", "성실성", False),
    (10, "숙제는 마감 하루 전보다 일찍 끝낸다.", "성실성", False),
    (11, "책상이나 가방이 어질러져 있으면 신경 쓰인다.", "성실성", False),
    (12, "해야 할 일을 미루다가 급하게 하는 경우가 많다.", "성실성", True),
    (13, "친구가 고민을 말하면 하던 일을 멈추고 들어 준다.", "친화성", False),
    (14, "모둠 활동에서 의견이 갈리면 내 의견을 양보하는 편이다.", "친화성", False),
    (15, "다른 사람이 실수해도 쉽게 이해하고 넘어간다.", "친화성", False),
    (16, "토론에서 상대 주장의 약점을 짚는 것이 즐겁다.", "친화성", True),
    (17, "시험 전날에도 잠을 잘 잔다.", "정서 안정성", False),
    (18, "친구의 답장이 늦어도 크게 신경 쓰지 않는다.", "정서 안정성", False),
    (19, "사소한 실수를 한 날은 그 장면이 계속 떠오른다.", "정서 안정성", True),
    (20, "기분이 하루에도 여러 번 크게 바뀐다.", "정서 안정성", True),
]

# 화면에 보여 줄 순서: 영역이 티 나지 않게 섞되, 모든 참여자에게 같은 순서
SHOW_ORDER = [q[0] for q in QUESTIONS]
random.Random(2026).shuffle(SHOW_ORDER)

SCALE = ["전혀 아니다", "아니다", "보통이다", "그렇다", "매우 그렇다"]

# 모든 참여자에게 똑같이 보여 주는 성격 설명
DESCRIPTION = [
    "당신은 마음을 터놓을 사람을 신중하게 고르는 편이며, 한번 믿은 사람에게는 깊이 의지합니다.",
    "남들이 잘 모르는 고민을 혼자 오래 품고 있을 때가 있습니다.",
    "스스로 정한 기준이 있어서, 그 기준에 못 미치면 자신에게 꽤 엄격해집니다.",
    "아직 자신의 가능성을 다 보여 주지 못했다고 느끼고 있습니다.",
    "분위기를 읽는 감각이 있어서, 말하지 않아도 상대의 기분 변화를 알아차리는 편입니다.",
    "누군가 정해 준 답보다 스스로 납득한 답을 더 믿습니다.",
    "결정을 내린 뒤에도 다른 선택이 더 나았을지 한 번쯤 다시 생각해 봅니다.",
    "요즘 들어 앞으로 무엇을 하고 싶은지 생각하는 시간이 늘었습니다.",
]

FIT_LABELS = {0: "전혀 맞지 않는다", 1: "거의 맞지 않는다", 2: "조금 맞는다",
              3: "어느 정도 맞는다", 4: "잘 맞는다", 5: "매우 잘 맞는다"}

COLUMNS = (["timestamp"] + [f"q{n}" for n in range(1, 21)] + ["fit"]
           + [f"s{n}" for n in range(1, len(DESCRIPTION) + 1)])

KST = timezone(timedelta(hours=9))
LOCAL_CSV = os.path.join(os.path.dirname(__file__), "data", "responses.csv")


def secret(key: str, default=""):
    """secrets가 없어도 오류 없이 값을 읽는다."""
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


def _key_info():
    """서비스 계정 키: JSON 파일 내용을 통째로 붙여 넣은 gcp_json을 읽는다."""
    raw = secret("gcp_json", None)
    if raw:
        import json
        return json.loads(raw)
    info = secret("gcp_service_account", None)
    return dict(info) if info else None


def _use_sheet() -> bool:
    return bool(secret("gcp_json", None) or secret("gcp_service_account", None)) and bool(secret("sheet_url", None))


@st.cache_resource
def _worksheet():
    import gspread
    from google.oauth2.service_account import Credentials

    creds = Credentials.from_service_account_info(
        _key_info(),
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    ws = gspread.authorize(creds).open_by_url(st.secrets["sheet_url"]).sheet1
    if ws.row_values(1) != COLUMNS:  # 첫 줄에 열 이름이 없으면 만든다
        ws.update([COLUMNS], "A1")
    return ws


def save_response(answers: dict[int, int], fit: int, sentences: dict[int, int | None]) -> None:
    """answers: 문항번호 -> 1~5, fit: 0~5, sentences: 문장번호 -> 1(맞다)/0(아니다)/None"""
    row = [datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")]
    row += [answers[n] for n in range(1, 21)]
    row += [fit]
    row += ["" if sentences.get(n) is None else sentences[n] for n in range(1, len(DESCRIPTION) + 1)]
    if _use_sheet():
        _worksheet().append_row(row, value_input_option="RAW")
    else:  # 구글 시트 설정이 없으면 CSV로 저장(테스트용)
        os.makedirs(os.path.dirname(LOCAL_CSV), exist_ok=True)
        new = not os.path.exists(LOCAL_CSV)
        pd.DataFrame([row], columns=COLUMNS).to_csv(LOCAL_CSV, mode="a", header=new, index=False)
    load_responses.clear()


@st.cache_data(ttl=60)
def load_responses() -> pd.DataFrame:
    """모든 응답을 표로 불러온다. 1분마다 새로 읽는다."""
    if _use_sheet():
        df = pd.DataFrame(_worksheet().get_all_records(), columns=COLUMNS)
    elif os.path.exists(LOCAL_CSV):
        df = pd.read_csv(LOCAL_CSV)
    else:
        df = pd.DataFrame(columns=COLUMNS)
    for c in COLUMNS[1:]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=[f"q{n}" for n in range(1, 21)] + ["fit"])
    return df.reset_index(drop=True)


def domain_scores(df: pd.DataFrame) -> pd.DataFrame:
    """영역별 평균 점수(1~5). 역문항은 6에서 빼서 뒤집는다."""
    out = pd.DataFrame(index=df.index)
    for d in DOMAINS:
        cols = [(6 - df[f"q{n}"]) if rev else df[f"q{n}"] for n, _, dom, rev in QUESTIONS if dom == d]
        out[d] = pd.concat(cols, axis=1).mean(axis=1)
    return out
