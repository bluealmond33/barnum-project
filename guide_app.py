"""안내 사이트: 누적 결과 분석 + 개념 해설 + 성찰"""
import itertools

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from common import DESCRIPTION, QUESTIONS, SCALE, domain_scores, load_responses, secret

st.set_page_config(page_title="꼬리표와 시선", page_icon="🪞", layout="centered")
SURVEY_URL = secret("survey_url")

home, result, concept, cycle, reflect = st.tabs(["소개", "체험 결과", "개념 해설", "악순환", "성찰"])

# 소개
with home:
    st.title("성격 유형이라는 꼬리표와 타인의 시선")
    st.write("과학적 근거가 부족한 성격 유형 검사를 청소년은 왜 믿을까요? "
             "그리고 왜 우리는 남의 시선을 이렇게 의식할까요? "
             "「무사히 어른이 될 수 있을까」 1단원 '내가 너를 좋아하는 이유'와 5단원 '고데기와 맥주병'을 "
             "출발점으로, 직접 만든 성격 검사 체험과 그 결과를 함께 살펴봅니다.")
    st.info("아직 성격 검사를 하지 않았다면, 이 사이트를 보기 전에 먼저 참여해 주세요.")
    if SURVEY_URL:
        st.link_button("성격 검사 하러 가기", SURVEY_URL, width="stretch")

