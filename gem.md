# Humanmade 주식 정보 AGENT 개선 방안

## 개요
`exam.md`에서 확인된 18개 질문의 문제점을 분석하고, `humanmade/` 코드베이스의 상세한 수정 방안을 제시합니다.

## 주요 문제점 및 해결방안

### 1. 개수 인식 문제 (Q1, Q2, Q4)

**문제점:**
- "몇 개", "5개", "종목 수" 등의 개수 관련 질문을 인식하지 못함
- 개수를 요청했지만 종목 리스트만 반환함

**해결방안:**

#### 1.1 intent_parser.py 수정
```python
# 라인 43-116: intent_extraction_prompt 수정
def parse_intent_with_llm(user_query: str) -> dict:
    intent_extraction_prompt = f"""
    ...
    ## 추출할 '의도(intent)' 종류
    - `get_stock_count`: 특정 조건을 만족하는 종목의 개수를 물어볼 때 ("몇 개", "몇개", "개수", "수")
    - `get_stock_price`: 특정 종목의 시가, 종가, 고가, 저가, 등락률, 거래량 등 개별 가격 정보를 물어볼 때
    ...
    
    ## 추출할 '핵심 정보(entities)' 필드 설명
    ...
    - `count_requested`: (Boolean) 개수를 요청하는지 여부. "몇 개", "몇개", "개수", "수", "n개" 키워드 포함 시 true
    - `specific_count`: (Number) 특정 개수 요청 시 해당 숫자 (예: "5개" → 5, "10개" → 10)
    ...
    """
```

#### 1.2 agent.py 수정 - 새로운 intent 추가
```python
# 라인 25: 새 노드 추가
workflow.add_node("get_stock_count", nodes.get_stock_count_node)

# 라인 50: routing 로직 추가  
elif intent == "get_stock_count":
    return "get_stock_count"

# 라인 67: conditional edge 추가
"get_stock_count": "get_stock_count",

# 라인 81: edge 추가
workflow.add_edge("get_stock_count", "generate_response")
```

#### 1.3 nodes.py 수정 - 새로운 노드 함수 추가
```python
def get_stock_count_node(state: AgentState) -> AgentState:
    """ 조건에 맞는 종목 개수를 조회하는 노드 """
    date = state["date"]
    criteria_price_type = state.get("criteria_price_type", "change_rate")
    market = state.get("market", "KRX")
    min_val = state.get("min_val")
    max_val = state.get("max_val")
    specific_count = state.get("specific_count")
    
    kwargs = {}
    if min_val is not None:
        kwargs["min_val"] = min_val
    if max_val is not None:
        kwargs["max_val"] = max_val
    
    try:
        results = tools.get_satisfied_stocks(date, criteria_price_type, market, **kwargs)
        
        if results is not None:
            count = len(results)
            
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
        state.update({
            "error_message": f"조건 검색 중 오류가 발생했습니다: {str(e)}",
            "success": False,
            "step": "stock_count_failed"
        })
    
    return state
```

#### 1.4 nodes.py - generate_response_node 수정
```python
# 라인 336 이후 추가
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
```

#### 1.5 state.py 수정
```python
# 새 필드 추가
count_requested: Optional[bool]
specific_count: Optional[int] 
stock_count: Optional[int]
total_count: Optional[int]
```

### 2. KOSPI 지수 질문 처리 (Q3)

**문제점:**
- "KOSPI 지수"를 시장의 종목으로 잘못 인식
- 지수 질문에 대한 별도 처리 로직 없음

**해결방안:**

#### 2.1 intent_parser.py 수정
```python
# intent 종류에 추가
- `get_market_index`: 시장 지수(KOSPI, KOSDAQ 지수)를 물어볼 때

# entities 필드에 추가  
- `index_type`: (String) "KOSPI" 또는 "KOSDAQ" 지수 요청 시 사용
```

#### 2.2 tools.py 수정 - 새로운 함수 추가
```python
def get_market_index(date: str, index_type: str = "KOSPI") -> Optional[float]:
    """
    지정된 날짜의 시장 지수(KOSPI/KOSDAQ) 종가를 조회합니다.
    
    Args:
        date: 조회 날짜 (YYYY-MM-DD)
        index_type: "KOSPI" 또는 "KOSDAQ"
    
    Returns:
        지수 종가 값 또는 None
    """
    try:
        # KOSPI: "^KS11", KOSDAQ: "^KQ11"
        ticker_map = {
            "KOSPI": "^KS11", 
            "KOSDAQ": "^KQ11"
        }
        
        ticker = ticker_map.get(index_type.upper())
        if not ticker:
            return None
            
        result = get_stock_ohlcv_at_date(ticker, date)
        if result:
            # (open, high, low, close, volume) 중 close만 반환
            return result[3]  # close price
        return None
        
    except Exception as e:
        print(f"시장 지수 조회 오류: {e}")
        return None
```

