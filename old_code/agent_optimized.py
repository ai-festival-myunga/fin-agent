import os
import re
from datetime import datetime, timedelta
from typing import TypedDict, Literal, Optional, List, Tuple

import pandas as pd
import pandas_ta as ta
import yfinance as yf
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_naver import ChatClovaX
from langgraph.graph import StateGraph, END
from langgraph.graph.state import CompiledStateGraph
from pykrx import stock

# --------------------------------------------------------------------------
# 상수 (Constants)
# --------------------------------------------------------------------------

# 자주 사용되는 회사명과 티커를 매핑합니다.
COMPANY_TICKER_MAP = {
    "삼성전자": "005930.KS", "삼전": "005930.KS",
    "sk하이닉스": "000660.KS", "하이닉스": "000660.KS",
    "현대차": "005380.KS", "현차": "005380.KS", "현대자동차": "005380.KS",
    "기아": "000270.KS",
    "네이버": "035420.KS",
    "카카오": "035720.KS",
    "lg화학": "051910.KS",
    "삼성sdi": "006400.KS", "삼성에스디아이": "006400.KS",
}

# --------------------------------------------------------------------------
# 상태 정의 (State Definition)
# --------------------------------------------------------------------------

class AgentState(TypedDict):
    """에이전트의 상태를 관리하는 객체입니다."""
    # 입력
    user_query: str

    # 의도 분석 결과
    intent: str
    company_name: str
    ticker: str
    date: str
    market: str  # "ALL", "KOSPI", "KOSDAQ"
    price_type: str  # "open", "high", "low", "close", "volume", "change_rate", "all"

    # 도구 실행에 필요한 파라미터
    threshold_percent: Optional[float]
    rsi_threshold: Optional[float]
    rsi_condition: Optional[str]  # "overbought", "oversold"

    # 데이터 조회 결과
    stock_data: Optional[dict]  # 상세 주식 정보 (OHLCV + 등락률)
    top_stocks: Optional[List[str]]
    volume_change_stocks: Optional[List[str]]
    filtered_stocks: Optional[List[str]]
    error_message: Optional[str]

    # 최종 응답
    final_answer: str

    # 메타데이터
    step: str
    success: bool

# --------------------------------------------------------------------------
# LLM 설정 (LLM Configuration)
# --------------------------------------------------------------------------

def get_clova_llm():
    """CLOVA X LLM 인스턴스를 생성합니다."""
    return ChatClovaX(
        api_key=os.getenv('CLOVA_API_KEY'),
        model="HCX-003",
        temperature=0.1,
        max_tokens=1000,
        top_p=0.8
    )

# --------------------------------------------------------------------------
# 헬퍼 함수 (Helper Functions)
# --------------------------------------------------------------------------

def format_weekend_response(date: str, data_type: str = "데이터") -> Optional[str]:
    """주어진 날짜가 주말일 경우, 주말임을 알리는 메시지를 반환합니다."""
    try:
        weekday = pd.to_datetime(date).weekday()
        if weekday == 5:
            return f"토요일 ({data_type} 없음)"
        elif weekday == 6:
            return f"일요일 ({data_type} 없음)"
    except (ValueError, TypeError):
        return None
    return None

def get_n_business_days_ago(n: int, from_date: datetime = None) -> datetime:
    """주어진 날짜로부터 n 영업일 전의 날짜를 계산합니다. (주말 및 공휴일 제외)"""
    if from_date is None:
        from_date = datetime.now()
    
    holidays = set()
    for year in range(from_date.year - 1, from_date.year + 1):
        try:
            holidays.update(stock.get_market_holidays(year=year))
        except Exception:
            pass
    
    holidays = set(pd.to_datetime(list(holidays)).date)
    
    days_counted = 0
    current_date = from_date
    while days_counted < n:
        current_date -= timedelta(days=1)
        if current_date.weekday() >= 5 or current_date.date() in holidays:
            continue
        days_counted += 1
    return current_date

