
import pandas as pd
import streamlit as st
import altair as alt
from pathlib import Path
import io

# ---------- Paths ----------
BASE_DIR = Path(__file__).parent.resolve()
CSV_ROOT = BASE_DIR / "billionaires_sample.csv"      # 기본 위치(요청 반영)
CSV_DATA = BASE_DIR / "data" / "billionaires_sample.csv"  # 보조 위치

st.set_page_config(page_title="Wealth Rank", page_icon="💹", layout="wide")
st.title("💹 Global Wealth Rank — Line Visualization")
st.caption("샘플/업로드 데이터 기반 데모입니다. 실제 배포 시 신뢰 가능한 최신 데이터로 교체하세요.")

# ---------- Sidebar: Source ----------
st.sidebar.header("데이터 설정")
source = st.sidebar.radio("데이터 소스", ["내장 샘플", "CSV 업로드", "외부 CSV URL"], index=0)
csv_url = st.sidebar.text_input("CSV URL (HTTPS)", "") if source=="외부 CSV URL" else ""

# ---------- Embedded fallback sample ----------
def get_fallback_df():
    rows = [
        ("2018-12-31","Elon Musk",20.0),("2019-12-31","Elon Musk",24.6),("2020-12-31","Elon Musk",167.0),
        ("2021-12-31","Elon Musk",277.0),("2022-12-31","Elon Musk",146.5),("2023-12-31","Elon Musk",251.0),
        ("2024-12-31","Elon Musk",210.0),
        ("2018-12-31","Jeff Bezos",160.0),("2019-12-31","Jeff Bezos",115.0),("2020-12-31","Jeff Bezos",187.0),
        ("2021-12-31","Jeff Bezos",201.0),("2022-12-31","Jeff Bezos",115.0),("2023-12-31","Jeff Bezos",195.0),
        ("2024-12-31","Jeff Bezos",205.0),
        ("2018-12-31","Bernard Arnault",76.0),("2019-12-31","Bernard Arnault",109.0),("2020-12-31","Bernard Arnault",151.0),
        ("2021-12-31","Bernard Arnault",192.0),("2022-12-31","Bernard Arnault",179.0),("2023-12-31","Bernard Arnault",212.0),
        ("2024-12-31","Bernard Arnault",190.0),
        ("2018-12-31","Bill Gates",97.0),("2019-12-31","Bill Gates",110.0),("2020-12-31","Bill Gates",124.0),
        ("2021-12-31","Bill Gates",139.0),("2022-12-31","Bill Gates",104.0),("2023-12-31","Bill Gates",121.0),
        ("2024-12-31","Bill Gates",125.0),
        ("2018-12-31","Mark Zuckerberg",55.0),("2019-12-31","Mark Zuckerberg",82.0),("2020-12-31","Mark Zuckerberg",101.0),
        ("2021-12-31","Mark Zuckerberg",128.0),("2022-12-31","Mark Zuckerberg",44.0),("2023-12-31","Mark Zuckerberg",118.0),
        ("2024-12-31","Mark Zuckerberg",165.0),
        ("2018-12-31","Warren Buffett",84.0),("2019-12-31","Warren Buffett",89.0),("2020-12-31","Warren Buffett",96.0),
        ("2021-12-31","Warren Buffett",118.0),("2022-12-31","Warren Buffett",106.0),("2023-12-31","Warren Buffett",120.0),
        ("2024-12-31","Warren Buffett",133.0),
        ("2018-12-31","Larry Ellison",58.0),("2019-12-31","Larry Ellison",69.0),("2020-12-31","Larry Ellison",90.0),
        ("2021-12-31","Larry Ellison",134.0),("2022-12-31","Larry Ellison",112.0),("2023-12-31","Larry Ellison",135.0),
        ("2024-12-31","Larry Ellison",142.0),
    ]
    df = pd.DataFrame(rows, columns=["date","name","net_worth_usd_billion"])
    df["date"] = pd.to_datetime(df["date"])
    return df

# ---------- Loaders ----------
@st.cache_data(show_spinner=False, ttl=3600)
def load_csv(path_or_url: str) -> pd.DataFrame:
    if path_or_url.startswith("http"):
        df = pd.read_csv(path_or_url)
    else:
        df = pd.read_csv(path_or_url)
    df.columns = [c.lower() for c in df.columns]
    required = {"date","name","net_worth_usd_billion"}
    if not required.issubset(set(df.columns)):
        st.warning(f"CSV에 필요한 컬럼이 없습니다: {required}")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["net_worth_usd_billion"] = pd.to_numeric(df["net_worth_usd_billion"], errors="coerce")
    return df.dropna(subset=["date","name","net_worth_usd_billion"])

# ---------- Resolve Data Source ----------
uploaded_df = None
if source == "CSV 업로드":
    up = st.sidebar.file_uploader("CSV 업로드", type=["csv"])
    if up is not None:
        try:
            uploaded_df = load_csv(io.BytesIO(up.read()))
        except Exception as e:
            st.error(f"업로드 CSV 읽기 실패: {e}")

if uploaded_df is not None:
    df = uploaded_df
