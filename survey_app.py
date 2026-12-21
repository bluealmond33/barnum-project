"""체험 앱: 성격 검사 -> 모두에게 같은 설명 -> 일치도 평가 -> 정체 공개"""
import time

import streamlit as st

from common import DESCRIPTION, FIT_LABELS, QUESTIONS, SCALE, SHOW_ORDER, load_responses, save_response, secret

st.set_page_config(page_title="나를 알아보는 성격 검사", page_icon="🔍", layout="centered")

PER_PAGE = 5
PAGES = len(SHOW_ORDER) // PER_PAGE
TEXT = {n: t for n, t, _, _ in QUESTIONS}
GUIDE_URL = secret("guide_url")

ss = st.session_state
ss.setdefault("step", "start")     # start -> quiz -> analyzing -> result -> reveal
ss.setdefault("page", 0)
ss.setdefault("answers", {})
ss.setdefault("submitted", False)


def go(step):
    ss.step = step
    st.rerun()


# 시작 화면
if ss.step == "start":
    st.title("나를 알아보는 성격 검사")
    st.write("20개의 질문에 답하면, 응답을 분석해 당신의 성격을 설명해 드립니다.  \n"
             "정답은 없으니 평소의 나를 떠올리며 솔직하게 답해 주세요. 약 3분 걸립니다.")
    st.info("이름, 학번 등 개인 정보는 수집하지 않으며 모든 응답은 익명으로 처리됩니다.  \n"
            "응답은 「무사히 어른이 될 수 있을까」 독서 탐구 활동의 자료로만 사용됩니다.")
    if ss.submitted:
        st.warning("이 브라우저에서는 이미 검사에 참여했어요. 참여해 주셔서 고마워요!")
        if st.button("결과 공개 화면 다시 보기"):
            go("reveal")
    else:
        agree = st.checkbox("위 내용을 확인했으며 검사에 참여합니다.")
        if st.button("검사 시작하기", type="primary", disabled=not agree, width="stretch"):
            ss.page = 0
            go("quiz")

# 검사 화면
elif ss.step == "quiz":
    p = ss.page
    st.progress((p + 1) / PAGES, text=f"{p + 1} / {PAGES}")
    st.caption("각 문장이 나와 얼마나 비슷한지 골라 주세요.")
    nums = SHOW_ORDER[p * PER_PAGE:(p + 1) * PER_PAGE]
    for i, n in enumerate(nums):
        st.markdown(f"**{p * PER_PAGE + i + 1}. {TEXT[n]}**")
        prev = ss.answers.get(n)
        pick = st.radio(TEXT[n], SCALE, index=None if prev is None else prev - 1,
                        horizontal=True, key=f"q{n}", label_visibility="collapsed")
        if pick is not None:
            ss.answers[n] = SCALE.index(pick) + 1
        st.write("")
    done = all(n in ss.answers for n in nums)
    left, right = st.columns(2)
    if p > 0 and left.button("이전", width="stretch"):
        ss.page -= 1
        st.rerun()
    label = "결과 보기" if p == PAGES - 1 else "다음"
    if right.button(label, type="primary", width="stretch"):
        if not done:
            st.error("모든 문항에 답해 주세요.")
        elif p == PAGES - 1:
            go("analyzing")
        else:
            ss.page += 1
            st.rerun()

# 분석 중 연출
elif ss.step == "analyzing":
    st.title("응답을 분석하고 있습니다…")
    bar = st.progress(0, text="20개 문항의 응답 패턴을 바탕으로 성격 특성을 계산하는 중입니다.")
    for i in range(1, 101, 4):
        time.sleep(0.1)
        bar.progress(i / 100, text="20개 문항의 응답 패턴을 바탕으로 성격 특성을 계산하는 중입니다.")
    go("result")

# 결과 + 일치도 평가
elif ss.step == "result":
    st.title("당신의 성격 분석 결과")
    with st.container(border=True):
        st.write(" ".join(DESCRIPTION))
    st.divider()
    st.subheader("이 설명은 나와 얼마나 잘 맞나요?")
    fit = st.radio("일치도", list(FIT_LABELS), index=None, horizontal=True,
                   format_func=lambda v: f"{v}", label_visibility="collapsed")
    st.caption("0 전혀 맞지 않는다 · 5 매우 잘 맞는다")
    with st.expander("(선택) 각 문장이 나에게 해당하는지 골라 주세요"):
        sentences = {}
        for i, s in enumerate(DESCRIPTION, 1):
            pick = st.radio(s, ["맞다", "아니다"], index=None, horizontal=True, key=f"s{i}")
            sentences[i] = None if pick is None else int(pick == "맞다")
    if st.button("제출하기", type="primary", width="stretch"):
        if fit is None:
            st.error("일치도를 골라 주세요.")
        else:
            try:
                save_response(ss.answers, fit, sentences)
            except Exception as e:
                st.error(f"저장 중 문제가 생겼어요: {type(e).__name__}: {e}")
                st.stop()
            ss.fit = fit
            ss.submitted = True
            go("reveal")

# 정체 공개
elif ss.step == "reveal":
    st.title("사실, 이 설명은 모든 참여자에게 똑같았습니다.")
    st.write("당신이 어떤 답을 골랐든, 이 검사는 모든 참여자에게 같은 성격 설명을 보여 주었습니다. "
             "그런데도 많은 사람이 그 설명이 자신과 잘 맞는다고 느낍니다. "
             "누구에게나 해당하는 일반적인 설명을 나만을 위한 설명으로 받아들이는 이 현상을 "
             "**바넘 효과**라고 합니다.")
    df = load_responses()
    if len(df):
        a, b = st.columns(2)
        a.metric("지금까지 참여한 사람", f"{len(df)}명")
        b.metric("평균 일치도 (5점 만점)", f"{df['fit'].mean():.1f}점")
        if "fit" in ss:
            share = (df["fit"] >= 4).mean() * 100
            st.write(f"당신은 **{ss.fit}점**을 주었고, 참여자의 **{share:.0f}%**가 4점 이상을 주었어요.")
    st.warning("아직 검사를 하지 않은 친구에게는 비밀로 해 주세요!")
    st.caption("이 검사는 참여자를 속이는 방식으로 진행되었습니다. 자신의 응답을 자료에서 빼고 싶다면 "
               "탐구 모둠에게 말해 주세요.")
    if GUIDE_URL:
        st.link_button("왜 이런 일이 일어날까? 탐구 결과 보러 가기", GUIDE_URL,
                       type="primary", width="stretch")