def find_closest_trading_day(target_date: datetime, market: str) -> Tuple[Optional[pd.DataFrame], Optional[datetime]]:
    """주어진 날짜로부터 가장 가까운 과거의 영업일을 찾아 해당일의 전체 시장 데이터를 반환합니다."""
    for i in range(10):  # 최대 10일 전까지 탐색
        date_str = target_date.strftime('%Y%m%d')
        try:
            # pykrx는 주말/휴장일에 대해 자동으로 빈 DataFrame을 반환하거나 에러를 발생시킵니다.
            df = stock.get_market_ohlcv_by_ticker(date_str, market=market)
            if not df.empty:
                return df, target_date
        except Exception:
            pass
        target_date -= timedelta(days=1)
    return None, None

# --------------------------------------------------------------------------
# 도구 함수 (Tool Functions)
# --------------------------------------------------------------------------

def calculate_date_with_llm(user_query: str) -> str:
    """사용자 질문에서 날짜 표현을 찾아 'YYYY-MM-DD' 형식으로 변환합니다."""
    today = datetime.now()
    today_iso = today.strftime('%Y-%m-%d')

    # "N일 전"과 같은 간단한 표현은 정규식으로 빠르게 처리합니다.
    n_days_ago_match = re.search(r'(\d+)일[\s]*전', user_query)
    if n_days_ago_match:
        n = int(n_days_ago_match.group(1))
        return get_n_business_days_ago(n, today).strftime('%Y-%m-%d')

    # 더 복잡한 자연어 날짜는 LLM을 사용하여 처리합니다.
    prompt = f"""오늘 날짜는 {today_iso}입니다.\n사용자 질문에서 날짜와 관련된 모든 표현을 찾아서 'YYYY-MM-DD' 형식으로 변환해주세요.\n\n- "어제" -> {get_n_business_days_ago(1, today).strftime('%Y-%m-%d')}\n- "오늘" -> {today_iso}\n- "작년", "재작년"과 같은 상대적인 연도 표현도 처리해주세요.\n\n사용자 질문: "{user_query}"\n\n오직 계산된 날짜('YYYY-MM-DD')만 응답하고, 날짜 표현이 없으면 "없음"이라고 응답해주세요. 다른 설명은 절대 추가하지 마세요."""
    try:
        llm = get_clova_llm()
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        
        match = re.search(r'(\d{4}-\d{2}-\d{2})', content)
        return match.group(1) if match else "없음"
    except Exception:
        return "없음"

def get_stock_ohlcv_data(ticker: str, date: str) -> Optional[dict]:
    """
    특정 종목의 OHLCV, 거래량, 등락률 정보를 조회합니다.
    pykrx를 우선 사용하며, 실패 시 yfinance로 대체합니다.
    비영업일의 경우 가장 가까운 과거 영업일의 데이터를 사용합니다.
    """
    try:  # 1순위: pykrx (국내 주식에 정확)
        ticker_num = ticker.split('.')[0]
        market = "KOSPI" if ticker.endswith('.KS') else "KOSDAQ"
        target_date = pd.to_datetime(date)

        df, adjusted_date = find_closest_trading_day(target_date, market)
        if df is None or ticker_num not in df.index:
            raise ValueError("pykrx에서 데이터를 찾을 수 없습니다.")
        
        current_data = df.loc[ticker_num]

        prev_df, _ = find_closest_trading_day(adjusted_date - timedelta(days=1), market)
        prev_close = prev_df.loc[ticker_num, '종가'] if prev_df is not None and ticker_num in prev_df.index else None

        change_rate = ((current_data['종가'] - prev_close) / prev_close) * 100 if prev_close and prev_close > 0 else 0.0

        return {
            'ticker': ticker, 'date': adjusted_date.strftime('%Y-%m-%d'),
            'company_name': stock.get_market_ticker_name(ticker_num),
            'open': float(current_data['시가']), 'high': float(current_data['고가']),
            'low': float(current_data['저가']), 'close': float(current_data['종가']),
            'volume': int(current_data['거래량']), 'change_rate': change_rate,
        }
    except Exception:
        try:  # 2순위: yfinance (해외 주식 및 대체 조회)
            stock_yf = yf.Ticker(ticker)
            hist = stock_yf.history(start=date, end=(pd.to_datetime(date) + timedelta(days=3)).strftime('%Y-%m-%d'))
            if hist.empty:
                hist = stock_yf.history(end=date, period="5d")
            
            if not hist.empty:
                row = hist.iloc[-1] if pd.to_datetime(date).date() < datetime.now().date() else hist.iloc[0]
                
                change_rate = 0.0
                if len(hist) > 1:
                    row_idx = hist.index.get_loc(row.name)
                    if row_idx > 0:
                        prev_close = hist['Close'].iloc[row_idx - 1]
                        if prev_close > 0:
                            change_rate = ((row['Close'] - prev_close) / prev_close) * 100
                
                return {
                    'ticker': ticker, 'date': row.name.strftime('%Y-%m-%d'),
                    'company_name': ticker, 'open': float(row['Open']),
                    'high': float(row['High']), 'low': float(row['Low']),
                    'close': float(row['Close']), 'volume': int(row['Volume']),
                    'change_rate': change_rate,
                }
        except Exception:
            return None
    return None