### 3. price_type None 오류 (Q4, Q9)

**문제점:**
- kwargs가 제대로 전달되지 않아 price_type이 None이 됨
- `get_satisfied_stocks` 함수에서 지원하지 않는 price_type 오류 발생

**해결방안:**

#### 3.1 intent_parser.py 수정
```python
# 라인 66: get_stocks_by_criteria 의도 설명 개선
- `get_stocks_by_criteria`: 가격, 거래량, 등락률 등 특정 조건을 만족하는 모든 종목을 찾을 때
  ※ 주의: "상승한", "하락한", "증가한" 등의 키워드가 있을 경우 자동으로 criteria_price_type을 설정
  - "상승한" → criteria_price_type: "change_rate", min_val: 0
  - "하락한" → criteria_price_type: "change_rate", max_val: 0  
  - "거래량이 N 이상" → criteria_price_type: "volume", min_val: N
```

#### 3.2 intent_parser.py - 자동 추론 로직 추가
```python
# 라인 200 이후 추가
# 자동 추론 로직
if intent == "get_stocks_by_criteria":
    if not criteria_price_type:
        # 키워드 기반 자동 추론
        if any(keyword in user_query for keyword in ['상승한', '오른', '플러스']):
            criteria_price_type = "change_rate"
            if not min_val:
                min_val = 0
        elif any(keyword in user_query for keyword in ['하락한', '내린', '마이너스']):
            criteria_price_type = "change_rate"
            if not max_val:
                max_val = 0
        elif any(keyword in user_query for keyword in ['거래량이', '거래량']):
            criteria_price_type = "volume"
        elif any(keyword in user_query for keyword in ['종가가', '가격이']):
            criteria_price_type = "close"
        else:
            # 기본값 설정
            criteria_price_type = "change_rate"
```

### 4. 거래대금 질문 처리 (Q5)

**문제점:**
- "전체 시장 거래대금" 질문을 거래량 상위 종목으로 잘못 인식

**해결방안:**

#### 4.1 intent_parser.py 수정
```python
# 새로운 intent 추가
- `get_market_trading_amount`: 전체 시장의 거래대금 합계를 물어볼 때 ("거래대금", "전체 거래대금")
```

#### 4.2 agent.py, nodes.py에 새로운 노드 추가
```python
# nodes.py
def get_market_trading_amount_node(state: AgentState) -> AgentState:
    """ 전체 시장 거래대금을 조회하는 노드 """
    date = state["date"]
    market = state.get("market", "KRX")
    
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
        state.update({
            "error_message": f"거래대금 조회 중 오류가 발생했습니다: {str(e)}",
            "success": False,
            "step": "trading_amount_error"
        })
    
    return state
```

### 5. 가장 비싼 종목 질문 (Q6)

**문제점:**
- `get_most_xx` 함수를 사용하지 않고 잘못된 함수 호출
- kwargs가 제대로 전달되지 않음

**해결방안:**

#### 5.1 intent_parser.py 수정
```python
# 새로운 intent 추가
- `get_extreme_stock`: "가장 비싼", "가장 싼", "최고가", "최저가" 등 극값 종목을 물어볼 때

# entities 추가
- `extreme_type`: (String) "highest" (가장 높은) 또는 "lowest" (가장 낮은)
- `extreme_criteria`: (String) 극값 기준 ("price", "volume", "change_rate" 등)
```

#### 5.2 새로운 노드 함수 추가
```python
def get_extreme_stock_node(state: AgentState) -> AgentState:
    """ 극값 종목을 조회하는 노드 """
    date = state["date"]
    market = state.get("market", "KRX")
    extreme_type = state.get("extreme_type", "highest")
    extreme_criteria = state.get("extreme_criteria", "price")
    
    try:
        direction = "up" if extreme_type == "highest" else "down"
        stock_name, stock_value = tools.get_most_xx(date, extreme_criteria, direction, market)
        
        if stock_name and stock_value:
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
        state.update({
            "error_message": f"극값 종목 조회 중 오류가 발생했습니다: {str(e)}",
            "success": False,
            "step": "extreme_stock_error"
        })
    
    return state
```

