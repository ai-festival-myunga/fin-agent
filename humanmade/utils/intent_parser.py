import os
import re
import json
from datetime import datetime, timedelta
import pandas as pd
from langchain_naver import ChatClovaX
from langchain_core.messages import HumanMessage

from .state import AgentState
from .tools import get_n_business_days_ago

# ----------------------------LLM 설정----------------------------
def get_clova_llm():
    """ CLOVA X 인스턴스 생성 """
    return ChatClovaX(
        api_key = os.getenv("CLOVA_API_KEY"),
        model="HCX-003",
        temperature=0.1
    )
    
# ----------------------------LLM 이용 날짜 계산----------------------------
def calculate_date_with_llm(user_query: str) -> str:
    """ LLM을 사용하여 사용자 질문에서 날짜 추출하고 계산 """
    # 기존 코드에 비해 단순화 함

    print(f"🤖 LLM 에게 날짜 계산 요청: '{user_query}'")
    llm = get_clova_llm()
    
    prompt = f"""사용자 질문 '{user_query}'에서 날짜를 찾아서 YYYY-MM-DD 형식으로 알려줘. '오늘'은 {datetime.now().strftime('%Y-%m-%d')}이야. 없으면 '없음'이라고만 답해."""
    response = llm.invoke([HumanMessage(content=prompt)])
    extracted_date = response.content.strip()
    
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
        "삼성전자": "005930.KS", "삼전": "005930.KS",
        "SK하이닉스": "000660.KS", "하이닉스": "000660.KS",
        "LG에너지솔루션": "373220.KS", "엔솔": "373220.KS",
        "현대차": "005380.KS", "현대자동차": "005380.KS",
        "NAVER": "035420.KS", "네이버": "035420.KS",
        "카카오": "035720.KS",
        "셀트리온": "068270.KS"
    }}

    ## 추출할 '의도(intent)' 종류
    - `get_stock_price`: 특정 종목의 시가, 종가, 고가, 저가, 등락률, 거래량 등 개별 가격 정보를 물어볼 때
    - `get_top_volume_stocks`: 특정일의 거래량 상위 종목을 물어볼 때
    - `get_volume_change_stocks`: 전일 대비 거래량 급증 종목을 물어볼 때
    - `get_rsi_stocks`: RSI 지표(과매수/과매도)에 따른 종목을 찾을 때
    - `general_question`: 위 의도에 해당하지 않거나 분석이 불가능한 모든 일반 질문

    ## 추출할 '핵심 정보(entities)' 필드 설명
    - `company_name`: (String) 회사 이름. 없으면 "없음".
    - `ticker`: (String) 주식 티커. 없으면 "없음".
    - `market`: (String) "KOSPI", "KOSDAQ", "KRX" 중 하나. 명시적 언급 없으면 "KRX".
    - `price_type`: (String) `get_stock_price` 의도일 때만 사용. "open", "high", "low", "close", "volume", "change_rate" 중 하나. 언급 없으면 "close".
    - `parameters`: (Object) 추가 조건이 있을 경우 사용. 없으면 빈 객체(`{{}}`).
        - `rsi_threshold`: (Number) RSI 기준값.
        - `rsi_condition`: (String) "overbought" 또는 "oversold".
        - `threshold_percent`: (Number) 거래량 증가율 기준.

    ## 출력 형식 (가장 중요)
    - **반드시 JSON 형식으로만 응답해야 합니다.**
    - **설명이나 추가 텍스트 없이 JSON 객체만 출력하세요.**

    ## 이제 실제 질문을 분석하세요
    **질문**: {user_query}
    **분석 결과**:
    """
    
    try:
        llm = get_clova_llm()
        response = llm.invoke([HumanMessage(content=intent_extraction_prompt)])
        response_content = response.content
        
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
        rsi_threshold = entities.get("rsi_threshold") or entities.get("parameters", {}).get("rsi_threshold")
        rsi_condition = entities.get("rsi_condition") or entities.get("parameters", {}).get("rsi_condition")
        threshold_percent = entities.get("threshold_percent") or entities.get("parameters", {}).get("threshold_percent")
        
        return {
            "intent": intent,
            "company_name": entities.get("company_name", "없음"),
            "ticker": entities.get("ticker", "없음"),
            "market": entities.get("market", "KRX"),
            "price_type": entities.get("price_type", "close"),
            "rsi_threshold": rsi_threshold,
            "rsi_condition": rsi_condition,
            "threshold_percent": threshold_percent,
        }
        
    except (json.JSONDecodeError, ValueError, KeyError) as e:
        print(f"❌ LLM 응답 파싱 실패: {e}. 일반 질문으로 처리합니다.")
        return {
            "intent": "general_question",
            "company_name": "없음",
            "ticker": "없음",
            "market": "KRX",
            "price_type": "close",
            "rsi_threshold": None,
            "rsi_condition": None,
            "threshold_percent": None,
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
            "success": True
        })
        
    except Exception as e:
        print(f"🚨 의도 분석 실패: {e}")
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
            "step": "intent_analysis_failed",
            "success": False,
            "error_message": f"의도 분석 중 오류가 발생했습니다: {e}"
        })

    return state


# def analyze_intent_node(state: AgentState) -> AgentState:
#     """ 사용자 질문의 의도와 엔티티를 분석하는 노드 """
    
#     user_query = state["user_query"]
    
#     date = calculate_date_with_llm(user_query)
#     if date == "없음":
#         date = datetime.now().strftime('%Y-%m-$d') # 날짜 없으면 오늘 날짜로
        
#     intent_extraction_prompt = f"""
#     당신은 사용자의 자연어 질문을 분석하여 주식 정보 조회에 필요한 데이터를 추출하는 금융 전문 AI 어시스턴트입니다.

