import streamlit as st
import pandas as pd
import plotly.express as px

# 통화(₩) 및 기호(%, ,) 제거 후 숫자로 변환하는 전처리 함수
def clean_num(x):
    if pd.isna(x): return 0
    if isinstance(x, str):
        x = x.replace('₩', '').replace('$', '').replace(',', '').replace('%', '').strip()
    try:
        return float(x)
    except:
        return 0

# 페이지 설정
st.set_page_config(page_title="주식 보유현황 대시보드", layout="wide")
st.title("📈 실시간 투자 포트폴리오 대시보드")
st.divider()

# 데이터 불러오기 및 전처리
@st.cache_data(ttl=600) # 10분 주기 새로고침
def get_data():
    # 시트를 CSV 형태로 바로 읽어오는 URL
    url = "https://docs.google.com/spreadsheets/d/1RIz1z4MPTWha-ly-HNoLxewMwF22QroHlSTcnUm-kfE/export?format=csv&gid=1713288398"
    
    # 1. 국장/미장/현금 (H118:K121)
    # H=7, I=8, J=9, K=10 (인덱스 기준)
    df_market = pd.read_csv(url, skiprows=117, nrows=3, usecols=[7, 8, 9, 10], names=['구분', '비율', '매입가', '현재가'], header=0)
    df_market['현재가'] = df_market['현재가'].apply(clean_num)
    
    # 2. 투자 유형별 비중 (O117:R124, Q열 제외)
    # O=14, P=15, R=17 (Q열 제외)
    df_type = pd.read_csv(url, skiprows=116, nrows=7, usecols=[14, 15, 17], names=['분류', '비율', '현재가'], header=0)
    df_type.dropna(subset=['분류'], inplace=True) # 빈칸 제거
    df_type['현재가'] = df_type['현재가'].apply(clean_num)
    
    # ---------------------------------------------------------
    # 3. 계좌별 투자 비율 (H124:M146)
    # H=7(계좌명), M=12(현재가). 124행을 건너뛰고 126행부터 읽기
    df_acc_raw = pd.read_csv(url, skiprows=125, nrows=22, usecols=[7, 12], names=['계좌명', '현재가'], header=None)

    # 🌟 핵심 해결 1: 병합된 셀 때문에 생긴 빈칸을 '위의 계좌명'으로 채워줌
    df_acc_raw['계좌명'] = df_acc_raw['계좌명'].ffill()
    
    # 혹시 모를 완전한 빈 행 삭제
    df_acc_raw.dropna(subset=['계좌명'], inplace=True)
    
    # 숫자 데이터 전처리
    df_acc_raw['현재가'] = df_acc_raw['현재가'].apply(clean_num)
    
    # 🌟 핵심 해결 2: 같은 계좌명(국장+미장)끼리 현재가를 더함
    df_acc = df_acc_raw.groupby('계좌명')['현재가'].sum().reset_index()
    
    # 합계가 0인 계좌는 그래프에서 제외
    df_acc = df_acc[df_acc['현재가'] > 0]
    # ---------------------------------------------------------
    
    # 4. 월별 변화 (W120:Z 끝까지)
    # W=22(월), X=23(구분), Y=24(매입가), Z=25(현재가)
    df_monthly = pd.read_csv(url, skiprows=120, usecols=[22, 23, 24, 25], names=['월', '구분', '매입가', '현재가'], header=None)
    # 병합 셀 때문에 비어있는 날짜 데이터를 앞의 값으로 채움 (Forward Fill)
    df_monthly['월'] = df_monthly['월'].ffill()
    df_monthly['현재가'] = df_monthly['현재가'].apply(clean_num)
    # '총' 자산 추이 행만 추출
    df_monthly_total = df_monthly[df_monthly['구분'] == '총'].copy()
    
    return df_market, df_type, df_acc, df_monthly_total

# 데이터 로드
df_market, df_type, df_acc, df_monthly_total = get_data()

# --- 레이아웃 및 그래프 렌더링 ---
col1, col2, col3 = st.columns(3)

# (1) 전체 투자 비율 파이 차트
with col1:
    st.subheader("📍 시장별 비중 (국장/미장/현금)")
    fig1 = px.pie(df_market, values='현재가', names='구분', hole=0.4)
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("💡 투자 유형별 분포")
    fig2 = px.pie(df_type, values='현재가', names='분류')
    fig2.update_traces(textposition='inside', textinfo='percent+label')
    st.plotly_chart(fig2, use_container_width=True)

with col3:
    st.subheader("🏦 계좌별 자산 규모")
    fig3 = px.pie(df_acc, values='현재가', names='계좌명', hole=0.4)
    st.plotly_chart(fig3, use_container_width=True)

st.divider()

# (2) 월별 총자산 변화 그래프
st.subheader("📅 월별 총 자산 변화 추이")
# 마커가 포함된 선 그래프 시각화
fig_line = px.line(df_monthly_total, x='월', y='현재가', markers=True, text='현재가')
fig_line.update_traces(textposition="top center")
fig_line.update_layout(yaxis_title="총 자산 (원)", xaxis_title="진행 월")
st.plotly_chart(fig_line, use_container_width=True)