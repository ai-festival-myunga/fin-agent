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
    

    # --- START: 수정된 날짜 처리 로직 ---
    start_date = state.get("start_date")
    end_date = state.get("end_date")

    # 만약 start_date가 지정되지 않았다면, 이전 단계에서 정규표현식으로
    # 추출된 일반 'date' 값을 사용합니다.
    if start_date is None:
        start_date = state.get("date")

    # 만약 end_date가 지정되지 않았다면, 단일 날짜 조회를 의미합니다.
    # 이 경우 end_date를 start_date와 동일하게 설정하여 버그를 방지합니다.
    if end_date is None:
        end_date = start_date
    # --- END: 수정된 날짜 처리 로직 ---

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

    # short_period와 long_period는 None일 수 있으므로 안전한 기본값 설정
    short_period = state.get("short_period") or 5
    long_period = state.get("long_period") or 20
    market = state.get("market") or "KRX"
    cross_type = state.get("cross_type") or "both"
    output_format = state.get("output_format") or "simple"
    count_requested = state.get("count_requested") or False
    
    print(f"🔍 [DEBUG] nodes.py에서 설정된 값들:")
    print(f"  - short_period: {short_period} (원본: {state.get('short_period')})")
    print(f"  - long_period: {long_period} (원본: {state.get('long_period')})")
    print(f"  - market: {market}")
    print(f"  - cross_type: {cross_type}")
    print(f"  - output_format: {output_format}")
    print(f"  - count_requested: {count_requested}")
    
    print(f"🔍 [DEBUG] nodes.py에서 가져온 cross_type: {cross_type}")
    print(f"🔍 [DEBUG] tools.py로 전달할 cross_type: {cross_type}")

    # 단일 종목에 대한 횟수 질문인 경우 count 모드로 처리
    if count_requested and (ticker or company_name):
        output_format = "count"

    print(f"🔍 [DEBUG] 날짜 범위: {start_date} ~ {end_date}")
    print(f"🔍 [DEBUG] State - start_date: {state.get('start_date')}, end_date: {state.get('end_date')}")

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
    market = state.get("market", "KRX")
    
    # criteria_list가 있으면 첫 번째 조건을 사용, 없으면 직접 파라미터 사용
    criteria_list = state.get("criteria_list")
    if criteria_list and len(criteria_list) > 0:
        # criteria_list에서 첫 번째 조건 사용
        first_criteria = criteria_list[0]
        criteria_price_type = first_criteria.get("type", "close")
        min_val = first_criteria.get("min_val")
        max_val = first_criteria.get("max_val")
        print(f"📊 criteria_list에서 조건 추출: type={criteria_price_type}, min_val={min_val}, max_val={max_val}")
    else:
        # 직접 파라미터 사용 (기존 방식)
        criteria_price_type = state.get("criteria_price_type", "close")
        min_val = state.get("min_val")
        max_val = state.get("max_val")
        print(f"📊 직접 파라미터 사용: type={criteria_price_type}, min_val={min_val}, max_val={max_val}")
    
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

# ----------------------------Phase 3 새로운 노드들----------------------------

def get_market_trading_amount_node(state: AgentState) -> AgentState:
    """ 전체 시장 거래대금을 조회하는 노드 """
    date = state["date"]
    market = state.get("market", "KRX")
    
    print(f"💰 {market} 시장 거래대금을 조회합니다...")
    
    try:
        total_amount = tools.get_total_trading_amount(date, market)
        
        if total_amount is not None:
            # 억 원 단위로 변환
            amount_in_billion = total_amount / 100000000
            state.update({
                "trading_amount": total_amount,
                "trading_amount_billion": amount_in_billion,
                "success": True,
                "step": "trading_amount_retrieved"
            })
        else:
            state.update({
                "error_message": f"{date} {market} 시장의 거래대금 정보를 조회할 수 없습니다.",
                "success": False,
                "step": "trading_amount_failed"
            })
    except Exception as e:
        print(f"❌ 거래대금 조회 오류: {e}")
        state.update({
            "error_message": f"거래대금 조회 중 오류가 발생했습니다: {str(e)}",
            "success": False,
            "step": "trading_amount_error"
        })
    
    return state

