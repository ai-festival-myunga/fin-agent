from .state import AgentState
from . import tools

# ----------------------------데이터 조회 노드----------------------------

def get_stock_price_node(state: AgentState) -> AgentState:
    """ 특정 종목의 주가를 조회하는 노드 """
    
    ticker = state["ticker"]
    date = state["date"]

    result = tools.get_stock_ohlcv_at_date(ticker, date)
    
    if result:
        open_price, high_price, low_price, close_price, volume = result
        state.update({
            "open_price": open_price,
            "high_price": high_price,
            "low_price": low_price,
            "close_price": close_price,
            "volume": volume,
            "success": True,
            "step": "stock_price_retrieved"
        })
    else:
        state.update({
            "error_message": f"'{state['company_name']}'({ticker})의 {date} 주가 정보를 조회하지 못했습니다.",
            "success": False,
            "step": "stock_price_failed"
        })
        
    return state

def get_top_volume_stocks_node(state: AgentState) -> AgentState:
    """ 거래량 상위 종목을 조회하는 노드 """
    
    date = state["date"]
    market = state["market"]

    top_stocks = tools.get_top_volume_stocks(date, top_n=20, market=market)
    
    if top_stocks is not None:
        state.update({
            "volume_top_stocks": top_stocks,
            "success": True,
            "step": "volume_stocks_retrieved"
        })
    else:
        state.update({
            "error_message": "거래량 상위 종목을 조회하는 데 실패했습니다.",
            "success": False,
            "step": "volume_stocks_failed"
        })
        
    return state

def get_rsi_stocks_node(state: AgentState) -> AgentState:
    """ RSI 조건에 맞는 종목을 찾는 노드 """
    
    date = state["date"]
    threshold = state["rsi_threshold"]
    condition = state["rsi_condition"]
    market = state["market"]
    
    rsi_stocks = tools.get_rsi_stocks_all(date, threshold, condition, market)
    
    if rsi_stocks is not None:
        state["filtered_stocks"] = rsi_stocks
        state["success"] = True
        state["step"] = "rsi_stocks_retrieved"
        if not rsi_stocks:
            state["error_message"] = "조건을 만족하는 종목이 없습니다."
    else:
        state["error_message"] = "RSI 조건 종목 조회에 실패했습니다."
        state["success"] = False
        state["step"] = "rsi_stocks_failed"
        
    return state

def get_moving_average_break_node(state: AgentState) -> AgentState:
    """ 이동평균선 돌파 종목을 조회하는 노드 """
    date = state["date"]
    period = state.get("period", 20) # 기본값 20
    market = state.get("market", "KRX")
    
    results = tools.get_moving_average_break(date, period=period, market=market)
    
    if results is not None:
        state.update({
            "ma_break_stocks": results,
            "success": True,
            "step": "ma_break_stocks_retrieved"
        })
    else:
        state.update({
            "error_message": "이동평균선 돌파 종목 조회에 실패했습니다",
            "success": False,
            "step": "ma_break_stocks_failed"
        })
    return state

def get_bollinger_band_touch_node(state:AgentState) -> AgentState:
    """ 볼린저밴드 터치 종목을 조회하는 노드 """
    date = state["date"]
    band_type = state.get("band_type", "upper")
    period = state.get("period", 20)
    market = state.get("market", "KRX")
    output_format = state.get("output_format", "simple")
    
    results = tools.get_bollinger_band_touch(date, band_type=band_type, period=period, market=market, output_format=output_format)
    
    if results is not None:
        state.update({
            "bollinger_touch_stocks": results,
            "success": True,
            "step": "bollinger_touch_stocks_retrieved"
        })
    else:
        state.update({
            "error_message": "볼린저밴드 터치 종목 조회에 실패했습니다",
            "success": False,
            "step": "bollinger_touch_stocks_failed"
        })
    return state

def get_volume_change_stocks_node(state: AgentState) -> AgentState:
    """ 거래량 변화 종목을 조회하는 노드 """
    date = state["date"]
    period = state.get("period", 20)
    change_type = state.get("change_type", "surge")
    threshold = state.get("volume_threshold", 5.0)
    market = state.get("market", "KRX")
    output_format = state.get("output_format", "simple")
    
    results = tools.get_volume_change_stocks(date, period=period, change_type=change_type, threshold=threshold, market=market, output_format=output_format)
    
    if results is not None:
        state.update({
            "volume_change_stocks": results,
            "success": True,
            "step": "volume_change_stocks_retrieved"
        })
    else:
        state.update({
            "error_message": "거래량 변화 종목 조회에 실패했습니다",
            "success": False,
            "step": "volume_change_stocks_failed"
        })
    return state

# ----------------------------응답 생성 노드----------------------------

def generate_response_node(state: AgentState) -> AgentState:
    """ 최종 응답 생성 노드 """
    
    intent = state["intent"]
    success = state["success"]

    if not success:
        final_answer = state.get("error_message", "요청 처리에 실패했습니다.")
       
    # 주말/공휴일인지 확인
    # elif weekend_response := format_weekend_response(state['date']):
    #     final_answer = weekend_response

    # 각 의도에 맞춰 답변 생성
    elif intent == "get_stock_price":
        price_type = state['price_type']
        if price_type == 'open':
            final_answer = f"{state['open_price']:,.0f}원"
        elif price_type == 'high':
            final_answer = f"{state['high_price']:,.0f}원"
        elif price_type == 'low':
            final_answer = f"{state['low_price']:,.0f}원"
        elif price_type == 'close':
            final_answer = f"{state['close_price']:,.0f}원"
        elif price_type == 'volume':
            final_answer = f"{state['volume']:,}주"
        else: # all
            final_answer = (f"시가: {state['open_price']:,.0f}원, "
                          f"고가: {state['high_price']:,.0f}원, "
                          f"저가: {state['low_price']:,.0f}원, "
                          f"종가: {state['close_price']:,.0f}원, "
                          f"거래량: {state['volume']:,}주")

    elif intent == "get_top_volume_stocks":
        top_20 = state['volume_top_stocks'][:20]
        final_answer = ', '.join(top_20)

    elif intent == "get_rsi_stocks":
        if state['filtered_stocks']:
            top_20 = state['filtered_stocks'][:20]
            final_answer = ', '.join(top_20)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "get_moving_average_break":
        if state.get("ma_break_stocks"):
            top_20 = state['ma_break_stocks'][:20]
            final_answer = ', '.join(top_20)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "get_bollinger_band_touch":
        if state.get("bollinger_touch_stocks"):
            top_20 = state['bollinger_touch_stocks'][:20]
            final_answer = ', '.join(top_20)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "get_volume_change_stocks":
        if state.get("volume_change_stocks"):
            top_20 = state['volume_change_stocks'][:20]
            final_answer = ', '.join(top_20)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    else:
        final_answer = "알 수 없는 요청입니다. 조금 더 자세히 말씀해주시겠어요?"

    state["final_answer"] = final_answer
    state["step"] = "response_generated"
    
    return state