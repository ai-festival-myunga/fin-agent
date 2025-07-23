from .state import AgentState
from . import tools

# ----------------------------데이터 조회 노드----------------------------

def get_stock_price_node(state: AgentState) -> AgentState:
    """ 특정 종목의 주가를 조회하는 노드 """
    
    # Phase 2: ticker 처리 개선
    ticker = state["ticker"]
    if ticker == "없음" or not ticker:
        ticker = None
    elif ticker and ticker.endswith(".KS"):
        ticker = ticker[:-3]  # .KS 제거
        print(f"🔧 .KS 제거: {ticker}")
    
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
    print("📊 거래량 변화 분석을 시작합니다. 잠시만 기다려주세요...")
    
    date = state["date"]
    period = state.get("period", 1)  # Phase 2: 기본값을 20에서 1로 변경하여 속도 개선
    change_type = state.get("change_type", "surge")
    threshold = state.get("threshold_percent") or state.get("volume_threshold") or 300  # 기본값 명시
    market = state.get("market", "KRX")
    output_format = state.get("output_format", "simple")
    
    try:
        results = tools.get_volume_change_stocks(
            date=date, 
            period=period, 
            change_type=change_type, 
            threshold=threshold, 
            market=market, 
            output_format=output_format
        )
        
        if results is not None:
            print(f"✅ 분석 완료: {len(results)}개 종목 발견")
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
    except Exception as e:
        state.update({
            "error_message": f"거래량 변화 종목 조회 중 오류: {str(e)}",
            "success": False,
            "step": "volume_change_stocks_error"
        })
    
    return state

def detect_moving_average_cross_node(state: AgentState) -> AgentState:
    """ 골든크로스/데드크로스를 분석하는 노드 """
    print("📊 이동평균 크로스 분석을 시작합니다. 잠시만 기다려주세요...")
    
    start_date = state.get("start_date")
    end_date = state.get("end_date", state.get("date"))
    
    # Phase 2: ticker 처리 개선
    ticker = state.get("ticker")
    if ticker == "없음" or not ticker:
        ticker = None
    elif ticker and ticker.endswith(".KS"):
        ticker = ticker[:-3]  # .KS 제거
        print(f"🔧 .KS 제거: {ticker}")
    
    company_name = state.get("company_name")
    if company_name == "없음" or not company_name:
        company_name = None
    
    short_period = state.get("short_period", 5)
    long_period = state.get("long_period", 20)
    market = state.get("market", "KRX")
    cross_type = state.get("cross_type", "both")
    output_format = state.get("output_format", "simple")
    
    if not start_date:
        start_date = state.get("date")
    
    if not end_date:
        end_date = start_date
    
    try:
        results = tools.detect_moving_average_cross(
            start_date=start_date,
            end_date=end_date,
            ticker=ticker,
            name=company_name,
            short_period=short_period,
            long_period=long_period,
            market=market,
            cross_type=cross_type,
            output_format=output_format
        )
        
        if results is not None:
            # 결과 타입에 따라 다른 메시지 표시
            if isinstance(results, int):
                print(f"✅ 분석 완료: {results}번의 크로스 발견")
            elif isinstance(results, list):
                print(f"✅ 분석 완료: {len(results)}개 종목에서 크로스 발견")
            elif isinstance(results, dict):
                print(f"✅ 분석 완료: {len(results)}개 종목 분석")
            else:
                print("✅ 분석 완료")
                
            state.update({
                "cross_analysis_results": results,
                "success": True,
                "step": "cross_analysis_retrieved"
            })
        else:
            state.update({
                "error_message": "조건을 만족하는 종목이 없습니다.",
                "success": False,
                "step": "cross_analysis_empty"
            })
    except Exception as e:
        print(f"❌ 크로스 분석 오류: {e}")
        state.update({
            "error_message": f"골든크로스/데드크로스 분석 중 오류: {str(e)}",
            "success": False,
            "step": "cross_analysis_error"
        })
    
    return state

def get_stocks_by_criteria_node(state: AgentState) -> AgentState:
    """ 조건에 맞는 종목들을 조회하는 노드 """
    date = state["date"]
    criteria_price_type = state.get("criteria_price_type", "close")
    market = state.get("market", "KRX")
    min_val = state.get("min_val")
    max_val = state.get("max_val")
    
    # kwargs 준비
    kwargs = {}
    if min_val is not None:
        kwargs["min_val"] = min_val
    if max_val is not None:
        kwargs["max_val"] = max_val
    
    try:
        results = tools.get_satisfied_stocks(date, criteria_price_type, market, **kwargs)
        
        if results is not None and len(results) > 0:
            state.update({
                "satisfied_stocks": results,
                "success": True,
                "step": "stocks_by_criteria_retrieved"
            })
        else:
            state.update({
                "error_message": f"{date}에 조건을 만족하는 종목을 찾지 못했습니다.",
                "success": False,
                "step": "stocks_by_criteria_empty"
            })
    except Exception as e:
        state.update({
            "error_message": f"조건 검색 중 오류가 발생했습니다: {str(e)}",
            "success": False,
            "step": "stocks_by_criteria_failed"
        })
    
    return state

# ----------------------------Phase 1 새로운 노드들----------------------------

