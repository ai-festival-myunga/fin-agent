# Agent.py 개선 단계별 구현 계획

## 📋 **전체 구현 순서 개요**

1. **Phase 1: 핵심 인프라 구축** (주가 정보 확장 + 기술적 지표 기반)
2. **Phase 2: 복합 조건 검색** (Conditional Queries 대응)
3. **Phase 3: 신호 분석 확장** (Signal Queries 고도화)
4. **Phase 4: 시장 통계 및 최적화** (전체 완성도 향상)

---

## 🚀 **Phase 1: 핵심 인프라 구축**

### Step 1-0: 🔥 응답 형식 개선 (최우선 작업)
**목표**: 평가용 간결한 응답 모드 구현

**작업 내용**: 
1. **응답 모드 판단 함수 추가**
```python
def should_use_brief_response(user_query: str) -> bool:
    """평가용 간결한 응답이 필요한지 판단"""
    brief_indicators = [
        "은?", "는?", "가?",  # 질문 어미
        "얼마", "몇", "어떤",   # 간단한 사실 요구
        len(user_query) < 30,  # 짧은 질문
    ]
    
    # 부연설명 요구하는 패턴들
    detailed_indicators = [
        "분석", "설명", "어떻게", "왜", 
        "자세히", "상세히", "궁금"
    ]
    
    has_brief = any(indicator in user_query for indicator in brief_indicators if isinstance(indicator, str)) or len(user_query) < 30
    has_detailed = any(indicator in user_query for indicator in detailed_indicators)
    
    return has_brief and not has_detailed

def format_weekend_response(date: str, data_type: str = "데이터") -> str:
    """휴일 응답 포맷"""
    weekday = pd.to_datetime(date).weekday()
    if weekday == 5:
        return f"토요일 ({data_type} 없음)"
    elif weekday == 6:
        return f"일요일 ({data_type} 없음)"
    else:
        return None
```

2. **generate_response_node() 수정 (Line 804-894)**
```python
def generate_response_node(state: AgentState) -> AgentState:
    """최종 응답을 생성하는 노드"""
    print("✨ 3단계: 최종 답변 생성 중...")
    
    user_query = state["user_query"]
    intent = state["intent"]
    success = state["success"]
    
    # 🔥 NEW: 간결한 응답 모드 체크
    is_evaluation_mode = should_use_brief_response(user_query)
    
    if intent == "get_stock_price" and success:
        company_name = state["company_name"]
        date = state["date"]
        price = state["stock_price"]
        price_type = state.get("price_type", "close")
        
        if is_evaluation_mode:
            # 🎯 간결한 평가용 응답
            price_names = {
                "open": "시가", "high": "고가", 
                "low": "저가", "close": "종가"
            }
            
            # 휴일 체크
            weekend_response = format_weekend_response(date, f"{price_names.get(price_type, '종가')} 데이터")
            if weekend_response:
                final_answer = weekend_response
            else:
                final_answer = f"{price:,.0f}원"
        else:
            # 기존 친절한 응답
            from datetime import datetime
            date_obj = datetime.strptime(date, '%Y-%m-%d')
            formatted_date = date_obj.strftime('%Y년 %m월 %d일')
            final_answer = f"네. {formatted_date} {company_name}의 종가는 {price:,.0f}원이었습니다."
        
        state.update({
            "final_answer": final_answer,
            "step": "response_generated"
        })
        return state
    
    # 다른 응답 타입들도 비슷하게 수정...
```

---

### Step 1-1: 의존성 라이브러리 추가
**목표**: 기술적 지표 계산을 위한 라이브러리 설치

**작업 내용**:
```bash
pip install pandas-ta numpy
# 또는 TA-Lib 설치 (복잡하지만 더 많은 기능)
# pip install TA-Lib
```

**파일 수정**: `agent.py` 상단 import 섹션
```python
import pandas_ta as ta  # 기술적 지표 라이브러리
import numpy as np
```

---

### Step 1-2: AgentState 확장
**목표**: 새로운 데이터 타입들을 지원하도록 상태 구조 확장