def get_top_volume_stocks(date: str, market: str = "ALL", top_n: int = 10) -> Tuple[Optional[List[str]], Optional[str]]:
    """거래량 상위 N개 종목을 조회합니다."""
    try:
        target_date = pd.to_datetime(date)
        if target_date > pd.Timestamp.now():
            return None, f"{date}는 미래 날짜입니다."

        all_data = pd.DataFrame()
        if market == "ALL":
            kospi_df, _ = find_closest_trading_day(target_date, "KOSPI")
            kosdaq_df, _ = find_closest_trading_day(target_date, "KOSDAQ")
            all_data = pd.concat([df for df in [kospi_df, kosdaq_df] if df is not None])
        else:
            all_data, _ = find_closest_trading_day(target_date, market)
        
        if all_data is None or all_data.empty:
            return None, f"{date} 또는 그 근처에 거래 기록이 없습니다."

        top_stocks = all_data.sort_values('거래량', ascending=False).head(top_n)
        
        stock_names = []
        for ticker, row in top_stocks.iterrows():
            name = stock.get_market_ticker_name(ticker)
            volume = row['거래량']
            volume_str = f"{volume/1e8:.1f}억주" if volume >= 1e8 else f"{volume/1e4:.1f}만주" if volume >= 1e4 else f"{volume:,}주"
            stock_names.append(f"{name} ({volume_str})")
            
        return stock_names, None
    except Exception as e:
        return None, f"거래량 상위 종목 조회 중 오류 발생: {e}"

def get_volume_change_stocks(date: str, threshold_percent: float, market: str = "ALL") -> Tuple[Optional[List[str]], Optional[str]]:
    """전일 대비 거래량이 특정 비율 이상 증가한 종목을 찾습니다."""
    try:
        target_date = pd.to_datetime(date)
        
        current_df, adjusted_date = find_closest_trading_day(target_date, market)
        if current_df is None: return None, f"{date}의 데이터가 없습니다."

        prev_df, _ = find_closest_trading_day(adjusted_date - timedelta(days=1), market)
        if prev_df is None: return None, "전일 데이터가 없습니다."

        merged = pd.merge(
            current_df[['거래량']].add_suffix('_cur'),
            prev_df[['거래량']].add_suffix('_prev'),
            left_index=True, right_index=True, how='inner'
        )
        
        merged = merged[merged['거래량_prev'] > 0]
        merged['change_pct'] = ((merged['거래량_cur'] - merged['거래량_prev']) / merged['거래량_prev']) * 100
        
        filtered = merged[merged['change_pct'] >= threshold_percent].sort_values('change_pct', ascending=False)

        result_list = []
        for ticker, row in filtered.head(20).iterrows():
            name = stock.get_market_ticker_name(ticker)
            volume = row['거래량_cur']
            volume_str = f"{volume/1e8:.1f}억주" if volume >= 1e8 else f"{volume/1e4:.1f}만주" if volume >= 1e4 else f"{volume:,}주"
            result_list.append(f"{name} ({volume_str}, +{row['change_pct']:.1f}%)")

        if not result_list:
            return None, f"거래량이 {threshold_percent}% 이상 증가한 종목이 없습니다."
            
        return result_list, None
    except Exception as e:
        return None, f"거래량 변화 분석 중 오류 발생: {e}"