def get_stock_count_node(state: AgentState) -> AgentState:
    """ 조건에 맞는 종목 개수를 조회하는 노드 """
    date = state["date"]
    criteria_price_type = state.get("criteria_price_type", "change_rate")
    market = state.get("market", "KRX")
    min_val = state.get("min_val")
    max_val = state.get("max_val")
    specific_count = state.get("specific_count")
    
    print(f"📊 조건에 맞는 종목 개수를 조회합니다... (date: {date}, type: {criteria_price_type})")
    print(f"🔧 State에서 가져온 값들: min_val={min_val}, max_val={max_val}")
    
    kwargs = {}
    if min_val is not None:
        kwargs["min_val"] = min_val
        print(f"🔧 min_val 설정: {min_val}")
    if max_val is not None:
        kwargs["max_val"] = max_val
        print(f"🔧 max_val 설정: {max_val}")
    
    print(f"🔧 최종 kwargs: {kwargs}")
    
    try:
        results = tools.get_satisfied_stocks(date, criteria_price_type, market, **kwargs)
        
        if results is not None:
            count = len(results)
            print(f"✅ 총 {count}개 종목 발견")
            
            # 특정 개수가 요청된 경우 해당 개수만큼만 반환
            if specific_count and specific_count > 0:
                limited_results = results[:specific_count]
                state.update({
                    "satisfied_stocks": limited_results,
                    "stock_count": specific_count,
                    "total_count": count,
                    "success": True,
                    "step": "stock_count_retrieved"
                })
            else:
                state.update({
                    "stock_count": count,
                    "satisfied_stocks": results,
                    "success": True,
                    "step": "stock_count_retrieved"
                })
        else:
            state.update({
                "error_message": f"{date}에 조건을 만족하는 종목을 찾지 못했습니다.",
                "success": False,
                "step": "stock_count_empty"
            })
    except Exception as e:
        print(f"❌ 종목 개수 조회 오류: {e}")
        state.update({
            "error_message": f"조건 검색 중 오류가 발생했습니다: {str(e)}",
            "success": False,
            "step": "stock_count_failed"
        })
    
    return state

def get_market_index_node(state: AgentState) -> AgentState:
    """ 시장 지수를 조회하는 노드 """
    date = state["date"]
    index_type = state.get("index_type", "KOSPI")
    
    print(f"📈 {index_type} 지수를 조회합니다... (date: {date})")
    
    try:
        index_value = tools.get_market_index(date, index_type)
        
        if index_value is not None:
            state.update({
                "market_index_value": index_value,
                "success": True,
                "step": "market_index_retrieved"
            })
        else:
            state.update({
                "error_message": f"{date} {index_type} 지수 정보를 조회할 수 없습니다.",
                "success": False,
                "step": "market_index_failed"
            })
    except Exception as e:
        print(f"❌ 지수 조회 오류: {e}")
        state.update({
            "error_message": f"지수 조회 중 오류가 발생했습니다: {str(e)}",
            "success": False,
            "step": "market_index_error"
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
    
    elif intent == "detect_moving_average_cross":
        results = state.get("cross_analysis_results")
        if isinstance(results, int):
            final_answer = f"해당 기간 동안 {results}번의 크로스가 발생했습니다."
        elif isinstance(results, list) and results:
            if state.get("output_format") == "detailed":
                formatted_results = []
                for r in results[:20]:
                    if isinstance(r, dict):
                        formatted_results.append(f"{r['name']}({r['cross_type']}, {r['date']}, 종가:{r['close']})")
                    else:
                        formatted_results.append(str(r))
                final_answer = ', '.join(formatted_results)
            else:
                if isinstance(results[0], dict):
                    names = [r['name'] for r in results[:20]]
                    final_answer = ', '.join(names)
                else:
                    final_answer = ', '.join(map(str, results[:20]))
        elif isinstance(results, dict):
            formatted_results = []
            for stock_name, dates in list(results.items())[:20]:
                formatted_results.append(f"{stock_name}({len(dates)}회)")
            final_answer = ', '.join(formatted_results)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "get_stocks_by_criteria":
        if state.get("satisfied_stocks"):
            top_20 = state['satisfied_stocks'][:20]
            final_answer = ', '.join(top_20)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    # Phase 1 새로운 intent들에 대한 응답 생성
    elif intent == "get_stock_count":
        if state.get("stock_count") is not None:
            count = state["stock_count"]
            specific_count = state.get("specific_count")
            
            if specific_count and specific_count > 0:
                # 특정 개수 요청 시
                stocks = state.get("satisfied_stocks", [])
                final_answer = f"{specific_count}개: {', '.join(stocks)}"
            else:
                # 총 개수 요청 시
                final_answer = f"{count}개"
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "get_market_index":
        if state.get("market_index_value") is not None:
            index_value = state["market_index_value"]
            index_type = state.get("index_type", "KOSPI")
            final_answer = f"{index_value:,.2f}"
        else:
            index_type = state.get("index_type", "KOSPI")
            final_answer = f"{index_type} 지수 정보를 조회할 수 없습니다."
    
    else:
        final_answer = "알 수 없는 요청입니다. 조금 더 자세히 말씀해주시겠어요?"

    state["final_answer"] = final_answer
    state["step"] = "response_generated"
    
    return state