**작업 내용**: `AgentState` 클래스 수정
```python
class AgentState(TypedDict):
    # 기존 필드들...
    
    # 새로 추가할 필드들
    price_type: str  # "시가", "고가", "저가", "종가", "등락률" 
    condition_type: str  # "price_range", "change_rate", "volume_absolute", "rsi", "bollinger" 등
    price_min: Optional[float]  # 가격 범위 검색용
    price_max: Optional[float]
    change_rate_min: Optional[float]  # 등락률 조건
    change_rate_max: Optional[float]
    volume_absolute_min: Optional[int]  # 절대 거래량 조건
    rsi_threshold: Optional[float]  # RSI 임계값
    rsi_condition: Optional[str]  # "overbought", "oversold"
    
    # 결과 저장용
    stock_data: Optional[Dict[str, Any]]  # 상세 주가 정보 (OHLCV + 지표)
    filtered_stocks: Optional[List[str]]  # 조건 만족 종목들
    market_stats: Optional[Dict[str, Any]]  # 시장 통계 정보
```

---

### Step 1-3: 확장된 주가 정보 조회 함수 구현
**목표**: 종가뿐만 아니라 시가, 고가, 저가, 등락률까지 조회

**새 함수**: `get_stock_ohlcv_data()`
```python
def get_stock_ohlcv_data(ticker: str, date: str) -> Optional[Dict[str, Any]]:
    """종목의 OHLCV와 등락률 정보를 조회"""
    try:
        # pykrx로 먼저 시도
        ticker_num = ticker.split('.')[0]
        date_str = pd.to_datetime(date).strftime('%Y%m%d')
        
        # 전날 데이터도 함께 조회 (등락률 계산용)
        prev_date = pd.to_datetime(date) - pd.Timedelta(days=1)
        while prev_date.weekday() >= 5:
            prev_date = prev_date - pd.Timedelta(days=1)
        prev_date_str = prev_date.strftime('%Y%m%d')
        
        # 시장 구분 (KS/KQ)
        market = "KOSPI" if ticker.endswith('.KS') else "KOSDAQ"
        
        # 현재 날짜 데이터
        current_df = stock.get_market_ohlcv_by_ticker(date_str, market=market)
        if ticker_num not in current_df.index:
            return None
            
        # 전날 데이터 (등락률 계산용)
        prev_df = stock.get_market_ohlcv_by_ticker(prev_date_str, market=market)
        
        current_data = current_df.loc[ticker_num]
        
        # 등락률 계산
        change_rate = 0.0
        if ticker_num in prev_df.index:
            prev_close = prev_df.loc[ticker_num, '종가']
            if prev_close > 0:
                change_rate = ((current_data['종가'] - prev_close) / prev_close) * 100
        
        # 휴일/주말 처리 메시지
        weekday = pd.to_datetime(date).weekday()
        weekend_msg = None
        if weekday >= 5:
            weekend_msg = f"{'토요일' if weekday == 5 else '일요일'} (데이터 없음)"
        
        return {
            'ticker': ticker,
            'date': date,
            'company_name': stock.get_market_ticker_name(ticker_num),
            'open': current_data['시가'],
            'high': current_data['고가'], 
            'low': current_data['저가'],
            'close': current_data['종가'],
            'volume': current_data['거래량'],
            'change_rate': change_rate,
            'weekend_msg': weekend_msg
        }
        
    except Exception as e:
        # yfinance 백업 로직...
        return None
```

---

### Step 1-4: RSI 계산 및 과매수/과매도 감지 함수
**목표**: RSI 지표를 계산하고 조건에 맞는 종목 필터링