# 체험 결과
with result:
    st.header("체험 결과")
    df = load_responses()
    n = len(df)
    if n < 2:
        st.write("아직 응답이 충분히 모이지 않았어요. 응답이 2개 이상 모이면 결과가 나타납니다.")
    else:
        qcols = [f"q{i}" for i in range(1, 21)]
        X = df[qcols].to_numpy(dtype=float)
        st.caption(f"응답 {n}개 기준 · 1분마다 새로 고쳐집니다")

        # 1. 문항별 응답 분포
        st.subheader("1. 같은 질문, 서로 다른 대답")
        long = df[qcols].melt(var_name="문항", value_name="응답")
        long["문항"] = long["문항"].str[1:].astype(int)
        long["응답"] = long["응답"].astype(int).map(lambda v: SCALE[v - 1])
        cnt = long.groupby(["문항", "응답"]).size().reset_index(name="명")
        text = {q[0]: q[1] for q in QUESTIONS}
        cnt["문항 내용"] = cnt["문항"].map(lambda i: f"{i}. {text[i]}")
        fig = px.bar(cnt, y="문항 내용", x="명", color="응답", orientation="h",
                     category_orders={"응답": SCALE, "문항 내용": [f"{i}. {text[i]}" for i in range(1, 21)]},
                     color_discrete_sequence=px.colors.sequential.Blues[3:8])
        fig.update_layout(barmode="stack", barnorm="percent", height=760, yaxis_title=None,
                          xaxis_title="응답 비율(%)", legend_title=None, legend_orientation="h", legend_y=-0.08,
                          margin=dict(l=0, r=0, t=10, b=0))
        fig.update_yaxes(tickfont_size=11)
        st.plotly_chart(fig, width="stretch")

        diffs = [(X[i] != X[j]).sum() for i, j in itertools.combinations(range(n), 2)]
        same = sum(d == 0 for d in diffs)
        a, b = st.columns(2)
        a.metric("두 사람이 다르게 답한 문항 수(평균)", f"{np.mean(diffs):.1f} / 20")
        b.metric("20문항 답이 완전히 같은 쌍", f"{same}쌍")

        # 2. 성격 분포
        st.subheader("2. 이렇게 다양한 성격의 사람들이")
        dom = domain_scores(df)
        dl = dom.melt(var_name="영역", value_name="점수")
        fig = px.box(dl, x="영역", y="점수", points="all", color_discrete_sequence=["#1F5BD6"])
        fig.update_layout(height=360, yaxis_range=[0.8, 5.2], xaxis_title=None, margin=dict(t=10))
        st.plotly_chart(fig, width="stretch")
        st.caption("문항을 성격 5요인으로 묶어 계산한 점수(1~5)입니다. 점이 위아래로 넓게 퍼질수록 사람마다 성격이 다르다는 뜻입니다.")

        # 3. 같은 설명을 얼마나 믿었나
        st.subheader("3. 똑같은 설명을 이만큼 믿었습니다")
        a, b = st.columns(2)
        a.metric("평균 일치도 (5점 만점)", f"{df['fit'].mean():.2f}")
        b.metric("4점 이상을 준 비율", f"{(df['fit'] >= 4).mean() * 100:.0f}%")
        fc = df["fit"].astype(int).value_counts().reindex(range(6), fill_value=0).reset_index()
        fc.columns = ["일치도", "명"]
        fig = px.bar(fc, x="일치도", y="명", color_discrete_sequence=["#1F5BD6"])
        fig.update_layout(height=280, xaxis_dtick=1, margin=dict(t=10))
        st.plotly_chart(fig, width="stretch")

        scols = [f"s{i}" for i in range(1, len(DESCRIPTION) + 1)]
        if df[scols].notna().any().any():
            sr = pd.DataFrame({"문장": [f"{i}. {s}" for i, s in enumerate(DESCRIPTION, 1)],
                               "맞다고 한 비율": [df[c].mean() * 100 for c in scols],
                               "응답 수": [df[c].notna().sum() for c in scols]})
            fig = px.bar(sr, y="문장", x="맞다고 한 비율", orientation="h", hover_data=["응답 수"],
                         color_discrete_sequence=["#1F5BD6"])
            fig.update_layout(height=420, xaxis_range=[0, 100], yaxis_title=None, yaxis_autorange="reversed",
                              margin=dict(l=0, r=0, t=10))
            fig.update_yaxes(tickfont_size=11)
            st.plotly_chart(fig, width="stretch")

        # 4. 성격은 퍼져 있는데 믿음은 같았나
        st.subheader("4. 성격이 달라도 믿음은 같았을까?")
        if n >= 3:
            Z = X - X.mean(axis=0)
            U, S, _ = np.linalg.svd(Z, full_matrices=False)
            pts = pd.DataFrame(U[:, :2] * S[:2], columns=["x", "y"])
            pts["일치도"] = df["fit"].astype(int).values
            fig = px.scatter(pts, x="x", y="y", color="일치도", range_color=[0, 5],
                             color_continuous_scale="Blues")
            fig.update_traces(marker_size=11, marker_line_width=1, marker_line_color="#555")
            fig.update_layout(height=400, xaxis_visible=False, yaxis_visible=False, margin=dict(t=10))
            st.plotly_chart(fig, width="stretch")
            st.caption("점 하나가 한 사람입니다. 20문항 응답이 비슷한 사람끼리 가깝게 놓이도록 평면에 펼쳤습니다(주성분 분석). "
                       "점이 넓게 퍼져 있는데도 색(일치도)이 대부분 진하다면, 성격과 상관없이 같은 설명을 믿었다는 뜻입니다.")
        corr = dom.corrwith(df["fit"]).round(2)
        st.write("성격 영역 점수와 일치도의 상관계수 (0에 가까울수록 성격과 믿음이 무관)")
        st.dataframe(corr.rename("상관계수").to_frame().T, hide_index=True, width="stretch")