### 6. 무한로딩 문제 (Q7, Q8, Q13, Q14, Q15, Q19)

**문제점:**
- 함수 자체는 정상 작동하지만 agent에서는 매우 오래 걸림
- 병렬 처리나 타임아웃 설정 부족

**해결방안:**

#### 6.1 tools.py 수정 - 타임아웃 및 최적화
```python
# 각 병렬 처리 함수에 타임아웃 추가
def execute_parallel_analysis_with_timeout(analysis_function, data_list: List, max_workers: int = 20, timeout: int = 300) -> List:
    """ 타임아웃이 있는 병렬 분석 실행 """
    results = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_data = {
            executor.submit(analysis_function, data): data for data in data_list
        }
        
        for future in as_completed(future_to_data, timeout=timeout):
            try:
                result = future.result(timeout=10)  # 개별 작업 타임아웃
                if result:
                    results.append(result)
            except Exception as e:
                print(f"병렬 분석 중 오류 발생: {e}")
                continue
    
    return results
```

#### 6.2 nodes.py 수정 - 진행상태 표시
```python
# 각 오래 걸리는 노드에 진행상태 표시 추가
def get_volume_change_stocks_node(state: AgentState) -> AgentState:
    """ 거래량 변화 종목을 조회하는 노드 """
    print("📊 거래량 변화 분석을 시작합니다. 잠시만 기다려주세요...")
    
    date = state["date"]
    period = state.get("period", 1)  # 기본값을 20에서 1로 변경하여 속도 개선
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
```

### 7. 이동평균 돌파 질문 처리 (Q16)

**문제점:**
- "종가가 20일 이동평균보다 10% 이상 높은" 질문이 `get_moving_average_break` 함수가 아닌 `get_satisfied_stocks`로 연결됨

**해결방안:**

#### 7.1 intent_parser.py 수정
```python
# intent 판단 로직 개선
# 라인 67-68: get_moving_average_break 설명 수정
- `get_moving_average_break`: 이동평균선 돌파 종목을 물어볼 때 
  ※ 키워드: "이동평균보다", "이평보다", "평균보다", "MA보다"
```

#### 7.2 더 정확한 키워드 매칭 로직 추가
```python
# parse_intent_with_llm 함수에 키워드 우선순위 로직 추가
def determine_intent_by_keywords(user_query: str) -> Optional[str]:
    """키워드 기반 의도 사전 판단"""
    # 높은 우선순위 키워드들
    if any(keyword in user_query for keyword in ['이동평균보다', '이평보다', '평균보다', 'MA보다']):
        return "get_moving_average_break"
    elif any(keyword in user_query for keyword in ['골든크로스', '데드크로스', '크로스']):
        return "detect_moving_average_cross"
    elif any(keyword in user_query for keyword in ['볼린저', '밴드']):
        return "get_bollinger_band_touch"
    elif any(keyword in user_query for keyword in ['RSI', '과매수', '과매도']):
        return "get_rsi_stocks"
    # ... 기타 키워드들
    
    return None

# parse_intent_with_llm 함수 시작 부분에 추가
keyword_intent = determine_intent_by_keywords(user_query)
if keyword_intent:
    print(f"🎯 키워드 기반 의도 판단: {keyword_intent}")
```

### 8. ticker 처리 문제 (Q17, Q18)

**문제점:**
- ticker에 `.KS`가 자동으로 붙어서 오류 발생
- `ticker="없음"`일 때 `ticker=None` 처리 안됨

**해결방안:**

#### 8.1 intent_parser.py 수정
```python
# 회사 이름-티커 매핑에서 .KS 제거
- **주요 회사 티커 정보 (별칭 포함)**: 
{{
    "삼성전자": "005930", "삼전": "005930",
    "SK하이닉스": "000660", "하이닉스": "000660",
    "현대백화점": "069960",
    "디에이치엑스컴퍼니": "DHXC_CODE_HERE",  # 실제 코드로 교체 필요
    ...
}}
```