**새 함수**: `get_rsi_stocks()`
```python
def get_rsi_stocks(date: str, threshold: float, condition: str, market: str = "ALL") -> Tuple[Optional[List[str]], Optional[str]]:
    """RSI 조건을 만족하는 종목들 조회
    
    Args:
        date: 조회 날짜
        threshold: RSI 임계값 (70, 80, 20, 25 등)
        condition: "overbought" (>=threshold) 또는 "oversold" (<=threshold)
        market: "ALL", "KOSPI", "KOSDAQ"
    """
    try:
        # 30일간 데이터 필요 (RSI 계산용)
        end_date = pd.to_datetime(date)
        start_date = end_date - pd.Timedelta(days=50)  # 휴일 고려해서 여유있게
        
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        trading_dates = [d for d in date_range if d.weekday() < 5][-30:]  # 최근 30거래일
        
        result_stocks = []
        
        # 시장별 티커 리스트 조회
        target_date_str = end_date.strftime('%Y%m%d')
        
        if market == "ALL":
            kospi_df = stock.get_market_ohlcv_by_ticker(target_date_str, market="KOSPI")
            kosdaq_df = stock.get_market_ohlcv_by_ticker(target_date_str, market="KOSDAQ")
            all_tickers = list(kospi_df.index) + list(kosdaq_df.index)
        else:
            market_df = stock.get_market_ohlcv_by_ticker(target_date_str, market=market)
            all_tickers = list(market_df.index)
        
        # 각 종목별 RSI 계산 (병렬 처리 고려)
        for ticker in all_tickers[:100]:  # 처음엔 100개로 제한
            try:
                # 30일간 종가 데이터 수집
                close_prices = []
                for trading_date in trading_dates:
                    date_str = trading_date.strftime('%Y%m%d')
                    try:
                        if market == "ALL":
                            # KOSPI 먼저 시도
                            try:
                                df = stock.get_market_ohlcv_by_ticker(date_str, market="KOSPI")
                                if ticker in df.index:
                                    close_prices.append(df.loc[ticker, '종가'])
                                    continue
                            except:
                                pass
                            # KOSDAQ 시도
                            df = stock.get_market_ohlcv_by_ticker(date_str, market="KOSDAQ")
                        else:
                            df = stock.get_market_ohlcv_by_ticker(date_str, market=market)
                        
                        if ticker in df.index:
                            close_prices.append(df.loc[ticker, '종가'])
                    except:
                        continue
                
                if len(close_prices) >= 14:  # RSI 계산 최소 기간
                    # pandas_ta로 RSI 계산
                    prices_series = pd.Series(close_prices)
                    rsi_values = ta.rsi(prices_series, length=14)
                    current_rsi = rsi_values.iloc[-1]
                    
                    # 조건 확인
                    if condition == "overbought" and current_rsi >= threshold:
                        company_name = stock.get_market_ticker_name(ticker)
                        result_stocks.append(f"{company_name}(RSI:{current_rsi:.1f})")
                    elif condition == "oversold" and current_rsi <= threshold:
                        company_name = stock.get_market_ticker_name(ticker)
                        result_stocks.append(f"{company_name}(RSI:{current_rsi:.1f})")
                        
            except Exception as e:
                continue
        
        # RSI 기준으로 정렬
        if condition == "overbought":
            result_stocks.sort(key=lambda x: float(x.split('RSI:')[1].split(')')[0]), reverse=True)
        else:
            result_stocks.sort(key=lambda x: float(x.split('RSI:')[1].split(')')[0]))
        
        return result_stocks[:15], None  # 상위 15개만 반환
        
    except Exception as e:
        return None, f"RSI 분석 중 오류: {str(e)}"
```

---

### Step 1-5: 의도 분석 확장
**목표**: 새로운 질문 패턴들을 인식할 수 있도록 분석 로직 강화