elif source == "외부 CSV URL" and csv_url:
    try:
        df = load_csv(csv_url)
    except Exception as e:
        st.error(f"외부 CSV 로드 실패: {e}")
        df = get_fallback_df()
else:
    # Built-in: prefer root CSV, then data/, else fallback
    if CSV_ROOT.exists():
        df = load_csv(str(CSV_ROOT))
    elif CSV_DATA.exists():
        df = load_csv(str(CSV_DATA))
    else:
        st.warning("내장 CSV가 리포지토리에 없어 임베디드 샘플 데이터를 사용합니다.")
        df = get_fallback_df()

# ---------- Sidebar filters ----------
with st.sidebar:
    st.subheader("필터")
    if df.empty:
        st.stop()
    min_date, max_date = df["date"].min(), df["date"].max()
    date_range = st.date_input("기간", [min_date.date(), max_date.date()])
    if isinstance(date_range, (list, tuple)) and len(date_range)==2:
        start_date, end_date = date_range
        df = df[(df["date"]>=pd.to_datetime(start_date)) & (df["date"]<=pd.to_datetime(end_date))]
    names = sorted(df["name"].unique().tolist())
    selected_names = st.multiselect("인물 선택 (미선택 시 상위 Top N 적용)", names, default=names[:5])
    mode = st.radio("표시 모드", ["Rank mode (순위)", "Net worth mode (재산액)"], index=0)
    top_n = st.slider("Top N (날짜별)", min_value=3, max_value=50, value=10, step=1)
    smooth = st.checkbox("3포인트 이동평균(스무딩)", value=False)

if df.empty:
    st.info("데이터가 없습니다. CSV를 확인하세요.")
    st.stop()

# ---------- Compute & Viz ----------
df_sorted = df.sort_values(["date","net_worth_usd_billion"], ascending=[True, False]).copy()
df_sorted["rank"] = df_sorted.groupby("date")["net_worth_usd_billion"].rank(method="first", ascending=False).astype(int)
df_top = df_sorted[df_sorted["rank"] <= top_n].copy()
if selected_names:
    df_top = df_top[df_top["name"].isin(selected_names)]

if smooth:
    df_top = df_top.sort_values(["name","date"])
    df_top["net_worth_usd_billion_smooth"] = (
        df_top.groupby("name")["net_worth_usd_billion"]
        .transform(lambda s: s.rolling(window=3, min_periods=1, center=True).mean())
    )
else:
    df_top["net_worth_usd_billion_smooth"] = df_top["net_worth_usd_billion"]

left, right = st.columns([3,2], vertical_alignment="top")

with left:
    if mode.startswith("Rank"):
        y_field = alt.Y("rank:Q", sort="ascending", title="Rank (1=최고순위)", scale=alt.Scale(reverse=True))
        tooltip = [
            alt.Tooltip("date:T", title="Date"),
            alt.Tooltip("name:N", title="Name"),
            alt.Tooltip("rank:Q", title="Rank"),
            alt.Tooltip("net_worth_usd_billion:Q", title="Net Worth (B$)", format=",.1f"),
        ]
        title = f"세계 부호 순위 추이 (Top {top_n})"
    else:
        y_field = alt.Y("net_worth_usd_billion_smooth:Q", title="Net Worth (Billion USD)")
        tooltip = [
            alt.Tooltip("date:T", title="Date"),
            alt.Tooltip("name:N", title="Name"),
            alt.Tooltip("net_worth_usd_billion:Q", title="Net Worth (B$)", format=",.1f"),
        ]
        title = f"세계 부호 재산액 추이 (Top {top_n})"

    chart = (
        alt.Chart(df_top)
        .mark_line(point=True, interpolate="monotone")
        .encode(
            x=alt.X("date:T", title="Date"),
            y=y_field,
            color=alt.Color("name:N", title="Name", legend=alt.Legend(columns=2)),
            tooltip=tooltip,
        )
        .properties(height=500, title=title)
        .interactive(bind_y=False)
    )
    st.altair_chart(chart, use_container_width=True)

with right:
    st.subheader("스냅샷 (마지막 날짜 기준)")
    latest_date = df_top["date"].max()
    snapshot = (
        df_top[df_top["date"]==latest_date]
        .sort_values("rank")[["rank","name","net_worth_usd_billion"]]
        .reset_index(drop=True)
    )
    st.dataframe(snapshot, use_container_width=True, height=420)

st.divider()
with st.expander("ℹ️ 데이터 가이드"):
    st.markdown("""
    - 날짜별 **Top N 부호의 순위/재산액 추이**를 선 그래프로 시각화합니다.
    - CSV 컬럼은 `date, name, net_worth_usd_billion` 이 필수입니다.
    - 수치는 억 달러(Billion USD) 단위로 가정했습니다.
    - 내장 CSV 기본 위치는 **리포지토리 루트(`billionaires_sample.csv`)** 입니다.
    - 루트에 없으면 `data/billionaires_sample.csv`를 찾고, 둘 다 없으면 내장 샘플을 사용합니다.
    - 업로드 또는 외부 URL로 데이터 교체가 가능합니다.
    """)