#     ## 주요 임무
#     사용자 질문을 분석하여 아래 JSON 형식에 맞춰 '의도(intent)'와 '핵심 정보(entities)'를 추출하세요.

#     ## 참고 정보
#     - **오늘 날짜**: {datetime.now().strftime('%Y-%m-%d')}
#     - **주요 회사 티커 정보 (별칭 포함)**: 
#     {{
#         "삼성전자": "005930.KS", "삼전": "005930.KS",
#         "SK하이닉스": "000660.KS", "하이닉스": "000660.KS",
#         "LG에너지솔루션": "373220.KS", "엔솔": "373220.KS",
#         "현대차": "005380.KS", "현대자동차": "005380.KS",
#         "NAVER": "035420.KS", "네이버": "035420.KS",
#         "카카오": "035720.KS",
#         "셀트리온": "068270.KS"
#     }}

#     ## 추출할 '의도(intent)' 종류
#     - `get_stock_price`: 특정 종목의 시가, 종가, 고가, 저가, 등락률, 거래량 등 개별 가격 정보를 물어볼 때
#     - `get_top_volume_stocks`: 특정일의 거래량 상위 종목을 물어볼 때
#     - `get_volume_change_stocks`: 전일 대비 거래량 급증 종목을 물어볼 때
#     - `get_rsi_stocks`: RSI 지표(과매수/과매도)에 따른 종목을 찾을 때
#     - `general_question`: 위 의도에 해당하지 않거나 분석이 불가능한 모든 일반 질문

#     ## 추출할 '핵심 정보(entities)' 필드 설명
#     - `company_name`: (String) 회사 이름. 없으면 "없음".
#     - `ticker`: (String) 주식 티커. 없으면 "없음".
#     - `market`: (String) "KOSPI", "KOSDAQ", "KRX" 중 하나. 명시적 언급 없으면 "KRX".
#     - `price_type`: (String) `get_stock_price` 의도일 때만 사용. "open", "high", "low", "close", "volume", "change_rate" 중 하나. 언급 없으면 "close".
#     - `parameters`: (Object) 추가 조건이 있을 경우 사용. 없으면 빈 객체(`{{}}`).
#         - `rsi_threshold`: (Number) RSI 기준값.
#         - `rsi_condition`: (String) "overbought" 또는 "oversold".
#         - `threshold_percent`: (Number) 거래량 증가율 기준.

#     ## 출력 형식 (가장 중요)
#     - **반드시 JSON 형식으로만 응답해야 합니다.**
#     - **설명이나 추가 텍스트 없이 JSON 객체만 출력하세요.**

#     ---

#     ## 분석 예시 (Few-shot Examples)