**수정 함수**: `analyze_intent_simple()` 확장
```python
def analyze_intent_simple(user_query: str) -> Tuple[str, str, str, str, Optional[float], Dict[str, Any]]:
    """확장된 의도 분석"""
    user_query_lower = user_query.lower()
    
    # 새로운 리턴 타입: (intent, company_name, ticker, date, threshold_percent, extra_params)
    extra_params = {}
    
    # 기존 로직...
    date_to_check = calculate_date_with_llm(user_query)
    
    # 1. 주가 정보 확장 패턴 (시가, 고가, 저가, 등락률)
    price_patterns = {
        'open': [r'시가', r'시초가', r'장 시작', r'개장가'],
        'high': [r'고가', r'최고가', r'일중 최고'],
        'low': [r'저가', r'최저가', r'일중 최저'],
        'close': [r'종가', r'마감가', r'장 마감'],
        'change_rate': [r'등락률', r'변동률', r'상승률', r'하락률']
    }
    
    for price_type, patterns in price_patterns.items():
        for pattern in patterns:
            if re.search(pattern, user_query_lower):
                # 회사명 찾기
                for company_name, ticker in company_ticker_map.items():
                    if company_name in user_query_lower:
                        extra_params['price_type'] = price_type
                        return "get_stock_ohlcv", company_name, ticker, date_to_check, None, extra_params
    
    # 2. RSI 과매수/과매도 패턴
    rsi_patterns = [
        r'rsi.*?(\d+).*?이상.*?과매수',
        r'rsi.*?(\d+).*?이하.*?과매도',
        r'과매수.*?rsi.*?(\d+)',
        r'과매도.*?rsi.*?(\d+)',
    ]
    
    for pattern in rsi_patterns:
        match = re.search(pattern, user_query_lower)
        if match:
            threshold = float(match.group(1))
            condition = "overbought" if "과매수" in user_query_lower else "oversold"
            extra_params.update({
                'rsi_threshold': threshold,
                'rsi_condition': condition
            })
            return "get_rsi_stocks", "없음", "없음", date_to_check, None, extra_params
    
    # 3. 복합 조건 패턴 (등락률 + 거래량)
    complex_patterns = [
        r'등락률.*?([+-]?\d+(?:\.\d+)?)%.*?이상.*?거래량.*?(\d+(?:\.\d+)?)%.*?이상.*?증가',
        r'거래량.*?(\d+(?:\.\d+)?)%.*?이상.*?등락률.*?([+-]?\d+(?:\.\d+)?)%.*?이상'
    ]
    
    for pattern in complex_patterns:
        match = re.search(pattern, user_query_lower)
        if match:
            if "등락률" in pattern:
                change_rate, volume_rate = match.groups()
            else:
                volume_rate, change_rate = match.groups()
            
            extra_params.update({
                'change_rate_min': float(change_rate),
                'volume_change_min': float(volume_rate)
            })
            return "get_complex_condition_stocks", "없음", "없음", date_to_check, None, extra_params
    
    # 4. 가격 범위 패턴
    price_range_patterns = [
        r'종가.*?(\d+)만원.*?이상.*?(\d+)만원.*?이하',
        r'가격.*?(\d+)만원.*?(\d+)만원.*?사이',
        r'(\d+)만원.*?이상.*?(\d+)만원.*?이하'
    ]
    
    for pattern in price_range_patterns:
        match = re.search(pattern, user_query_lower)
        if match:
            min_price, max_price = match.groups()
            extra_params.update({
                'price_min': float(min_price) * 10000,
                'price_max': float(max_price) * 10000
            })
            return "get_price_range_stocks", "없음", "없음", date_to_check, None, extra_params
    
    # 기존 로직들...
    
    return "general_question", "없음", "없음", date_to_check, None, extra_params
```

---

### Step 1-6: 새로운 노드들 추가
**목표**: LangGraph에 새로운 기능들을 위한 노드들 추가

