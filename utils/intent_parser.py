import os
import re
import json
import requests
from datetime import datetime, timedelta
from typing import Tuple, Dict, Optional
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

from .state import AgentState
from .tools import get_n_business_days_ago

class CompletionExecutor:
    """CLOVA Studio 파인튜닝 모델 호출을 위한 클래스"""
    def __init__(self, host, api_key, request_id, task_id):
        self._host = host
        self._api_key = api_key
        self._request_id = request_id
        self._task_id = task_id

    def execute(self, completion_request):
        """파인튜닝된 모델에 요청을 보내고 응답을 받는 메소드"""
        headers = {
            'Authorization': self._api_key,
            'X-NCP-CLOVASTUDIO-REQUEST-ID': self._request_id,
            'Content-Type': 'application/json; charset=utf-8',
            'Accept': 'application/json'  # streaming 대신 일반 JSON 응답
        }

        try:
            response = requests.post(
                f"{self._host}/v2/tasks/{self._task_id}/chat-completions",
                headers=headers, 
                json=completion_request,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ CLOVA Studio API 호출 실패: {e}")
            return None

def fix_cross_type_by_keywords(user_query: str, cross_type: str) -> str:
    """사용자 질문에서 골든크로스/데드크로스 키워드를 기반으로 cross_type을 보정"""
    if "골든크로스" in user_query and "데드크로스" not in user_query:
        return "golden"
    elif "데드크로스" in user_query and "골든크로스" not in user_query:
        return "dead"
    return cross_type

# ----------------------------LLM 설정----------------------------
def get_clova_llm():
    """ CLOVA Studio 파인튜닝 모델 인스턴스 생성 """
    return CompletionExecutor(
        host='https://clovastudio.stream.ntruss.com',
        api_key=f'Bearer {os.getenv("CLOVA_API_KEY")}',
        request_id=os.getenv("CLOVA_REQUEST_ID", "765622ca5f7b4d5abcd78de9cacea0df"),
        task_id="hayk2i59"  # 파인튜닝된 모델 ID
    )
    
# ----------------------------LLM 이용 날짜 계산----------------------------
def calculate_date_with_llm(user_query: str) -> str:
    """ LLM을 사용하여 사용자 질문에서 날짜 추출하고 계산 """
    # 기존 코드에 비해 단순화 함

    print(f"🤖 LLM 에게 날짜 계산 요청: '{user_query}'")
    llm = get_clova_llm()
    
    prompt = f"""사용자 질문 '{user_query}'에서 날짜를 찾아서 YYYY-MM-DD 형식으로 알려줘. '오늘'은 {datetime.now().strftime('%Y-%m-%d')}이야. 없으면 '없음'이라고만 답해."""
    
    request_data = {
        'messages': [{"role": "user", "content": prompt}],
        'topP': 0.8,
        'topK': 0,
        'maxTokens': 100,
        'temperature': 0.1,
        'repeatPenalty': 1,
        'stopBefore': [],
        'includeAiFilters': False
    }
    
    response = llm.execute(request_data)
    if response and 'result' in response and 'message' in response['result']:
        extracted_date = response['result']['message']['content'].strip()
        
        # YYYY-MM-DD 형식인지 간단히 확인
        if re.match(r'\d{4}-\d{2}-\d{2}', extracted_date):
            print(f"🤖 LLM이 계산한 날짜: {extracted_date}")
            return extracted_date
    
    return "없음"

# ----------------------------LLM 이용 의도 분석----------------------------
def parse_intent_with_llm(user_query: str) -> dict:
    """ LLM을 사용하여 사용자 질문에서 의도와 엔티티 추출 """
    
    intent_extraction_prompt = f"""
    당신은 사용자의 자연어 질문을 분석하여 주식 정보 조회에 필요한 데이터를 추출하는 금융 전문 AI 어시스턴트입니다.

    ## 주요 임무
    사용자 질문을 분석하여 아래 JSON 형식에 맞춰 '의도(intent)'와 '핵심 정보(entities)'를 추출하세요.

    ## 참고 정보
    - **오늘 날짜**: {datetime.now().strftime('%Y-%m-%d')}
    - **주요 회사 티커 정보 (별칭 포함)**: 
    {{
        "삼성전자": "005930", "삼전": "005930",
        "SK하이닉스": "000660", "하이닉스": "000660",
        "LG에너지솔루션": "373220", "엔솔": "373220",
        "현대차": "005380", "현대자동차": "005380",
        "NAVER": "035420", "네이버": "035420",
        "카카오": "035720",
        "셀트리온": "068270"
    }}

    ## 추출할 '의도(intent)' 종류
    - `get_stock_count`: 특정 조건을 만족하는 종목의 개수를 물어볼 때 ("몇 개", "몇개", "개수", "수", "n개")
    - `get_market_index`: 시장 지수(KOSPI, KOSDAQ 지수)를 물어볼 때 ("KOSPI 지수", "코스피 지수", "KOSDAQ 지수", "코스닥 지수")
    - `get_market_trading_amount`: 전체 시장의 거래대금 합계를 물어볼 때 ("거래대금", "전체 거래대금", "시장 거래대금")
    - `get_extreme_stock`: "가장 비싼", "가장 싼", "최고가", "최저가" 등 극값 종목을 물어볼 때
    - `get_stocks_by_multiple_criteria`: 여러 조건을 동시에 만족하는 종목을 찾을 때 ("이면서", "그리고", "동시에", "모두 만족")
    - `get_stock_price`: 특정 종목의 시가, 종가, 고가, 저가, 등락률, 거래량 등 개별 가격 정보를 물어볼 때
    - `get_top_volume_stocks`: 특정일의 거래량 상위 종목을 물어볼 때
    - `get_volume_change_stocks`: 전일 대비 거래량 급증 종목을 물어볼 때
    - `get_stocks_by_criteria`: 가격, 거래량, 등락률 등 특정 조건을 만족하는 모든 종목을 찾을 때 
      ※ 주의: "상승한", "하락한", "증가한" 등의 키워드가 있을 경우 자동으로 criteria_price_type을 설정
      - "상승한" → criteria_price_type: "change_rate", min_val: 0
      - "하락한" → criteria_price_type: "change_rate", max_val: 0  
      - "거래량이 N 이상" → criteria_price_type: "volume", min_val: N
    - `get_rsi_stocks`: RSI 지표(과매수/과매도)에 따른 종목을 찾을 때
    - `get_moving_average_break`: 이동평균선 돌파 종목을 물어볼 때 (키워드: "이동평균보다", "이평보다", "평균보다", "MA보다")
    - `get_bollinger_band_touch`: 볼린저 밴드 상단/하단 터치 종목을 물어볼 때
    - `detect_moving_average_cross`: 골든크로스 또는 데드크로스 발생 종목이나 발생 횟수를 물어볼 때
    - `today_news`: 오늘 또는 금일의 뉴스를 요청할 때 ("오늘 뉴스", "금일 소식")
    - `stock_news`: 특정 종목의 뉴스를 요청할 때 ("삼성전자 뉴스", "카카오 관련 소식")
    - `category_news`: 특정 분야/업종의 뉴스를 요청할 때 ("반도체 뉴스", "바이오 관련 소식", "자동차 업계 뉴스")
    - `general_question`: 위 의도에 해당하지 않거나 분석이 불가능한 모든 일반 질문

    ## 추출할 '핵심 정보(entities)' 필드 설명
    - `company_name`: (String) 회사 이름. 없으면 "없음".
    - `ticker`: (String) 주식 티커. 없으면 "없음".
    - `market`: (String) "KOSPI", "KOSDAQ", "KRX" 중 하나. 명시적 언급 없으면 "KRX".
    - `price_type`: (String) `get_stock_price` 의도일 때만 사용. "open", "high", "low", "close", "volume", "change_rate" 중 하나. 언급 없으면 "close".
    - `count_requested`: (Boolean) 개수를 요청하는지 여부. "몇 개", "몇개", "개수", "수", "n개" 키워드 포함 시 true
    - `specific_count`: (Number) 특정 개수 요청 시 해당 숫자 (예: "5개" → 5, "10개" → 10)
    - `index_type`: (String) "KOSPI" 또는 "KOSDAQ" 지수 요청 시 사용
    - `extreme_type`: (String) "highest" (가장 높은) 또는 "lowest" (가장 낮은). "비싼/최고가" → "highest", "싼/최저가" → "lowest"
    - `extreme_criteria`: (String) 극값 기준 ("price", "volume", "change_rate" 등)
    - `criteria_list`: (Array) 복합 조건 리스트. 예: [{{"type": "change_rate", "min_val": 5}}, {{"type": "volume_change", "threshold": 300}}]
    - `output_format`: (String) 사용자가 원하는 출력 형태를 판단.
        - "simple": 종목 이름만 반환 (예: "삼성전자, LG전자, 현대차")
        - "detailed": 상세 정보 포함 반환 (예: "삼성전자(종가:70,000원, 상단:68,000원, 비율:102.9%)")
        - 판단 기준 (우선순위 순):
          1. **강제 simple**: "알려줘", "뭐야", "어떤 종목", "리스트", "목록" → 무조건 "simple" (다른 키워드 무시)
          2. **강제 detailed**: "자세히", "상세히", "정확한 정보", "구체적으로" → "detailed"
          3. 애매한 경우: 기본값 "simple"
        - 중요: 수치나 조건이 포함되어도 "알려줘" 등이 있으면 반드시 "simple"
    - `parameters`: (Object) 추가 조건이 있을 경우 사용. 없으면 빈 객체(`{{}}`).
        - `rsi_threshold`: (Number) RSI 기준값.
        - `rsi_condition`: (String) "overbought" 또는 "oversold".
        - `threshold_percent`: (Number) `get_volume_change_stocks` 의도일 때만 사용. 거래량 증가율 기준 (예: 300 = 300% 증가).
        - `period`: (Number) 이동평균선 또는 볼린저밴드 기간. 언급 없으면 20.
        - `band_type`: (String) `get_bollinger_band_touch` 의도일 때만 사용. "upper" 또는 "lower". 언급 없으면 "upper".
        - `change_type`: (String) `get_volume_change_stocks` 의도일 때만 사용. "surge" (급등/증가), "plunge" (급락/감소), "both" (모두). "증가/급증/늘어남" → "surge", "감소/급락/줄어듦" → "plunge", 명시 없으면 "surge".
        - `threshold`: (Number) 돌파 또는 터치 기준값.
        - `start_date`: (String) `detect_moving_average_cross` 의도일 때만 사용. 분석 시작 날짜 (YYYY-MM-DD).
        - `end_date`: (String) `detect_moving_average_cross` 의도일 때만 사용. 분석 종료 날짜 (YYYY-MM-DD).
        - `short_period`: (Number) `detect_moving_average_cross` 의도일 때만 사용. 단기 이동평균 기간. 언급 없으면 5.
        - `long_period`: (Number) `detect_moving_average_cross` 의도일 때만 사용. 장기 이동평균 기간. 언급 없으면 20.
        - `cross_type`: (String) `detect_moving_average_cross` 의도일 때만 사용. "golden" (골든크로스), "dead" (데드크로스), "both" (모두). 
          중요: 사용자가 "골든크로스"라고 명시하면 반드시 "golden", "데드크로스"라고 명시하면 반드시 "dead"로 설정. 언급 없으면 "both".
        - `criteria_price_type`: (String) `get_stocks_by_criteria` 의도일 때만 사용. 조건 기준 ("open", "high", "low", "close", "volume", "change_rate").
        - `min_val`: (Number) `get_stocks_by_criteria` 의도일 때만 사용. 최소값 조건 (예: "10만원 이상" → 100000, "5% 이상" → 5).
        - `max_val`: (Number) `get_stocks_by_criteria` 의도일 때만 사용. 최대값 조건 (예: "20만원 이하" → 200000, "-10% 이하" → -10).
        - `category_keyword`: (String) `category_news` 의도일 때만 사용. 뉴스 분야 키워드 ("반도체", "바이오", "자동차", "금융", "IT" 등).
        
    ## 중요: "이상/이하" 키워드 처리 규칙
    - "X 이상": min_val에 X 값 저장
    - "X 이하": max_val에 X 값 저장  
    - "X 이상 Y 이하": min_val에 X, max_val에 Y 저장
    - 예시: "등락률이 -10% 이하" → max_val: -10 (min_val: null)

    ## 출력 형식 (가장 중요)
    - **반드시 JSON 형식으로만 응답해야 합니다.**
    - **설명이나 추가 텍스트 없이 JSON 객체만 출력하세요.**

    ## 이제 실제 질문을 분석하세요
    **질문**: {user_query}
    **분석 결과**:
    """
    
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
        elif any(keyword in user_query for keyword in ['거래대금', '전체 거래대금', '시장 거래대금']):
            return "get_market_trading_amount"
        elif any(keyword in user_query for keyword in ['가장 비싼', '가장 싼', '최고가', '최저가', '가장 높은', '가장 낮은']):
            return "get_extreme_stock"
        elif any(keyword in user_query for keyword in ['이면서', '그리고', '동시에', '모두 만족']) and ('이상' in user_query or '이하' in user_query):
            return "get_stocks_by_multiple_criteria"
        elif any(keyword in user_query for keyword in ['증가한', '급증한', '늘어난', '오른']):
            return "get_volume_change_stocks"
        elif any(keyword in user_query for keyword in ['반도체', '바이오', '자동차', '금융', 'IT', '화학', '철강', '에너지']) and any(keyword in user_query for keyword in ['뉴스', '소식', '관련']):
            return "category_news"
        return None

    # 키워드 기반 사전 판단 시도
    keyword_intent = determine_intent_by_keywords(user_query)
    if keyword_intent:
        print(f"🎯 키워드 기반 의도 판단: {keyword_intent}")

    try:
        llm = get_clova_llm()
        
        request_data = {
            'messages': [{"role": "user", "content": intent_extraction_prompt}],
            'topP': 0.8,
            'topK': 0,
            'maxTokens': 1000,
            'temperature': 0.1,
            'repeatPenalty': 1,
            'stopBefore': [],
            'includeAiFilters': False
        }
        
        response = llm.execute(request_data)
        if not response or 'result' not in response or 'message' not in response['result']:
            raise ValueError("LLM 응답 형식이 올바르지 않습니다.")
            
        response_content = response['result']['message']['content']
        
        print(f"🔍 LLM 응답 원본: {response_content}")

        # LLM 응답에서 JSON 부분 추출 (더 유연한 패턴 사용)
        json_match = re.search(r'\{[\s\S]*\}', response_content, re.DOTALL)
        if not json_match:
            print("❌ JSON 패턴 매칭 실패, 다른 방식으로 시도합니다.")
            # 백틱으로 감싸진 JSON 시도
            json_match = re.search(r'```json\s*(\{[\s\S]*?\})\s*```', response_content, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                raise ValueError("LLM 응답에서 JSON 객체를 찾을 수 없습니다.")
        else:
            json_str = json_match.group()
            
        print(f"🔍 추출된 JSON: {json_str}")

        parsed_info = json.loads(json_str)
        
        intent = parsed_info.get("intent", "general_question")
        entities = parsed_info.get("entities", {})

        # RSI 파라미터 추출 (entities 직접 또는 parameters 객체에서)
        rsi_threshold = entities.get("rsi_threshold")
        if rsi_threshold is None:
            rsi_threshold = entities.get("parameters", {}).get("rsi_threshold")
            
        rsi_condition = entities.get("rsi_condition")
        if rsi_condition is None:
            rsi_condition = entities.get("parameters", {}).get("rsi_condition")
            
        threshold_percent = entities.get("threshold_percent")
        if threshold_percent is None:
            threshold_percent = entities.get("parameters", {}).get("threshold_percent")
        
        band_type = entities.get("band_type")
        if band_type is None:
            band_type = entities.get("parameters", {}).get("band_type")
            
        output_format = entities.get("output_format")
        if output_format is None:
            output_format = entities.get("parameters", {}).get("output_format")
            
        change_type = entities.get("change_type")
        if change_type is None:
            change_type = entities.get("parameters", {}).get("change_type")
            
        volume_threshold = entities.get("volume_threshold")
        if volume_threshold is None:
            volume_threshold = entities.get("parameters", {}).get("volume_threshold")
            if volume_threshold is None:
                volume_threshold = entities.get("threshold_percent")
                if volume_threshold is None:
                    volume_threshold = entities.get("parameters", {}).get("threshold_percent")
        
        start_date = entities.get("start_date")
        if start_date is None:
            start_date = entities.get("parameters", {}).get("start_date")
        print(f"🔍 [DEBUG] parse_intent_with_llm - start_date: {start_date}")
            
        end_date = entities.get("end_date")
        if end_date is None:
            end_date = entities.get("parameters", {}).get("end_date")
        print(f"🔍 [DEBUG] parse_intent_with_llm - end_date: {end_date}")
            
        short_period = entities.get("short_period")
        if short_period is None:
            short_period = entities.get("parameters", {}).get("short_period")
            
        long_period = entities.get("long_period")
        if long_period is None:
            long_period = entities.get("parameters", {}).get("long_period")
            
        cross_type = entities.get("cross_type")
        if cross_type is None:
            cross_type = entities.get("parameters", {}).get("cross_type")
        
        # 키워드 기반 cross_type 보정
        original_cross_type = cross_type
        cross_type = fix_cross_type_by_keywords(user_query, cross_type)
        if original_cross_type != cross_type:
            print(f"🔧 [CROSS TYPE FIX] '{original_cross_type}' → '{cross_type}' (키워드 기반 보정 적용 - parse_intent_with_llm)")
        
        criteria_price_type = entities.get("criteria_price_type")
        if criteria_price_type is None:
            criteria_price_type = entities.get("parameters", {}).get("criteria_price_type")
            
        # 중요: min_val, max_val은 0일 수 있으므로 is None으로 체크
        min_val = entities.get("min_val")
        if min_val is None:
            min_val = entities.get("parameters", {}).get("min_val")
            
        max_val = entities.get("max_val")
        if max_val is None:
            max_val = entities.get("parameters", {}).get("max_val")
        
        # Phase 1 새로운 필드들 추출
        count_requested = entities.get("count_requested")
        if count_requested is None:
            count_requested = entities.get("parameters", {}).get("count_requested")
            
        specific_count = entities.get("specific_count")
        if specific_count is None:
            specific_count = entities.get("parameters", {}).get("specific_count")
            
        index_type = entities.get("index_type")
        if index_type is None:
            index_type = entities.get("parameters", {}).get("index_type")
        
        # Phase 3 새로운 필드들 추출
        extreme_type = entities.get("extreme_type")
        if extreme_type is None:
            extreme_type = entities.get("parameters", {}).get("extreme_type")
            
        extreme_criteria = entities.get("extreme_criteria")
        if extreme_criteria is None:
            extreme_criteria = entities.get("parameters", {}).get("extreme_criteria")
            
        criteria_list = entities.get("criteria_list")
        if criteria_list is None:
            criteria_list = entities.get("parameters", {}).get("criteria_list")
            
        category_keyword = entities.get("category_keyword")
        if category_keyword is None:
            category_keyword = entities.get("parameters", {}).get("category_keyword")
        
        # ✅ 확실한 output_format 결정 로직 (LLM 파싱 무관하게 동작)
        detailed_keywords = ['자세히', '상세히', '구체적으로', '정확한 정보', '세부']
        simple_keywords = ['알려줘', '뭐야', '어떤 종목', '리스트', '목록']
        
        # 1. detailed 키워드가 있으면 무조건 detailed
        if any(keyword in user_query for keyword in detailed_keywords):
            output_format = 'detailed'
        # 2. detailed 없고 simple 키워드만 있으면 simple
        elif any(keyword in user_query for keyword in simple_keywords):
            output_format = 'simple'
        # 3. 둘 다 없거나 LLM 파싱 실패시 기본값 simple
        else:
            output_format = 'simple'
        
        # Phase 1: 자동 추론 로직 추가
        # 1. 개수 인식 키워드 기반 intent 자동 판단
        count_keywords = ['몇 개', '몇개', '개수', '수는', '수?', '몇']
        frequency_keywords = ['몇번', '몇 번', '횟수', '회수', '번 발생']
        specific_count_pattern = r'(\d+)개'
        
        # 횟수 질문 처리 (크로스 분석에 특화)
        if any(keyword in user_query for keyword in frequency_keywords):
            if intent == "detect_moving_average_cross":
                count_requested = True
                output_format = 'count'  # 횟수만 반환하도록 설정
        
        # 개수 질문 처리 (종목 개수에 특화)
        if any(keyword in user_query for keyword in count_keywords) or re.search(specific_count_pattern, user_query):
            if intent == "get_stocks_by_criteria":
                intent = "get_stock_count"
                count_requested = True
                
                # 특정 개수 추출 (예: "5개")
                match = re.search(specific_count_pattern, user_query)
                if match:
                    specific_count = int(match.group(1))
        
        # 2. KOSPI/KOSDAQ 지수 키워드 기반 intent 자동 판단
        index_keywords = ['KOSPI 지수', '코스피 지수', 'KOSDAQ 지수', '코스닥 지수', '지수는', '지수?']
        if any(keyword in user_query for keyword in index_keywords):
            intent = "get_market_index"
            if any(keyword in user_query for keyword in ['KOSPI', '코스피']):
                index_type = "KOSPI"
            elif any(keyword in user_query for keyword in ['KOSDAQ', '코스닥']):
                index_type = "KOSDAQ"
            else:
                index_type = "KOSPI"  # 기본값
        
        # 3. get_stocks_by_criteria의 price_type 자동 추론
        if intent == "get_stocks_by_criteria" or intent == "get_stock_count":
            if not criteria_price_type:
                # 키워드 기반 자동 추론
                if any(keyword in user_query for keyword in ['상승한', '오른', '플러스', '상승']):
                    criteria_price_type = "change_rate"
                    if not min_val:
                        min_val = 0
                elif any(keyword in user_query for keyword in ['하락한', '내린', '마이너스', '하락']):
                    criteria_price_type = "change_rate"
                    if not max_val:
                        max_val = 0
                elif any(keyword in user_query for keyword in ['거래량이', '거래량']):
                    criteria_price_type = "volume"
                elif any(keyword in user_query for keyword in ['종가가', '가격이', '비싼', '싼']):
                    criteria_price_type = "close"
                else:
                    # 기본값 설정
                    criteria_price_type = "change_rate"
        
        # Phase 3: 키워드 우선순위 로직 적용
        if keyword_intent:
            intent = keyword_intent
        
        # Phase 3: 추가 자동 추론 로직
        # 4. 극값 종목 키워드 기반 intent 자동 판단
        if intent == "get_extreme_stock" or any(keyword in user_query for keyword in ['가장 비싼', '가장 싼', '최고가', '최저가']):
            intent = "get_extreme_stock"
            if any(keyword in user_query for keyword in ['비싼', '최고가', '높은']):
                extreme_type = "highest"
                extreme_criteria = "price"
            elif any(keyword in user_query for keyword in ['싼', '최저가', '낮은']):
                extreme_type = "lowest"
                extreme_criteria = "price"
            elif any(keyword in user_query for keyword in ['거래량']):
                extreme_criteria = "volume"
                extreme_type = "highest" if '많은' in user_query or '최대' in user_query else "lowest"
            elif any(keyword in user_query for keyword in ['등락률', '상승률', '하락률']):
                extreme_criteria = "change_rate"
                extreme_type = "highest" if '상승' in user_query else "lowest"
        
        # 5. 복합 조건 자동 추론
        if intent == "get_stocks_by_multiple_criteria" or any(keyword in user_query for keyword in ['이면서', '그리고', '동시에']):
            if ('이상' in user_query or '이하' in user_query) and len(re.findall(r'[0-9]+', user_query)) >= 2:
                intent = "get_stocks_by_multiple_criteria"
                # 간단한 복합 조건 파싱 (예: "등락률 5% 이상이면서 거래량 300% 이상")
                criteria_list = []
                
                # 등락률 조건 찾기
                change_rate_match = re.search(r'등락률.*?([0-9]+(?:\.[0-9]+)?)%?\s*이상', user_query)
                if change_rate_match:
                    criteria_list.append({
                        "type": "change_rate",
                        "min_val": float(change_rate_match.group(1))
                    })
                
                # 거래량 변화 조건 찾기
                volume_change_match = re.search(r'거래량.*?([0-9]+)%?\s*이상', user_query)
                if volume_change_match:
                    criteria_list.append({
                        "type": "volume_change", 
                        "threshold": int(volume_change_match.group(1))
                    })
        
        # 6. 분야별 뉴스 자동 추론
        category_keywords = {
            "반도체": ["반도체", "칩", "메모리", "시스템반도체"],
            "바이오": ["바이오", "제약", "의료", "헬스케어", "백신"],
            "자동차": ["자동차", "현대차", "기아", "전기차", "자율주행"],
            "금융": ["금융", "은행", "증권", "보험", "카드"],
            "IT": ["IT", "소프트웨어", "게임", "인터넷", "플랫폼"],
            "화학": ["화학", "석유화학", "정유", "배터리"],
            "철강": ["철강", "포스코", "제철", "스테인리스"],
            "에너지": ["에너지", "전력", "신재생", "태양광", "풍력"]
        }
        
        # LLM이 이미 category_keyword를 추출하지 못한 경우에만 자동 추론 실행
        if not category_keyword and (intent == "category_news" or any(keyword in user_query for keyword in ['뉴스', '소식']) and any(category in user_query for categories in category_keywords.values() for category in categories)):
            intent = "category_news"
            # 분야 키워드 추출
            for main_category, sub_keywords in category_keywords.items():
                if any(keyword in user_query for keyword in sub_keywords):
                    category_keyword = main_category
                    print(f"🔍 [DEBUG] 자동 추론으로 설정된 category_keyword: {category_keyword}")
                    break
        
        return {
            "intent": intent,
            "company_name": entities.get("company_name", "없음"),
            "ticker": entities.get("ticker", "없음"),
            "market": entities.get("market", "KRX"),
            "price_type": entities.get("price_type", "close"),
            "rsi_threshold": rsi_threshold,
            "rsi_condition": rsi_condition,
            "threshold_percent": threshold_percent,
            "band_type": band_type,
            "output_format": output_format,
            "change_type": change_type,
            "volume_threshold": volume_threshold,
            "start_date": start_date,
            "end_date": end_date,
            "short_period": short_period,
            "long_period": long_period,
            "cross_type": cross_type,
            "criteria_price_type": criteria_price_type,
            "min_val": min_val,
            "max_val": max_val,
            # Phase 1 새로운 필드들
            "count_requested": count_requested,
            "specific_count": specific_count,
            "index_type": index_type,
            # Phase 3 새로운 필드들
            "extreme_type": extreme_type,
            "extreme_criteria": extreme_criteria,
            "criteria_list": criteria_list,
            # 뉴스 관련 필드
            "category_keyword": category_keyword
        }
        
    except (json.JSONDecodeError, ValueError, KeyError) as e:
        print(f"❌ LLM 응답 파싱 실패: {e}. 재질문을 요청합니다.")
        return {
            "intent": "parsing_failed",
            "company_name": "없음",
            "ticker": "없음",
            "market": "KRX",
            "price_type": "close",
            "rsi_threshold": None,
            "rsi_condition": None,
            "threshold_percent": None,
            "band_type": None,
            "output_format": "simple",
            "change_type": None,
            "volume_threshold": None,
            "start_date": None,
            "end_date": None,
            "short_period": None,
            "long_period": None,
            "cross_type": None,
            "criteria_price_type": None,
            "min_val": None,
            "max_val": None,
            # Phase 1 새로운 필드들
            "count_requested": None,
            "specific_count": None,
            "index_type": None,
            # Phase 3 새로운 필드들
            "extreme_type": None,
            "extreme_criteria": None,
            "criteria_list": None
        }


def analyze_intent_node(state: AgentState) -> AgentState:
    """
    사용자의 질문(query)을 분석하여 의도(intent)와 필요한 정보(stock_name, date 등)를 파악합니다.
    더욱 안정적인 날짜 처리를 위해 정규표현식과 키워드를 먼저 확인합니다.
    """
    user_query = state['user_query']
    today = datetime.today()
    target_date = None

    # 1. 정규 표현식으로 YYYY-MM-DD 형식의 날짜를 먼저 찾습니다. (가장 우선순위)
    # -----------------------------------------------------------------
    date_pattern = r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})"
    match = re.search(date_pattern, user_query)

    if match:
        year, month, day = map(int, match.groups())
        target_date = f"{year:04d}-{month:02d}-{day:02d}"
        print(f"🔍 정규표현식으로 날짜 '{target_date}'를 찾았습니다.")
    # -----------------------------------------------------------------

    # 2. 정규 표현식으로 날짜를 못 찾았으면, 키워드를 확인합니다.
    # -----------------------------------------------------------------
    if target_date is None:
        if '어제' in user_query:
            target_date = (today - timedelta(days=1)).strftime('%Y-%m-%d')
            print(f"🔍 키워드 '어제'를 발견하여 날짜를 {target_date}로 설정합니다.")
        elif '오늘' in user_query:
            target_date = today.strftime('%Y-%m-%d')
            print(f"🔍 키워드 '오늘'을 발견하여 날짜를 {target_date}로 설정합니다.")
    # -----------------------------------------------------------------

    # 3. 위 방법으로도 날짜를 못 찾은 경우에만 LLM을 최후의 수단으로 사용합니다.
    if target_date is None:
        print(f"🤖 LLM 에게 날짜 계산 요청: '{user_query}'")
        try:
            target_date = calculate_date_with_llm(user_query)
            if target_date == "없음":
                target_date = today.strftime('%Y-%m-%d')
                print(f"⚠️ LLM이 날짜를 찾지 못했습니다. 오늘 날짜를 기본값으로 사용합니다: {target_date}")
        except Exception as e:
            print(f"⚠️ LLM 날짜 계산 실패 (오류: {e}). 오늘 날짜를 기본값으로 사용합니다.")
            target_date = today.strftime('%Y-%m-%d')

    # 4. 주식 이름 파싱 및 상태 업데이트
    try:
        parsed_json = parse_intent_with_llm(user_query)
        intent = parsed_json.get('intent')
        company_name = parsed_json.get('company_name')
        ticker = parsed_json.get('ticker')
        market = parsed_json.get('market', 'KRX')
        price_type = parsed_json.get('price_type', 'close')
        rsi_threshold = parsed_json.get('rsi_threshold')
        rsi_condition = parsed_json.get('rsi_condition')
        threshold_percent = parsed_json.get('threshold_percent')
        band_type = parsed_json.get('band_type')
        output_format = parsed_json.get('output_format', 'simple')
        change_type = parsed_json.get('change_type')
        volume_threshold = parsed_json.get('volume_threshold')
        start_date = parsed_json.get('start_date')
        end_date = parsed_json.get('end_date')
        
        print(f"🔍 [DEBUG] parsed_json keys: {list(parsed_json.keys())}")
        print(f"🔍 [DEBUG] start_date from parsed_json: {start_date}")
        print(f"🔍 [DEBUG] end_date from parsed_json: {end_date}")
        short_period = parsed_json.get('short_period')
        long_period = parsed_json.get('long_period')
        cross_type = parsed_json.get('cross_type')
        # 키워드 기반 cross_type 보정
        original_cross_type = cross_type
        cross_type = fix_cross_type_by_keywords(user_query, cross_type)
        if original_cross_type != cross_type:
            print(f"🔧 [CROSS TYPE FIX] '{original_cross_type}' → '{cross_type}' (키워드 기반 보정 적용 - analyze_intent_node)")
        criteria_price_type = parsed_json.get('criteria_price_type')
        min_val = parsed_json.get('min_val')
        max_val = parsed_json.get('max_val')
        
        # Phase 1 새로운 필드들 추출
        count_requested = parsed_json.get('count_requested')
        specific_count = parsed_json.get('specific_count')
        index_type = parsed_json.get('index_type')
        
        # Phase 3 새로운 필드들 추출
        extreme_type = parsed_json.get('extreme_type')
        extreme_criteria = parsed_json.get('extreme_criteria')
        criteria_list = parsed_json.get('criteria_list')
        
        # 뉴스 관련 필드 추출
        category_keyword = parsed_json.get('category_keyword')
        
        # criteria_list에서 min_val, max_val, criteria_price_type 추출
        if criteria_list and isinstance(criteria_list, list) and len(criteria_list) > 0:
            first_criteria = criteria_list[0]
            if isinstance(first_criteria, dict):
                # 첫 번째 criteria에서 값 추출
                if not criteria_price_type and first_criteria.get("type"):
                    criteria_price_type = first_criteria.get("type")
                if min_val is None and first_criteria.get("min_val") is not None:
                    min_val = first_criteria.get("min_val")
                if max_val is None and first_criteria.get("max_val") is not None:
                    max_val = first_criteria.get("max_val")
        
        # 상태 업데이트
        state.update({
            "intent": intent,
            "company_name": company_name,
            "ticker": ticker,
            "date": target_date,
            "market": market,
            "price_type": price_type,
            "rsi_threshold": rsi_threshold,
            "rsi_condition": rsi_condition,
            "threshold_percent": threshold_percent,
            "step": "intent_analyzed",
            "success": True,
            "band_type": band_type,
            "output_format": output_format,
            "change_type": change_type,
            "volume_threshold": volume_threshold,
            "start_date": start_date,
            "end_date": end_date,
            "short_period": short_period,
            "long_period": long_period,
            "cross_type": cross_type,
            "criteria_price_type": criteria_price_type,
            "min_val": min_val,
            "max_val": max_val,
            # Phase 1 새로운 필드들
            "count_requested": count_requested,
            "specific_count": specific_count,
            "index_type": index_type,
            # Phase 3 새로운 필드들
            "extreme_type": extreme_type,
            "extreme_criteria": extreme_criteria,
            "criteria_list": criteria_list,
            # 뉴스 관련 필드
            "category_keyword": category_keyword
        })
        
        print(f"🔍 [DEBUG] analyze_intent_node SUCCESS - start_date: {start_date}, end_date: {end_date}")
        print(f"🔍 [DEBUG] analyze_intent_node - state after update: start_date={state.get('start_date')}, end_date={state.get('end_date')}")
        print(f"🔍 [DEBUG] analyze_intent_node - 저장된 cross_type: {state.get('cross_type')}")
        
    except Exception as e:
        print(f"🚨 의도 분석 실패: {e}")
        print(f"🚨 [DEBUG] Exception에서 기본값 사용 - cross_type은 'both'로 설정됨")
        state.update({
            "intent": "general_question",
            "company_name": "없음",
            "ticker": "없음",
            "date": target_date,
            "market": "KRX",
            "price_type": "close",
            "rsi_threshold": None,
            "rsi_condition": None,
            "threshold_percent": None,
            "band_type": None,
            "output_format": "simple",
            "change_type": None,
            "volume_threshold": None,
            "start_date": None,
            "end_date": None,
            "short_period": None,
            "long_period": None,
            "cross_type": None,
            "criteria_price_type": None,
            "min_val": None,
            "max_val": None,
            # Phase 1 새로운 필드들
            "count_requested": None,
            "specific_count": None,
            "index_type": None,
            # Phase 3 새로운 필드들
            "extreme_type": None,
            "extreme_criteria": None,
            "criteria_list": None,
            # 뉴스 관련 필드
            "category_keyword": None,
            "step": "intent_analysis_failed",
            "success": False,
            "error_message": f"의도 분석 중 오류가 발생했습니다: {e}"
        })

    return state