def get_extreme_stock_node(state: AgentState) -> AgentState:
    """ 극값 종목을 조회하는 노드 """
    date = state["date"]
    market = state.get("market", "KRX")
    extreme_type = state.get("extreme_type", "highest")  
    extreme_criteria = state.get("extreme_criteria", "price")
    
    print(f"🔍 {extreme_type} {extreme_criteria} 종목을 조회합니다...")
    
    try:
        direction = "up" if extreme_type == "highest" else "down"
        
        # tools.py의 get_most_xx 함수 사용
        result = tools.get_most_xx(date, extreme_criteria, direction, market)
        
        if result and len(result) == 2:
            stock_name, stock_value = result
            print(f"✅ 극값 종목 발견: {stock_name} ({stock_value})")
            
            state.update({
                "extreme_stock_name": stock_name,
                "extreme_stock_value": stock_value,
                "success": True,
                "step": "extreme_stock_retrieved"
            })
        else:
            state.update({
                "error_message": "조건을 만족하는 종목을 찾지 못했습니다.",
                "success": False,
                "step": "extreme_stock_failed"
            })
    except Exception as e:
        print(f"❌ 극값 종목 조회 오류: {e}")
        state.update({
            "error_message": f"극값 종목 조회 중 오류가 발생했습니다: {str(e)}",
            "success": False,
            "step": "extreme_stock_error"
        })
    
    return state