#### 8.2 nodes.py 수정 - ticker 처리 로직 개선
```python
def detect_moving_average_cross_node(state: AgentState) -> AgentState:
    """ 골든크로스/데드크로스를 분석하는 노드 """
    start_date = state.get("start_date")
    end_date = state.get("end_date", state.get("date"))
    
    # ticker 처리 개선
    ticker = state.get("ticker")
    if ticker == "없음" or not ticker:
        ticker = None
    elif ticker and ticker.endswith(".KS"):
        ticker = ticker[:-3]  # .KS 제거
    
    company_name = state.get("company_name")
    if company_name == "없음" or not company_name:
        company_name = None
    
    # ... 나머지 로직
```

### 9. 복합 조건 질문 처리 (Q8)

**문제점:**
- "등락률 +5% 이상이면서 거래량 전날대비 300% 이상" 같은 복합 조건 처리 불가

**해결방안:**

#### 9.1 새로운 intent 추가
```python
# intent_parser.py
- `get_stocks_by_multiple_criteria`: 여러 조건을 동시에 만족하는 종목을 찾을 때
```

#### 9.2 tools.py - 복합 조건 함수 추가
```python
def get_stocks_by_multiple_criteria(
    date: str, 
    criteria_list: List[Dict], 
    market: str = "KRX"
) -> Optional[List[str]]:
    """
    여러 조건을 동시에 만족하는 종목을 찾습니다.
    
    Args:
        date: 조회 날짜
        criteria_list: 조건 리스트 
            [
                {"type": "change_rate", "min_val": 5},  # 등락률 5% 이상
                {"type": "volume_change", "threshold": 300}  # 거래량 300% 이상
            ]
        market: 시장
    
    Returns:
        조건을 모두 만족하는 종목 리스트
    """
    try:
        all_stocks = set()
        first_criteria = True
        
        for criteria in criteria_list:
            if criteria["type"] == "change_rate":
                stocks = get_satisfied_stocks(
                    date, "change_rate", market, 
                    min_val=criteria.get("min_val"), 
                    max_val=criteria.get("max_val")
                )
            elif criteria["type"] == "volume_change":
                stocks = get_volume_change_stocks(
                    date, 
                    period=1, 
                    change_type="surge", 
                    threshold=criteria.get("threshold", 300),
                    market=market
                )
            # ... 기타 조건들
            
            if stocks:
                stock_set = set(stocks)
                if first_criteria:
                    all_stocks = stock_set
                    first_criteria = False
                else:
                    all_stocks = all_stocks.intersection(stock_set)
            else:
                return []  # 하나라도 조건 만족 종목이 없으면 빈 리스트
        
        return list(all_stocks)
        
    except Exception as e:
        print(f"복합 조건 검색 오류: {e}")
        return None
```

## 우선순위 구현 계획

### Phase 1 (긴급) - 기본 기능 수정
1. **개수 인식 문제** (Q1, Q2, Q4) - 가장 많이 발생하는 문제
2. **price_type None 오류** (Q4, Q9) - 시스템 오류 수정
3. **KOSPI 지수 질문** (Q3) - 자주 질문되는 기능

### Phase 2 (중요) - 성능 개선  
4. **무한로딩 문제** (Q7, Q8, Q13, Q14, Q15, Q19) - 사용자 경험 개선
5. **ticker 처리 문제** (Q17, Q18) - 개별 종목 질문 기능 개선

### Phase 3 (향후) - 고급 기능
6. **거래대금 질문** (Q5) - 시장 분석 기능
7. **가장 비싼 종목 질문** (Q6) - 극값 분석 기능  
8. **이동평균 돌파 질문** (Q16) - 기술적 분석 기능
9. **복합 조건 질문** (Q8) - 고급 필터링 기능

## 테스트 케이스

각 수정 사항에 대해 다음 테스트 케이스들을 검증해야 합니다:

```python
# 개수 인식 테스트
test_cases = [
    "2025-06-23에 상승한 종목은 몇 개인가?",
    "2025-01-20에서 KOSPI에서 상승률 높은 종목 5개는?",
    "2024-07-30 KOSPI 시장에서 상승한 종목 수는?",
]

# KOSPI 지수 테스트  
index_test_cases = [
    "2024-07-15 KOSPI 지수는?",
    "어제 코스닥 지수는?",
]

# 복합 조건 테스트
complex_test_cases = [
    "2024-08-30에 등락률이 +5% 이상이면서 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘",
]
```

## 결론

위 수정 방안들을 단계적으로 구현하면 `exam.md`에서 확인된 모든 문제점들이 해결될 것으로 예상됩니다. 특히 개수 인식 문제와 price_type None 오류는 가장 우선적으로 수정해야 할 핵심 이슈입니다.