**새 노드 함수들**:
```python
def get_stock_ohlcv_node(state: AgentState) -> AgentState:
    """확장된 주가 정보 조회 노드"""
    print("📈 2단계: 상세 주가 정보 조회 중...")
    
    ticker = state["ticker"]
    date = state["date"]
    price_type = state.get("price_type", "close")
    
    stock_data = get_stock_ohlcv_data(ticker, date)
    
    if stock_data:
        # price_type에 따라 해당 가격 추출
        price_map = {
            'open': stock_data['open'],
            'high': stock_data['high'], 
            'low': stock_data['low'],
            'close': stock_data['close'],
            'change_rate': stock_data['change_rate']
        }
        
        state.update({
            "stock_data": stock_data,
            "stock_price": price_map.get(price_type, stock_data['close']),
            "success": True,
            "step": "stock_ohlcv_retrieved"
        })
    else:
        state.update({
            "error_message": f"주가 정보 조회 실패",
            "success": False,
            "step": "stock_ohlcv_failed"
        })
    
    return state

def get_rsi_stocks_node(state: AgentState) -> AgentState:
    """RSI 조건 종목 조회 노드"""
    print("📊 2단계: RSI 분석 중...")
    
    date = state["date"]
    threshold = state["rsi_threshold"] 
    condition = state["rsi_condition"]
    market = state["market"]
    
    rsi_stocks, error_message = get_rsi_stocks(date, threshold, condition, market)
    
    if rsi_stocks:
        state.update({
            "filtered_stocks": rsi_stocks,
            "success": True,
            "step": "rsi_stocks_retrieved"
        })
    else:
        state.update({
            "error_message": error_message,
            "success": False,
            "step": "rsi_stocks_failed"
        })
    
    return state

def get_complex_condition_node(state: AgentState) -> AgentState:
    """복합 조건 검색 노드"""
    print("📊 2단계: 복합 조건 분석 중...")
    
    # 구현 로직...
    # 등락률 + 거래량 복합 조건 처리
    
    return state

def get_price_range_node(state: AgentState) -> AgentState:
    """가격 범위 검색 노드"""
    print("📊 2단계: 가격 범위 검색 중...")
    
    # 구현 로직...
    # 지정된 가격 범위 내 종목들 필터링
    
    return state
```

---

### Step 1-7: 라우팅 로직 확장
**목표**: 새로운 의도들을 적절한 노드로 라우팅

**수정 함수**: `route_after_intent()` 확장
```python
def route_after_intent(state: AgentState) -> str:
    """확장된 라우팅 로직"""
    intent = state["intent"]
    
    if intent == "get_stock_ohlcv" and state["ticker"] != "없음" and state["date"] != "없음":
        return "get_stock_ohlcv"
    elif intent == "get_rsi_stocks" and state["date"] != "없음":
        return "get_rsi_stocks"
    elif intent == "get_complex_condition_stocks" and state["date"] != "없음":
        return "get_complex_condition"
    elif intent == "get_price_range_stocks" and state["date"] != "없음":
        return "get_price_range"
    # 기존 조건들...
    else:
        return "generate_response"
```

---

## 🔧 **Phase 2: 복합 조건 검색 완성**

### Step 2-1: 거래량 절대값 검색 구현
**목표**: "거래량이 1000만주 이상" 같은 절대값 기준 검색

**새 함수**: `get_volume_absolute_stocks()`
```python
def get_volume_absolute_stocks(date: str, min_volume: int, market: str = "ALL") -> Tuple[Optional[List[str]], Optional[str]]:
    """거래량 절대값 조건 종목 검색"""
    try:
        # 구현 로직
        # pykrx로 해당 날짜 모든 종목 거래량 조회
        # min_volume 이상인 종목들 필터링
        # 거래량 순으로 정렬하여 반환
        pass
    except Exception as e:
        return None, f"거래량 검색 중 오류: {str(e)}"
```

### Step 2-2: 등락률 범위 검색 구현
**목표**: "+10% 이상", "-5% 이하" 같은 등락률 조건 검색

### Step 2-3: 복합 조건 검색 고도화
**목표**: 여러 조건을 동시에 만족하는 종목 검색

---

## 📈 **Phase 3: 신호 분석 확장**

### Step 3-1: 볼린저 밴드 구현
**목표**: 볼린저 밴드 상단/하단 터치 종목 감지

**새 함수**: `get_bollinger_stocks()`
```python
def get_bollinger_stocks(date: str, band_type: str, market: str = "ALL") -> Tuple[Optional[List[str]], Optional[str]]:
    """볼린저 밴드 조건 종목 검색
    
    Args:
        band_type: "upper" (상단 터치) 또는 "lower" (하단 터치)
    """
    try:
        # 20일 이동평균과 표준편차 계산
        # 볼린저 밴드 = 이동평균 ± (2 * 표준편차)
        # 현재가가 밴드에 터치하는 종목들 찾기
        pass
    except Exception as e:
        return None, f"볼린저 밴드 분석 중 오류: {str(e)}"
```