def get_rsi_stocks(date: str, threshold: float, condition: str, market: str = "ALL") -> Tuple[Optional[List[str]], Optional[str]]:
    """RSI 조건을 만족하는 종목을 조회합니다. pykrx API 제약으로 인해 개별 티커 조회를 반복하므로 다소 시간이 소요될 수 있습니다."""
    try:
        end_date = pd.to_datetime(date)
        start_date = end_date - timedelta(days=40) # RSI 계산을 위해 넉넉하게 40일치 데이터를 조회합니다.

        # 1. 분석할 시장의 모든 티커 목록을 가져옵니다.
        if market == "ALL":
            tickers = stock.get_market_ticker_list(end_date.strftime('%Y%m%d'), market="KOSPI")
            tickers.extend(stock.get_market_ticker_list(end_date.strftime('%Y%m%d'), market="KOSDAQ"))
        else:
            tickers = stock.get_market_ticker_list(end_date.strftime('%Y%m%d'), market=market)

        # 성능을 위해 분석 대상을 500개 종목으로 제한합니다. (실제로는 시가총액 순 등으로 정렬하는 것이 이상적)
        tickers_to_process = tickers[:500]
        
        all_price_data = []
        # 2. 각 티커에 대해 기간별 OHLCV 데이터를 조회합니다.
        for ticker in tickers_to_process:
            try:
                df = stock.get_market_ohlcv_by_date(
                    fromdate=start_date.strftime('%Y%m%d'),
                    todate=end_date.strftime('%Y%m%d'),
                    ticker=ticker
                )
                df['ticker'] = ticker  # 나중에 그룹화를 위해 티커 컬럼 추가
                all_price_data.append(df)
            except Exception:
                # 특정 티커 조회 실패 시 건너뜁니다.
                continue
        
        if not all_price_data:
            return None, "RSI 계산을 위한 과거 데이터를 가져올 수 없습니다."

        df_prices = pd.concat(all_price_data)
        df_prices.reset_index(inplace=True) # 날짜 인덱스를 컬럼으로 변환

        # 3. pandas_ta와 groupby를 사용하여 모든 종목의 RSI를 한 번에 계산합니다.
        rsi_series = df_prices.groupby('ticker')['종가'].apply(lambda x: ta.rsi(x, length=14) if len(x) >= 14 else None)
        last_rsi = rsi_series.dropna().groupby('ticker').last()

        # 4. 조건에 맞는 종목을 필터링합니다.
        if condition == "overbought":
            filtered = last_rsi[last_rsi >= threshold].sort_values(ascending=False)
        else:  # oversold
            filtered = last_rsi[last_rsi <= threshold].sort_values(ascending=True)

        result_stocks = [f"{stock.get_market_ticker_name(ticker)}(RSI:{val:.1f})" for ticker, val in filtered.head(15).items()]

        if not result_stocks:
            return [], f"RSI {condition} 조건(임계값: {threshold})을 만족하는 종목이 없습니다."

        return result_stocks, None
    except Exception as e:
        return None, f"RSI 분석 중 오류 발생: {e}" 

# --------------------------------------------------------------------------
# LangGraph 노드 (LangGraph Nodes)
# --------------------------------------------------------------------------

