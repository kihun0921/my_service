import os
import random

import pandas as pd
import requests
import streamlit as st

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
BACKEND_ERROR_MSG = "백엔드 서버(8000번)에 연결할 수 없습니다. BE 터미널이 켜져 있는지 확인하세요."

st.set_page_config(page_title="우리 지역 체크인", page_icon="📍", layout="wide")
st.title("📍 우리 지역 체크인")

try:
    locations = requests.get(f"{BACKEND_URL}/locations", timeout=5).json()
except requests.exceptions.RequestException:
    st.error(BACKEND_ERROR_MSG)
    st.stop()

with st.sidebar:
    st.header("검색 조건")
    filter_region = st.selectbox("지역", ["전체"] + list(locations.keys()))
    filter_min_score = st.slider("최소 만족도", 1, 5, 1)
    filter_keyword = st.text_input("메모 검색")

tab_write, tab_mine, tab_overview = st.tabs(["기록 남기기", "내 기록", "전체 현황"])

with tab_write:
    st.caption("이름·지역·만족도·메모를 입력해 방문 기록을 저장합니다.")

    with st.form("record_form"):
        record_name = st.text_input("이름")
        record_city = st.selectbox("지역", list(locations.keys()))
        record_satisfaction = st.slider("만족도", 1, 5, 3)
        record_memo = st.text_input("한 줄 메모")
        submitted = st.form_submit_button("기록 저장")

    if submitted:
        if not record_name:
            st.warning("이름을 입력해주세요")
        else:
            try:
                response = requests.post(
                    f"{BACKEND_URL}/records",
                    json={
                        "user_name": record_name,
                        "region": record_city,
                        "score": record_satisfaction,
                        "memo": record_memo,
                    },
                    timeout=5,
                )
            except requests.exceptions.RequestException:
                st.error(BACKEND_ERROR_MSG)
            else:
                if response.status_code == 201:
                    st.success(f"저장 완료! (id: {response.json()['id']})")
                else:
                    st.error(response.json().get("detail"))

with tab_mine:
    st.caption("이름으로 내가 남긴 기록만 조회하고, 필요하면 삭제할 수 있습니다.")

    lookup_name = st.text_input("조회할 이름")
    if st.button("내 기록 보기"):
        if not lookup_name:
            st.warning("이름을 입력해주세요")
        else:
            try:
                lookup_response = requests.get(f"{BACKEND_URL}/records/user/{lookup_name}", timeout=5)
            except requests.exceptions.RequestException:
                st.error(BACKEND_ERROR_MSG)
            else:
                st.session_state["lookup_data"] = lookup_response.json()

    lookup_data = st.session_state.get("lookup_data")
    if lookup_data:
        if lookup_data["count"] == 0:
            st.info(f"'{lookup_data['user_name']}' 이름으로 남긴 기록이 없습니다.")
        else:
            metric_col1, metric_col2 = st.columns(2)
            with metric_col1:
                st.metric("내 기록 수", lookup_data["count"])
            with metric_col2:
                st.metric("평균 만족도", lookup_data["avg_score"])
            st.dataframe(pd.DataFrame(lookup_data["records"]))

            delete_options = {
                f"{r['id']} · {r['region']} · {r['score']} · {r['memo']}": r["id"]
                for r in lookup_data["records"]
            }
            selected_label = st.selectbox("삭제할 기록 선택", list(delete_options.keys()))
            if st.button("선택한 기록 삭제"):
                delete_id = delete_options[selected_label]
                try:
                    delete_response = requests.delete(f"{BACKEND_URL}/records/{delete_id}", timeout=5)
                except requests.exceptions.RequestException:
                    st.error(BACKEND_ERROR_MSG)
                else:
                    if delete_response.status_code == 200:
                        st.success("삭제했습니다")
                        refreshed = requests.get(
                            f"{BACKEND_URL}/records/user/{lookup_data['user_name']}", timeout=5
                        )
                        st.session_state["lookup_data"] = refreshed.json()
                        st.rerun()
                    else:
                        st.error(delete_response.json().get("detail"))

with tab_overview:
    st.caption("전체 통계와 검색 필터가 적용된 기록을 확인하고 CSV로 내려받을 수 있습니다.")

    st.subheader("전체 현황")
    try:
        stats_response = requests.get(f"{BACKEND_URL}/stats", timeout=5)
    except requests.exceptions.RequestException:
        st.error(BACKEND_ERROR_MSG)
    else:
        stats = stats_response.json()
        stat_col1, stat_col2, stat_col3 = st.columns(3)
        with stat_col1:
            st.metric("총 기록 수", stats["total"])
        with stat_col2:
            st.metric("참여자 수", stats["user_count"])
        with stat_col3:
            st.metric("전체 평균 만족도", stats["overall_avg"])

        if stats["by_region"]:
            region_df = pd.DataFrame(stats["by_region"]).set_index("region")
            st.bar_chart(region_df["avg_score"])

    st.subheader("전체 기록")
    filter_params = {}
    if filter_region != "전체":
        filter_params["region"] = filter_region
    if filter_min_score > 1:
        filter_params["min_score"] = filter_min_score
    if filter_keyword:
        filter_params["keyword"] = filter_keyword

    try:
        records_response = requests.get(f"{BACKEND_URL}/records", params=filter_params, timeout=5)
    except requests.exceptions.RequestException:
        st.error(BACKEND_ERROR_MSG)
    else:
        records_data = records_response.json()
        with st.sidebar:
            st.markdown(f"조건에 맞는 기록: {records_data['count']}건")
        if records_data["count"] == 0:
            st.warning("조건에 맞는 기록이 없습니다. 조건을 완화해보세요.")
        else:
            st.dataframe(pd.DataFrame(records_data["records"]))

            try:
                csv_response = requests.get(
                    f"{BACKEND_URL}/records/export.csv", params=filter_params, timeout=5
                )
            except requests.exceptions.RequestException:
                st.error(BACKEND_ERROR_MSG)
            else:
                st.download_button(
                    "CSV로 내려받기",
                    data=csv_response.content,
                    file_name="records.csv",
                    mime="text/csv",
                )

    st.caption(
        "실습 시작 코드에 있던 데모 지도입니다. 저장된 기록과는 무관하게 랜덤 좌표를 표시합니다."
    )

    city = st.selectbox("지역 선택", list(locations.keys()))
    n_points = st.slider("랜덤 포인트 개수", 10, 200, 50)

    center = locations[city]

    random.seed()
    df = pd.DataFrame(
        {
            "lat": [center["lat"] + random.uniform(-0.02, 0.02) for _ in range(n_points)],
            "lon": [center["lon"] + random.uniform(-0.02, 0.02) for _ in range(n_points)],
            "value": [random.randint(1, 100) for _ in range(n_points)],
        }
    )

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader(f"{city} 지도")
        st.map(df, latitude="lat", longitude="lon", size="value")

    with col2:
        st.subheader("값 분포")
        st.bar_chart(df["value"])

    st.subheader("원본 데이터")
    st.dataframe(df)