### Step 3-2: 이동평균선 돌파 감지
**목표**: MA5, MA20, MA60 돌파 종목 찾기

### Step 3-3: 골든크로스/데드크로스 감지
**목표**: 이동평균선 교차 신호 감지

---

## 📊 **Phase 4: 시장 통계 및 최적화**

### Step 4-1: 시장 지수 조회 구현
**목표**: KOSPI, KOSDAQ 지수 값 조회

**새 함수**: `get_market_index()`
```python
def get_market_index(date: str, index_type: str) -> Optional[float]:
    """시장 지수 조회
    
    Args:
        index_type: "KOSPI", "KOSDAQ"
    """
    try:
        # pykrx.stock.get_index_ohlcv() 사용
        # 해당 날짜의 지수 종가 반환
        pass
    except Exception as e:
        return None
```

### Step 4-2: 시장 통계 정보 구현
**목표**: 전체 거래대금, 상승/하락 종목 수 등

### Step 4-3: 성능 최적화
**목표**: 데이터 캐싱, 병렬 처리 등

---

## 🎯 **구현 우선순위 및 예상 시간**

### **1주차 (Phase 1)**
- **Step 1-0: 🔥 응답 형식 개선 (0.5일) - 최우선**
- Step 1-1~1-3: 기본 인프라 (1일)
- Step 1-4: RSI 구현 (2일)  
- Step 1-5~1-7: 의도 분석 및 노드 추가 (1.5일)

### **2주차 (Phase 2)**
- Step 2-1~2-3: 복합 조건 검색 완성 (5일)

### **3주차 (Phase 3)**
- Step 3-1~3-3: 신호 분석 확장 (5일)

### **4주차 (Phase 4)**
- Step 4-1~4-3: 시장 통계 및 최적화 (5일)

---

## 🔍 **핵심 구현 고려사항**

### **데이터 처리 전략**
1. **pykrx 우선, yfinance 백업**: 한국 데이터는 pykrx가 더 정확
2. **캐싱 전략**: 같은 날짜 데이터 반복 조회 방지
3. **에러 핸들링**: 네트워크 오류, 휴일 처리 등

### **성능 최적화**
1. **병렬 처리**: 여러 종목 동시 분석
2. **메모리 관리**: 대용량 데이터 청크 단위 처리
3. **결과 제한**: 너무 많은 결과 시 상위 N개만 반환

### **확장성 고려**
1. **모듈화**: 각 기능별로 독립적인 함수 설계
2. **설정 가능**: 임계값, 기간 등을 쉽게 변경 가능
3. **테스트 용이성**: 각 함수별 단위 테스트 가능

### **사용자 경험**
1. **🔥 응답 모드 자동 선택**: 평가용 간결 응답 vs 일반 사용자용 상세 응답
2. **🔥 정확한 휴일 처리**: "토요일 (시가 데이터 없음)" 형태의 명확한 메시지
3. **명확한 응답**: 조건과 결과를 명확히 표시
4. **에러 메시지**: 실패 원인을 구체적으로 안내
5. **진행 상황**: 복잡한 분석 시 진행 상황 표시

### **🎯 평가 점수 예상 효과**
- **현재**: 30% 지원율 (기본 종가 조회만)
- **Step 1-0 완료 후**: 40% 지원율 (응답 형식 개선으로 기존 기능 점수 향상)
- **Phase 1 완료 후**: 65% 지원율 (주가 확장 + RSI)
- **Phase 2 완료 후**: 80% 지원율 (복합 조건 추가)
- **전체 완료 후**: 90% 이상 지원율

이 단계별 계획을 따라 구현하면 평가 질문셋의 **90% 이상**을 처리할 수 있을 것으로 예상됩니다.