def analyze_intent_node(state: AgentState) -> AgentState:
    """사용자 질문을 분석하여 의도와 주요 정보(엔티티)를 추출합니다."""
    query_lower = state["user_query"].lower()
    
    date = calculate_date_with_llm(query_lower)
    if date == "없음":
        date = datetime.now().strftime('%Y-%m-%d')

    market = "KOSPI" if "코스피" in query_lower or "kospi" in query_lower else \
             "KOSDAQ" if "코스닥" in query_lower or "kosdaq" in query_lower else "ALL"

    # 의도 분석 순서: RSI > 거래량 변화 > 거래량 상위 > 개별 종목 조회
    rsi_match = re.search(r'rsi.*?(\d+)', query_lower)
    if rsi_match:
        return {**state, "intent": "get_rsi_stocks", "date": date, "market": market,
                "rsi_threshold": float(rsi_match.group(1)),
                "rsi_condition": "overbought" if "과매수" in query_lower else "oversold",
                "step": "intent_analyzed"}

    vol_change_match = re.search(r'거래량.*?(\d+(?:\.\d+)?)% 이상', query_lower)
    if vol_change_match:
        return {**state, "intent": "get_volume_change_stocks", "date": date, "market": market,
                "threshold_percent": float(vol_change_match.group(1)),
                "step": "intent_analyzed"}

    if any(k in query_lower for k in ["거래량 상위", "거래량 탑", "거래량 top"]):
        return {**state, "intent": "get_top_volume_stocks", "date": date, "market": market, "step": "intent_analyzed"}

    for name, ticker in COMPANY_TICKER_MAP.items():
        if name in query_lower:
            price_type = "open" if "시가" in query_lower else \
                         "high" if "고가" in query_lower else \
                         "low" if "저가" in query_lower else \
                         "volume" if "거래량" in query_lower else \
                         "change_rate" if "등락률" in query_lower else "close"
            
            return {**state, "intent": "get_stock_ohlcv", "company_name": name, "ticker": ticker,
                    "date": date, "price_type": price_type, "market": market, "step": "intent_analyzed"}

    return {**state, "intent": "general_question", "step": "intent_analyzed"}

def get_stock_ohlcv_node(state: AgentState) -> AgentState:
    """상세 주식 정보(OHLCV)를 조회하는 노드입니다."""
    data = get_stock_ohlcv_data(state["ticker"], state["date"])
    if data:
        return {**state, "stock_data": data, "success": True, "step": "data_retrieved"}
    return {**state, "error_message": "주가 정보 조회에 실패했습니다.", "success": False, "step": "data_failed"}

def get_top_volume_node(state: AgentState) -> AgentState:
    """거래량 상위 종목을 조회하는 노드입니다."""
    stocks, error = get_top_volume_stocks(state["date"], state["market"])
    if stocks is not None:
        return {**state, "top_stocks": stocks, "success": True, "step": "data_retrieved"}
    return {**state, "error_message": error, "success": False, "step": "data_failed"}

def get_volume_change_node(state: AgentState) -> AgentState:
    """거래량 급증 종목을 조회하는 노드입니다."""
    stocks, error = get_volume_change_stocks(state["date"], state["threshold_percent"], state["market"])
    if stocks is not None:
        return {**state, "volume_change_stocks": stocks, "success": True, "step": "data_retrieved"}
    return {**state, "error_message": error, "success": False, "step": "data_failed"}

def get_rsi_stocks_node(state: AgentState) -> AgentState:
    """RSI 조건 만족 종목을 조회하는 노드입니다."""
    stocks, error = get_rsi_stocks(state["date"], state["rsi_threshold"], state["rsi_condition"], state["market"])
    if stocks is not None:
        # 빈 리스트도 성공으로 간주 (결과가 없는 경우)
        return {**state, "filtered_stocks": stocks, "error_message": error, "success": True, "step": "data_retrieved"}
    return {**state, "error_message": error, "success": False, "step": "data_failed"}

def generate_response_node(state: AgentState) -> AgentState:
    """최종 사용자 응답을 생성하는 노드입니다."""
    if not state.get("success", False):
        return {**state, "final_answer": state.get("error_message", "요청 처리에 실패했습니다."), "step": "response_generated"}

    intent = state["intent"]
    final_answer = "지원하지 않는 질문입니다."

    # 데이터 조회 날짜 기준으로 주말/휴일 확인
    date_to_check = state.get("date")
    if state.get("stock_data"): date_to_check = state["stock_data"]["date"]
    
    weekend_response = format_weekend_response(date_to_check)
    if weekend_response:
        return {**state, "final_answer": weekend_response, "step": "response_generated"}

    if intent == "get_stock_ohlcv":
        data = state["stock_data"]
        ptype = state["price_type"]
        answers = {
            "open": f"{data['open']:,.0f}원", "high": f"{data['high']:,.0f}원",
            "low": f"{data['low']:,.0f}원", "close": f"{data['close']:,.0f}원",
            "volume": f"{data['volume']:,}주", "change_rate": f"{data['change_rate']:+.2f}%",
            "all": f"시가: {data['open']:,.0f}원, 종가: {data['close']:,.0f}원, 거래량: {data['volume']:,}주"
        }
        final_answer = answers.get(ptype, f"{data['close']:,.0f}원")

    elif intent == "get_top_volume_stocks":
        final_answer = ', '.join(state["top_stocks"][:5]) if state["top_stocks"] else "거래량 상위 종목이 없습니다."

    elif intent == "get_volume_change_stocks":
        final_answer = ', '.join(state["volume_change_stocks"][:5]) if state["volume_change_stocks"] else "조건에 맞는 종목이 없습니다."

    elif intent == "get_rsi_stocks":
        final_answer = ', '.join(state["filtered_stocks"][:5]) if state["filtered_stocks"] else state.get("error_message", "조건을 만족하는 종목이 없습니다.")
    
    return {**state, "final_answer": final_answer, "step": "response_generated"}