#     **질문 1**: 어제 삼성전자 시가랑 종가 알려줘
#     **분석 결과 1**:
#     ```json
#     {{
#         "intent": "get_stock_price",
#         "entities": {{
#             "company_name": "삼성전자",
#             "ticker": "005930.KS",
#             "market": "KRX",
#             "price_type": "close",
#             "parameters": {{}}
#         }}
#     }}
#     ```

#     **질문2**: 오늘 코스닥에서 거래량 제일 많은 종목들 순서대로 보여줘.
#     **분석 결과 2**:
#     ```json
#     {{
#         "intent": "get_top_volume_stocks",
#         "entities": {{
#             "company_name": "없음",
#             "ticker": "없음",
#             "market": "KOSDAQ",
#             "price_type": "없음",
#             "parameters": {{}}
#         }}
#     }}
#     ```

#     **질문3**: 전일 대비 거래량이 300% 이상 오른 종목 뭐있어?
#     **분석결과 3**:
#     ```json
#     {{
#         "intent": "get_volume_change_stocks",
#         "entities": {{
#             "company_name": "없음",
#             "ticker": "없음",
#             "market": "KRX",
#             "price_type": "없음",
#             "parameters": {{
#                 "threshold_percent": 300
#             }}
#         }}
#     }}
#     ```

#     **질문4**: 코스피에서 RSI 25 이하 과매도 상태인 주식 찾아줘
#     **분석 결과4**:
#     ```json
#     {{
#         "intent": "get_rsi_stocks",
#         "entities": {{
#             "company_name": "없음",
#             "ticker": "없음",
#             "market": "KOSPI",
#             "price_type": "없음",
#             "parameters": {{
#                 "rsi_threshold": 25,
#                 "rsi_condition": "oversold"
#             }}
#         }}
#     }}
#     ```

#     **질문5**: 오늘 날씨 어때?
#     **분석 결과 5**:
#     ```json
#     {{
#         "intent": "general_question",
#         "entities": {{
#             "company_name": "없음",
#             "ticker": "없음",
#             "market": "KRX",
#             "price_type": "없음",
#             "parameters": {{}}
#         }}
#     }}
#     ```

#     ## 이제 실제 질문을 분석하세요
#     **질문**: {user_query}
#     **분석 결과**:
#     """

#     try:
#         llm = get_clova_llm()
#         response = llm.invoke([HumanMessage(content=intent_extraction_prompt)])
#         response_content = response.content

#         # LLM 응답에서 JSON 부분 추출
#         json_match = re.search(r'\{.*\}', response_content, re.DOTALL)
#         if not json_match:
#             raise ValueError("LLM 응답에서 JSON 객체를 찾을 수 없습니다.")

#         parsed_info = json.loads(json_match.group())
        
#         intent = parsed_info.get("intent", "general_question")
#         entities = parsed_info.get("entities", {})

#         # 상태 업데이트를 위한 변수 할당
#         company_name = entities.get("company_name", "없음")
#         ticker = entities.get("ticker", "없음")
#         market = entities.get("market", "KRX")
#         price_type = entities.get("price_type", "close")
#         parameters = entities.get("parameters", {})
        
#         # print(f"✅ 분석 완료 -> 의도: {intent}, 회사: {company_name}, 날짜: {date}, 시장: {market}, 파라미터: {parameters}")

#     except (json.JSONDecodeError, ValueError, KeyError) as e:
#         # print(f"❌ LLM 응답 파싱 실패: {e}. 일반 질문으로 처리합니다.")
#         intent = "general_question"
#         company_name, ticker, market, price_type, parameters = "없음", "없음", "KRX", "close", {}


#     # AgentState 객체의 필드에 맞게 추출된 정보를 업데이트
#     state.update({
#         "intent": intent,
#         "company_name": company_name,
#         "ticker": ticker,
#         "date": date,
#         "market": market,
#         "price_type": price_type,
#         # parameters 객체의 값들을 AgentState의 해당 필드에 매핑
#         "rsi_threshold": parameters.get("rsi_threshold"),
#         "rsi_condition": parameters.get("rsi_condition"),
#         "threshold_percent": parameters.get("threshold_percent"),
#         "step": "intent_analyzed",
#         # 의도 분석 단계 자체는 실패할 수 없으므로, 기본적으로 성공으로 설정
#         # (분석 불가 시 'general_question'으로 처리)
#         "success": True 
#     })
    
#     return state