def get_stocks_by_multiple_criteria_node(state: AgentState) -> AgentState:
    """ 복합 조건을 만족하는 종목을 조회하는 노드 """
    date = state["date"]
    market = state.get("market", "KRX")
    criteria_list = state.get("criteria_list", [])
    
    print(f"🔗 복합 조건 검색을 시작합니다... ({len(criteria_list)}개 조건)")
    
    try:
        if not criteria_list:
            state.update({
                "error_message": "검색 조건이 지정되지 않았습니다.",
                "success": False,
                "step": "multiple_criteria_no_conditions"
            })
            return state
        
        results = tools.get_stocks_by_multiple_criteria(date, criteria_list, market)
        
        if results is not None:
            if len(results) > 0:
                print(f"✅ 복합 조건 만족 종목: {len(results)}개")
                state.update({
                    "multiple_criteria_stocks": results,
                    "success": True,
                    "step": "multiple_criteria_retrieved"
                })
            else:
                state.update({
                    "error_message": "모든 조건을 만족하는 종목이 없습니다.",
                    "success": False,  
                    "step": "multiple_criteria_empty"
                })
        else:
            state.update({
                "error_message": "복합 조건 검색에 실패했습니다.",
                "success": False,
                "step": "multiple_criteria_failed"
            })
    except Exception as e:
        print(f"❌ 복합 조건 검색 오류: {e}")
        state.update({
            "error_message": f"복합 조건 검색 중 오류가 발생했습니다: {str(e)}",
            "success": False,
            "step": "multiple_criteria_error"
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
        total_stocks = state['volume_top_stocks']
        if len(total_stocks) > 20:
            top_20 = total_stocks[:20]
            final_answer = f"종목이 많아서 상위 20개만 보여드리겠습니다.\n{', '.join(top_20)}"
        else:
            final_answer = ', '.join(total_stocks)

    elif intent == "get_rsi_stocks":
        if state['filtered_stocks']:
            total_stocks = state['filtered_stocks']
            if len(total_stocks) > 20:
                top_20 = total_stocks[:20]
                final_answer = f"조건에 맞는 종목이 많아 상위 20개만 표시합니다.\n{', '.join(top_20)}"
            else:
                final_answer = ', '.join(total_stocks)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "get_moving_average_break":
        if state.get("ma_break_stocks"):
            results = state['ma_break_stocks']
            # 모든 요소를 안전하게 문자열로 변환
            formatted_results = []
            for r in results:
                if isinstance(r, dict):
                    # 딕셔너리인 경우 name 키 사용, 없으면 str 변환
                    name = r.get('name') if 'name' in r else str(r)
                    formatted_results.append(name)
                elif isinstance(r, str):
                    formatted_results.append(r)
                else:
                    # 기타 타입은 문자열로 변환
                    formatted_results.append(str(r))
            
            if len(formatted_results) > 20:
                top_20 = formatted_results[:20]
                final_answer = f"결과가 많아서 상위 20개만 선별해서 알려드립니다.\n{', '.join(top_20)}"
            else:
                final_answer = ', '.join(formatted_results)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "get_bollinger_band_touch":
        if state.get("bollinger_touch_stocks"):
            total_stocks = state['bollinger_touch_stocks']
            if len(total_stocks) > 20:
                top_20 = total_stocks[:20]
                final_answer = f"볼린저밴드 터치 종목이 많아 20개만 표시해드립니다.\n{', '.join(top_20)}"
            else:
                final_answer = ', '.join(total_stocks)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "get_volume_change_stocks":
        if state.get("volume_change_stocks"):
            total_stocks = state['volume_change_stocks']
            if len(total_stocks) > 20:
                top_20 = total_stocks[:20]
                final_answer = f"거래량 변화 종목이 많아 상위 20개만 알려드립니다.\n{', '.join(top_20)}"
            else:
                final_answer = ', '.join(total_stocks)
        else:
            final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "detect_moving_average_cross":
        results = state.get("cross_analysis_results")
        count_requested = state.get("count_requested", False)
        
        
        if isinstance(results, int):
            final_answer = f"해당 기간 동안 {results}번의 크로스가 발생했습니다."
        elif isinstance(results, list):
            if len(results) == 0:
                # 빈 리스트인 경우: 횟수 질문이면 "0번", 종목 질문이면 "없습니다"
                if count_requested or "몇번" in state.get("user_query", ""):
                    final_answer = "해당 기간 동안 0번의 크로스가 발생했습니다."
                else:
                    final_answer = "조건을 만족하는 종목이 없습니다."
            else:
                if state.get("output_format") == "detailed":
                    if len(results) > 20:
                        limited_results = results[:20]
                        formatted_results = []
                        for r in limited_results:
                            if isinstance(r, dict):
                                formatted_results.append(f"{r['name']}({r['cross_type']}, {r['date']}, 종가:{r['close']})")
                            else:
                                formatted_results.append(str(r))
                        final_answer = f"크로스 발생 종목이 많아 20개만 보여드립니다.\n{', '.join(formatted_results)}"
                    else:
                        formatted_results = []
                        for r in results:
                            if isinstance(r, dict):
                                formatted_results.append(f"{r['name']}({r['cross_type']}, {r['date']}, 종가:{r['close']})")
                            else:
                                formatted_results.append(str(r))
                        final_answer = ', '.join(formatted_results)
                else:
                    if isinstance(results[0], dict):
                        if len(results) > 20:
                            names = [r['name'] for r in results[:20]]
                            final_answer = f"크로스 발생 종목이 많아 20개만 표시합니다.\n{', '.join(names)}"
                        else:
                            names = [r['name'] for r in results]
                            final_answer = ', '.join(names)
                    else:
                        if len(results) > 20:
                            final_answer = f"크로스 분석 결과가 많아 20개만 알려드립니다.\n{', '.join(map(str, results[:20]))}"
                        else:
                            final_answer = ', '.join(map(str, results))
        elif isinstance(results, dict):
            if len(results) == 0:
                # 빈 딕셔너리인 경우: 횟수 질문이면 "0번", 종목 질문이면 "없습니다"
                if count_requested or "몇번" in state.get("user_query", ""):
                    final_answer = "해당 기간 동안 0번의 크로스가 발생했습니다."
                else:
                    final_answer = "조건을 만족하는 종목이 없습니다."
            else:
                formatted_results = []
                items_list = list(results.items())
                if len(items_list) > 20:
                    limited_items = items_list[:20]
                    for stock_name, dates in limited_items:
                        formatted_results.append(f"{stock_name}({len(dates)}회)")
                    final_answer = f"크로스 분석 종목이 많아 20개만 보여드립니다.\n{', '.join(formatted_results)}"
                else:
                    for stock_name, dates in items_list:
                        formatted_results.append(f"{stock_name}({len(dates)}회)")
                    final_answer = ', '.join(formatted_results)
        else:
            # results가 None이거나 다른 타입인 경우
            if count_requested or (state.get("user_query") and "몇번" in state.get("user_query", "")):
                final_answer = "해당 기간 동안 0번의 크로스가 발생했습니다."
            else:
                final_answer = "조건을 만족하는 종목이 없습니다."
    
    elif intent == "get_stocks_by_criteria":
        if state.get("satisfied_stocks"):
            total_stocks = state['satisfied_stocks']
            if len(total_stocks) > 20:
                top_20 = total_stocks[:20]
                final_answer = f"조건에 맞는 종목이 많아 20개만 보여드립니다.\n{', '.join(top_20)}"
            else:
                final_answer = ', '.join(total_stocks)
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
    
    # Phase 3 새로운 intent들에 대한 응답 생성
    elif intent == "get_market_trading_amount":
        if state.get("trading_amount") is not None:
            amount_billion = state.get("trading_amount_billion", 0)
            final_answer = f"{amount_billion:,.1f}억원"
        else:
            final_answer = "거래대금 정보를 조회할 수 없습니다."
    
    elif intent == "get_extreme_stock":
        if state.get("extreme_stock_name") and state.get("extreme_stock_value") is not None:
            stock_name = state["extreme_stock_name"]
            stock_value = state["extreme_stock_value"]
            extreme_type = state.get("extreme_type", "highest")
            extreme_criteria = state.get("extreme_criteria", "price")
            
            # 값 표시 형식 결정
            if extreme_criteria == "price":
                value_str = f"{stock_value:,.0f}원"
            elif extreme_criteria == "volume":
                value_str = f"{stock_value:,.0f}주"
            elif extreme_criteria == "change_rate":
                value_str = f"{stock_value:+.2f}%"
            else:
                value_str = f"{stock_value:,.2f}"
            
            final_answer = f"{stock_name} ({value_str})"
        else:
            final_answer = "조건을 만족하는 종목을 찾지 못했습니다."
    
    elif intent == "get_stocks_by_multiple_criteria":
        if state.get("multiple_criteria_stocks"):
            total_stocks = state["multiple_criteria_stocks"]
            if len(total_stocks) > 20:
                stocks = total_stocks[:20]
                final_answer = f"복합 조건을 만족하는 종목이 많아 20개만 알려드립니다.\n{', '.join(stocks)}"
            else:
                final_answer = ', '.join(total_stocks)
        else:
            final_answer = "모든 조건을 만족하는 종목이 없습니다."
    
    elif intent == "today_news":
        print(f"DEBUG: generate_response_node - intent: {intent}")
        news_titles = state.get("filtered_stocks", [])
        print(f"DEBUG: generate_response_node - filtered_stocks 타입: {type(news_titles)}")
        print(f"DEBUG: generate_response_node - filtered_stocks 내용: {news_titles}")
        
        if news_titles and len(news_titles) > 0:
            print(f"DEBUG: 뉴스 제목 수: {len(news_titles)}")
            final_answer = f"오늘의 주요 뉴스:\n" + f"\n".join([f"• {title}" for title in news_titles])
        else:
            final_answer = "오늘의 뉴스를 찾지 못했습니다."
        
        print(f"DEBUG: 최종 답변: {final_answer}")

    elif intent == "stock_news":
        news_titles = state.get("filtered_stocks", [])
        if news_titles and len(news_titles) > 0:
            final_answer = f"관련 뉴스:\n" + f"\n".join([f"• {title}" for title in news_titles])
        else:
            final_answer = "관련 뉴스를 찾지 못했습니다."
    
    elif intent == "category_news":
        news_titles = state.get("filtered_stocks", [])
        category_keyword = state.get("category_keyword", "해당 분야")
        if news_titles and len(news_titles) > 0:
            final_answer = f"{category_keyword} 관련 뉴스:\n" + f"\n".join([f"• {title}" for title in news_titles])
        else:
            final_answer = f"{category_keyword} 관련 뉴스를 찾지 못했습니다."
    
    elif intent == "general_question":
        final_answer = "다시 말씀해주시겠습니까?"
    
    elif intent == "parsing_failed":
        final_answer = "제가 이해한게 맞는지 확인해주시겠습니까?"
    
    else:
        final_answer = "다시 말씀해주시겠습니까?"

    state["final_answer"] = final_answer
    state["step"] = "response_generated"
    
    return state


# 1. '오늘의 뉴스'를 가져오는 노드: fetch_today_news 함수 활용
def get_daily_news_node(state: AgentState) -> AgentState:
    """
    오늘의 뉴스를 가져오는 노드.
    이는 주로 웹 스크래핑 기반의 tools.fetch_today_news를 사용하며, 안정성이 낮을 수 있습니다.
    params: {"limit": int}
    """
    print("DEBUG: get_daily_news_node 실행 중...")
    
    try:
        # tools.fetch_today_news() 호출 및 결과 확인
        news_list = tools.fetch_today_news()
        print(f"DEBUG: fetch_today_news() 반환값 타입: {type(news_list)}")
        print(f"DEBUG: fetch_today_news() 반환값: {news_list}")
        
        # 데이터 처리
        limit = state.get("params", {}).get("limit", 5)
        news_list_limited = news_list[:limit] if isinstance(news_list, list) else []
        
        # AgentState에 정의된 필드 사용 (뉴스 제목만 추출)
        news_titles = []
        for news in news_list_limited:
            if isinstance(news, dict) and "title" in news:
                news_titles.append(news["title"])
            elif isinstance(news, str):
                news_titles.append(news)
        
        state["filtered_stocks"] = news_titles
        
        # 상세 디버깅 정보
        print(f"DEBUG: news_list_limited 타입: {type(news_list_limited)}")
        print(f"DEBUG: 추출된 뉴스 제목: {news_titles}")
        print(f"DEBUG: state['filtered_stocks'] 저장 완료: {len(news_titles)}개")
        
        return state
        
    except Exception as e:
        print(f"ERROR: get_daily_news_node 오류: {e}")
        state["filtered_stocks"] = []
        return state

# 2. '키워드 뉴스'를 검색하는 노드: search_naver_news_api 함수 활용
def search_keyword_news_node(state: AgentState) -> AgentState:
    """
    특정 키워드에 대한 뉴스 기사를 검색하는 노드.
    company_name을 우선 사용하고, category_keyword, params.keyword 순으로 fallback 사용.
    """
    print("DEBUG: search_keyword_news_node 실행 중...")
    
    # 1. company_name을 우선 키워드로 사용
    search_keyword = state.get("company_name")
    if search_keyword and search_keyword != "없음":
        print(f"DEBUG: company_name을 키워드로 사용: {search_keyword}")
    else:
        # 2. category_keyword를 두 번째 우선순위로 사용
        search_keyword = state.get("category_keyword")
        if search_keyword and search_keyword != "없음":
            print(f"DEBUG: category_keyword를 키워드로 사용: {search_keyword}")
        else:
            # 3. company_name과 category_keyword가 없으면 params.keyword를 fallback으로 사용
            params = state.get("params", {})
            search_keyword = params.get("keyword")
            if search_keyword:
                print(f"DEBUG: params.keyword를 키워드로 사용: {search_keyword}")
            else:
                print("DEBUG: 사용 가능한 키워드가 없습니다. 뉴스 검색을 건너뜀.")
    
    limit = state.get("params", {}).get("limit", 5)  # 기본 5개 기사

    news_list = []
    if search_keyword:
        # tools.search_naver_news_api 함수 호출
        news_list = tools.search_naver_news_api(
            keyword=search_keyword, 
            display_count=limit, 
            sort_type="date"  # 최신순으로 정렬
        )
        print(f"DEBUG: 네이버 뉴스 API로 '{search_keyword}' 검색 완료: {len(news_list)}개 기사 발견")
    
    # AgentState에 정의된 필드 사용 (뉴스 제목만 추출)
    news_titles = []
    for news in news_list:
        if isinstance(news, dict) and "title" in news:
            news_titles.append(news["title"])
        elif isinstance(news, str):
            news_titles.append(news)
    
    state["filtered_stocks"] = news_titles
    print(f"DEBUG: search_keyword_news_node 완료. 찾은 뉴스 {len(news_titles)}개.")
    return state