# --------------------------------------------------------------------------
# 그래프 구성 및 실행 (Graph Definition and Execution)
# --------------------------------------------------------------------------

def route_after_intent(state: AgentState) -> Literal:
    """의도 분석 후, 적절한 도구 노드로 분기합니다."""
    intent_map = {
        "get_stock_ohlcv": "get_stock_ohlcv",
        "get_top_volume_stocks": "get_top_volume",
        "get_volume_change_stocks": "get_volume_change",
        "get_rsi_stocks": "get_rsi_stocks",
    }
    return intent_map.get(state["intent"], "generate_response")

def create_stock_agent() -> CompiledStateGraph:
    """주식 조회 에이전트 워크플로우를 생성하고 컴파일합니다."""
    workflow = StateGraph(AgentState)
    
    workflow.add_node("analyze_intent", analyze_intent_node)
    workflow.add_node("get_stock_ohlcv", get_stock_ohlcv_node)
    workflow.add_node("get_top_volume", get_top_volume_node)
    workflow.add_node("get_volume_change", get_volume_change_node)
    workflow.add_node("get_rsi_stocks", get_rsi_stocks_node)
    workflow.add_node("generate_response", generate_response_node)
    
    workflow.set_entry_point("analyze_intent")
    workflow.add_conditional_edges("analyze_intent", route_after_intent, {
        "get_stock_ohlcv": "get_stock_ohlcv",
        "get_top_volume": "get_top_volume",
        "get_volume_change": "get_volume_change",
        "get_rsi_stocks": "get_rsi_stocks",
        "generate_response": "generate_response"
    })
    
    # 각 도구 노드는 응답 생성 노드로 연결됩니다.
    for node_name in ["get_stock_ohlcv", "get_top_volume", "get_volume_change", "get_rsi_stocks"]:
        workflow.add_edge(node_name, "generate_response")
    workflow.add_edge("generate_response", END)
    
    return workflow.compile()

def run_stock_agent(user_query: str) -> str:
    """에이전트를 실행하여 사용자 질문에 대한 답변을 반환합니다."""
    initial_state = AgentState(
        user_query=user_query, intent="", company_name="", ticker="", date="",
        market="ALL", price_type="all", threshold_percent=None, rsi_threshold=None,
        rsi_condition=None, stock_data=None, top_stocks=None,
        volume_change_stocks=None, filtered_stocks=None, error_message=None,
        final_answer="", step="initialized", success=False
    )
    
    agent = create_stock_agent()
    result = agent.invoke(initial_state)
    
    return result.get("final_answer", "예상치 못한 오류가 발생했습니다.")

if __name__ == "__main__":
    load_dotenv()
    print("🤖 LangGraph 기반 주식 정보 조회 에이전트 (CLOVA X)")
    print("=" * 50)
    
    try:
        while True:
            user_question = input("무엇이 궁금하신가요? (종료하려면 Ctrl+C): ")
            if user_question:
                final_answer = run_stock_agent(user_question)
                print(f"\n[답변]\n{final_answer}\n")
                print("-" * 50)
    except (KeyboardInterrupt, EOFError):
        print("\n에이전트를 종료합니다.")
    except Exception as e:
        print(f"실행 중 오류 발생: {e}")