# 개념 해설
with concept:
    st.header("개념 해설")
    st.subheader("책 1단원: 성격 유형 해석의 한계")
    st.write("1단원 '내가 너를 좋아하는 이유'는 MBTI 같은 성격 유형으로 나와 남을 해석하는 방식의 한계를 다룹니다. "
             "실제로 MBTI는 같은 사람이 시간을 두고 다시 검사하면 유형이 바뀌는 경우가 많고, "
             "사람을 16개의 칸으로 나누는 방식은 연속적인 성격 차이를 지나치게 단순하게 만든다는 비판을 받습니다.")
    st.subheader("바넘 효과")
    st.write("누구에게나 해당하는 일반적인 설명을 나만을 위한 정확한 설명으로 받아들이는 현상입니다. "
             "1949년 심리학자 포러는 학생들에게 성격 검사를 시킨 뒤 모두에게 같은 설명을 나눠 주었는데, "
             "학생들은 평균 5점 만점에 4점 이상으로 자신과 잘 맞는다고 평가했습니다. "
             "우리 체험 앱은 이 실험을 따라 만든 것입니다.")
    st.subheader("책 5단원: 조명 효과")
    st.write("5단원 '고데기와 맥주병'이 다루는 조명 효과는, 무대 위 조명을 받는 것처럼 남들이 나를 실제보다 훨씬 많이 "
             "주목하고 있다고 착각하는 현상입니다. 눈에 띄는 티셔츠를 입은 학생에게 몇 명이 알아챘을지 예상하게 하자, "
             "실제로 알아챈 사람보다 두 배 가까이 많다고 답한 실험(길로비치 외, 2000)이 대표적입니다.")
    st.subheader("상상 속 관중")
    st.write("심리학자 엘킨드는 청소년기에 특히 '모두가 나를 지켜보고 평가한다'고 느끼는 경향이 강해진다고 보고, "
             "이를 상상 속 관중이라고 불렀습니다. 조명 효과가 누구에게나 나타나는 착각이라면, "
             "상상 속 관중은 왜 청소년이 유독 타인의 시선에 민감한지를 설명해 줍니다.")
    st.subheader("자기충족적 예언")
    st.write("어떤 기대나 꼬리표가 사람의 행동을 그 방향으로 이끌어, 결국 그 기대가 현실이 되는 현상입니다(머튼, 1948). "
             "'나는 내향형이니까'라는 생각이 발표 기회를 피하게 만들고, 그 결과 정말로 발표에 서툰 사람이 되는 식입니다.")

# 악순환
with cycle:
    st.header("꼬리표와 시선의 악순환")
    st.graphviz_chart("""
digraph {
  rankdir=TB; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#E8EFFC", color="#1F5BD6", fontname="sans-serif", fontsize=12];
  edge [color="#1F5BD6"];
  a [label="타인의 시선을 의식함\\n(상상 속 관중, 조명 효과)"];
  b [label="나를 짧게 설명해 줄\\n꼬리표가 필요해짐"];
  c [label="성격 유형을 믿고 드러냄\\n(바넘 효과로 '딱 맞는다'고 느낌)"];
  d [label="남들이 나를 그 유형으로 본다고 느끼고\\n유형에 맞게 행동함 (자기충족적 예언)"];
  a -> b -> c -> d -> a;
}
""")
    st.write("타인의 시선을 의식할수록 나를 간단히 설명해 줄 꼬리표가 필요해지고, 성격 유형은 그 역할을 합니다. "
             "그런데 꼬리표를 드러내면 남들이 나를 그 유형으로 볼 것이라고 느끼게 되고, 그 기대에 맞춰 행동하면서 "
             "꼬리표는 더 단단해지고 시선 의식도 더 강해집니다. 또 우리는 친구를 볼 때도 같은 꼬리표를 붙여, "
             "그 사람의 다른 모습을 보지 못하게 되기도 합니다.")

# 성찰
with reflect:
    st.header("함께 생각해 볼 질문")
    for q in [
        "체험 앱의 설명이 나와 잘 맞는다고 느꼈다면, 그 이유는 무엇이었을까?",
        "성격 유형 때문에 어떤 일을 피하거나, 반대로 억지로 맞춘 적이 있을까?",
        "친구를 성격 유형으로 판단했다가 생각이 바뀐 경험이 있을까?",
        "남들이 나를 얼마나 주목한다고 생각하는가? 그 생각은 실제와 얼마나 같을까?",
        "꼬리표와 시선의 악순환은 어디에서 끊을 수 있을까?",
    ]:
        st.markdown(f"- {q}")
    st.subheader("탐구의 한계")
    st.write("교내 학생만 참여했고, 같은 사람이 여러 번 참여했을 가능성을 완전히 막지 못했습니다. "
             "또 바넘 효과를 미리 알고 있던 참여자는 일치도를 낮게 주었을 수 있습니다.")
    st.subheader("참고 자료")
    st.markdown("- 「무사히 어른이 될 수 있을까」 1단원, 5단원\n"
                "- Forer, B. R. (1949). The fallacy of personal validation.\n"
                "- Gilovich, T., Medvec, V. H., & Savitsky, K. (2000). The spotlight effect in social judgment.\n"
                "- Elkind, D. (1967). Egocentrism in adolescence.\n"
                "- Merton, R. K. (1948). The self-fulfilling prophecy.")
