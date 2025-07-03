import requests
import json
import yfinance as yf
import pandas as pd
import re
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

# --------------------------------------------------------------------------
# Tool: 주식 정보 조회 함수
# --------------------------------------------------------------------------
def get_stock_price_at_date(ticker, date):
    """
    지정된 티커와 날짜의 주식 종가를 가져옵니다.
    :param ticker: 주식 티커 (예: '005930.KS' for 삼성전자)
    :param date: 날짜 (YYYY-MM-DD 형식)
    :return: 해당 날짜의 종가 또는 None
    """
    try:
        stock_yf = yf.Ticker(ticker)
        hist = stock_yf.history(start=date, end=(pd.to_datetime(date) + pd.Timedelta(days=1)).strftime('%Y-%m-%d'))
        
        if not hist.empty:
            return hist['Close'].iloc[0]
        else:
            # 해당 날짜가 비거래일인 경우 가장 가까운 거래일 데이터 조회
            hist_before = stock_yf.history(end=date, period="5d")
            if not hist_before.empty:
                latest_price = hist_before['Close'].iloc[-1]
                latest_date = hist_before.index[-1].strftime('%Y-%m-%d')
                print(f"Info: {date}은 거래일이 아닙니다. 가장 가까운 거래일인 {latest_date}의 데이터를 사용합니다.")
                return latest_price
            return None
    except Exception as e:
        print(f"yfinance 오류 발생: {e}")
        return None

def get_stock_price(ticker, date):
    """
    호환성을 위한 래퍼 함수
    """
    return get_stock_price_at_date(ticker, date)

def get_top_volume_stocks(date, top_n=10):
    """
    yfinance를 사용하여 지정된 날짜의 거래량 상위 N개 종목을 가져옵니다.
    성능을 위해 주요 한국 종목들만 조회합니다.
    :param date: 날짜 (YYYY-MM-DD 형식)
    :param top_n: 상위 몇 개를 가져올지 (기본값: 10)
    :return: (종목 리스트, 에러 메시지)
    """
    try:
        # 미래 날짜 체크
        target_date = pd.to_datetime(date)
        today = pd.Timestamp.now()
        
        if target_date > today:
            return None, f"{date}는 미래 날짜입니다. 현재 날짜까지의 데이터만 조회 가능합니다."
        
        print(f"{date} 거래량 상위 종목을 조회 중입니다...")
        
        # 주요 한국 종목들 (KOSPI/KOSDAQ 대표 종목들)
        major_korean_stocks = {
            '005930.KS': '삼성전자',
            '000660.KS': 'SK하이닉스', 
            '035420.KS': 'NAVER',
            '051910.KS': 'LG화학',
            '006400.KS': '삼성SDI',
            '035720.KS': '카카오',
            '207940.KS': '삼성바이오로직스',
            '005380.KS': '현대차',
            '000270.KS': '기아',
            '068270.KS': '셀트리온',
            '003670.KS': '포스코홀딩스',
            '096770.KS': 'SK이노베이션',
            '323410.KS': '카카오뱅크',
            '017670.KS': 'SK텔레콤',
            '030200.KS': 'KT',
            '018260.KS': '삼성에스디에스',
            '066570.KS': 'LG전자',
            '003550.KS': 'LG',
            '012330.KS': '현대모비스',
            '028260.KS': '삼성물산',
            '105560.KS': 'KB금융',
            '055550.KS': '신한지주',
            '086790.KS': '하나금융지주',
            '032830.KS': '삼성생명',
            '010950.KS': 'S-Oil'
        }
        
        volume_data = []
        
        for ticker, name in major_korean_stocks.items():
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(start=target_date - timedelta(days=5), 
                                   end=target_date + timedelta(days=1))
                
                if not hist.empty:
                    hist.index = pd.to_datetime(hist.index.date)
                    
                    if target_date.date() in hist.index.date:
                        volume = hist.loc[hist.index.date == target_date.date(), 'Volume'].iloc[0]
                        volume_data.append({'Name': name, 'Volume': volume})
                    else:
                        # 가장 가까운 거래일 데이터 사용
                        past_data = hist[hist.index.date < target_date.date()]
                        if not past_data.empty:
                            latest_volume = past_data['Volume'].iloc[-1]
                            volume_data.append({'Name': name, 'Volume': latest_volume})
                            
            except Exception as e:
                continue
        
        if not volume_data:
            return None, f"{date}의 거래량 데이터를 찾을 수 없습니다."
        
        # 거래량 기준 정렬
        volume_df = pd.DataFrame(volume_data)
        volume_df = volume_df.sort_values(by='Volume', ascending=False).head(top_n)
        
        return volume_df['Name'].tolist(), None
        
    except Exception as e:
        return None, f"yfinance 오류 발생: {e}"

# --------------------------------------------------------------------------
# Agent Core Logic
# --------------------------------------------------------------------------
def call_clova_api(prompt, system_message="당신은 금융 정보를 쉽고 친절하게 설명해주는 AI 비서입니다."):
    """Naver ClovaX LLM API를 호출하는 함수"""

    api_url = "https://clovastudio.stream.ntruss.com/testapp/v1/chat-completions/HCX-003"
    
    headers = {
        "Authorization": f"Bearer {CLOVA_API_KEY}",
        "Content-Type": "application/json; charset=utf-8",
    }
    data = {
        "messages": [
            {"role": "system", "content": system_message},
            {"role": "user", "content": prompt}
        ],
        "maxTokens": 1000,
        "temperature": 0.1, # 일관된 답변을 위해 온도를 낮춤
        "topP": 0.8,
    }

    try:
        response = requests.post(api_url, headers=headers, data=json.dumps(data))
        response.raise_for_status()
        result = response.json()
        return result.get('result', {}).get('message', {}).get('content', 'No content found')
    except requests.exceptions.RequestException as e:
        return f"API 요청 중 오류 발생: {e}"
    except json.JSONDecodeError:
        return f"API 응답을 파싱하는 중 오류 발생: {response.text}"

def run_stock_agent(user_query: str):
    """
    사용자 질문을 처리하고, 필요시 도구를 사용한 후, LLM을 호출하여 최종 답변을 생성합니다.
    """
    # 1. LLM을 사용하여 사용자 질문의 의도와 필요한 정보(엔티티)를 추출
    intent_extraction_prompt = f"""
    사용자 질문의 의도를 파악하고, 주식 정보 조회에 필요한 정보를 추출해줘.

    **의도(intent) 종류:**
    - `get_stock_price`: 특정 종목의 종가를 물어보는 경우
    - `get_top_volume_stocks`: 거래량 상위 종목을 물어보는 경우
    - `general_question`: 위 경우에 해당하지 않는 일반적인 질문

    **추출할 정보:**
    - `회사명`: 예: 삼성전자 (사람들은 종종 줄여 말하곤 하니 감안해줘. 예: 삼전, 현차)
    - `주식 티커`: 예: 005930.KS (한국 주식 티커는 회사명 뒤에 '.KS' 또는 '.KQ'를 붙여야 함)
    - `날짜`: YYYY-MM-DD 형식

    만약 정보가 없다면 "없음"이라고 출력해줘.

    **질문:** "{user_query}"

    **추출 결과 (JSON 형식, '의도' 라는 키를 사용해야 함):**
    """
    system_message_extraction = "당신은 주어진 텍스트에서 사용자의 의도와 특정 정보를 정확하게 추출하는 AI입니다. 없는 정보는 '없음'으로 표시하세요."
    
    print("1단계: LLM을 통해 의도 및 정보 추출 중...")
    extracted_info_str = call_clova_api(intent_extraction_prompt, system_message_extraction)
    print(f"추출된 정보 (문자열): {extracted_info_str}")

    try:
        json_match = re.search(r'\{.*\}', extracted_info_str, re.DOTALL)
        if json_match:
            extracted_info = json.loads(json_match.group())
            # LLM이 '의도' 또는 '의도 종류' 키를 사용할 수 있으므로 둘 다 확인
            intent = extracted_info.get("의도") or extracted_info.get("의도 종류")
            company_name = extracted_info.get("회사명")
            ticker = extracted_info.get("주식 티커")
            date_to_check = extracted_info.get("날짜")
        else:
            raise json.JSONDecodeError("No JSON object found", extracted_info_str, 0)

    except (json.JSONDecodeError, AttributeError) as e:
        print(f"정보 추출 실패: {e}. 일반적인 답변으로 전환합니다.")
        return call_clova_api(user_query)

    # 2. 의도에 따라 적절한 도구 사용
    if intent == "get_stock_price" and ticker != "없음" and date_to_check != "없음":
        print(f"2단계: 도구 사용 - get_stock_price(ticker='{ticker}', date='{date_to_check}')")
        price = get_stock_price(ticker, date_to_check)
        
        if price is not None:
            fact = f"{company_name}의 {date_to_check} 기준 종가는 {price:,.0f}원입니다."
            final_prompt = f"다음 정보를 바탕으로 사용자의 질문에 대해 친절하고 상세하게 답변해 주세요.\n\n[정보]: {fact}\n\n[사용자 질문]: {user_query}"
            print("3단계: 최종 답변 생성 중...")
            return call_clova_api(final_prompt)
        else:
            fail_prompt = f"'{company_name}'({ticker})의 {date_to_check} 주가 정보를 조회하는 데 실패했습니다. 아마도 해당 날짜에 거래가 없었거나 티커가 잘못되었을 수 있습니다. 이 상황을 사용자에게 친절하게 설명해주세요."
            print("3단계: 주가 조회 실패에 대한 답변 생성 중...")
            return call_clova_api(fail_prompt)

    elif intent == "get_top_volume_stocks" and date_to_check != "없음":
        print(f"2단계: 도구 사용 - get_top_volume_stocks(date='{date_to_check}')")
        top_stocks, error_message = get_top_volume_stocks(date_to_check)

        if top_stocks:
            fact = f"{date_to_check} 기준 거래량 상위 10개 종목은 다음과 같습니다: {', '.join(top_stocks)}"
            final_prompt = f"다음 정보를 바탕으로 사용자의 질문에 대해 친절하고 상세하게 답변해 주세요.\n\n[정보]: {fact}\n\n[사용자 질문]: {user_query}"
            print("3단계: 최종 답변 생성 중...")
            return call_clova_api(final_prompt)
        else:
            fail_prompt = f"{date_to_check}의 거래량 상위 종목 조회에 실패했습니다. {error_message} 이 상황을 사용자에게 친절하게 설명해주세요."
            print("3단계: 거래량 조회 실패에 대한 답변 생성 중...")
            return call_clova_api(fail_prompt)

    else:
        print("2단계: 도구 미사용 - 일반적인 질문으로 처리합니다.")
        return call_clova_api(user_query)

# --------------------------------------------------------------------------
# Main Execution
# --------------------------------------------------------------------------
if __name__ == "__main__":
    load_dotenv()
    CLOVA_API_KEY = os.getenv('CLOVA_API_KEY')
    # --- 예시 질문 ---
    # user_question = "2020년 1월 2일 거래량 상위 10개 종목 알려줘"
    # user_question = "현대차의 2025년 6월 30일 종가는 얼마인가요?"
    # user_question = "SK하이닉스의 2024년 5월 11일 주가가 궁금해""
    # user_question = "오늘 날씨 어때그리고 현대차의 최신 뉴스는 뭐야?"
    user_question = input("무엇이 궁금하신가요?: ")

    print(f"사용자 질문: {user_question}")
    print("-" * 20)
    
    # 에이전트 실행
    final_answer = run_stock_agent(user_query=user_question)
    
    print("-" * 20)
    print(f"답변:\n{final_answer}")

