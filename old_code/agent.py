import yfinance as yf
import pandas as pd
import re
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from pykrx import stock
from typing import TypedDict, Literal, Optional, List, Tuple, Any
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph
from langchain_naver import ChatClovaX
import pandas_ta as ta  # 기술적 지표 라이브러리
import numpy as np
from typing import Tuple, Optional, List

# --------------------------------------------------------------------------
# State 정의
# --------------------------------------------------------------------------
class AgentState(TypedDict):
    """에이전트 상태 관리"""
    # 입력
    user_query: str
    
    # 의도 분석 결과
    intent: str
    company_name: str
    ticker: str
    date: str
    market: str  # "ALL", "KOSPI", "KOSDAQ"
    threshold_percent: Optional[float]  # TASK 2용 거래량 증가율 기준
    price_type: str  # "open", "close", "volume", "all" 중 하나
    
    # 새로 추가된 필드들
    condition_type: str  # "price_range", "change_rate", "volume_absolute", "rsi", "bollinger" 등
    price_min: Optional[float]  # 가격 범위 검색용
    price_max: Optional[float]
    change_rate_min: Optional[float]  # 등락률 조건
    change_rate_max: Optional[float]
    volume_absolute_min: Optional[int]  # 절대 거래량 조건
    rsi_threshold: Optional[float]  # RSI 임계값
    rsi_condition: Optional[str]  # "overbought", "oversold"
    
    # 데이터 조회 결과
    stock_price: Optional[float]
    open_price: Optional[float]  # 시가
    volume: Optional[int]        # 거래량
    top_stocks: Optional[List[str]]
    volume_change_stocks: Optional[List[str]]  # TASK 2용 거래량 변화 종목들
    error_message: Optional[str]
    
    # 새로 추가된 결과 필드들
    stock_data: Optional[dict]  # 상세 주가 정보 (OHLCV + 지표)
    filtered_stocks: Optional[List[str]]  # 조건 만족 종목들
    market_stats: Optional[dict]  # 시장 통계 정보
    
    # 최종 응답
    final_answer: str
    
    # 메타데이터
    step: str
    success: bool

# --------------------------------------------------------------------------
# LLM 설정
# --------------------------------------------------------------------------
def get_clova_llm():
    """CLOVA X LLM 인스턴스 생성"""
    # .env 파일의 CLOVA_API_KEY를 사용
    clova_api_key = os.getenv('CLOVA_API_KEY')
    
    # ChatClovaX는 api_key 파라미터로 직접 전달 가능
    return ChatClovaX(
        api_key=clova_api_key,
        model="HCX-003",
        temperature=0.1,
        max_tokens=1000,
        top_p=0.8
    )

# --------------------------------------------------------------------------
# 도구 함수들
# --------------------------------------------------------------------------
def format_weekend_response(date: str, data_type: str = "데이터") -> str:
    """휴일 응답 포맷"""
    weekday = pd.to_datetime(date).weekday()
    if weekday == 5:
        return f"토요일 ({data_type} 없음)"
    elif weekday == 6:
        return f"일요일 ({data_type} 없음)"
    else:
        return None

def calculate_date_with_llm(user_query: str) -> str:
    """LLM을 사용하여 사용자 질문에서 날짜를 추출하고 계산합니다. (영업일 기준 N일 전 지원, 공휴일 포함)"""
    # re를 항상 사용할 수 있도록 import를 함수 맨 위로 이동
    today = datetime.now()
    today_str = today.strftime('%Y년 %m월 %d일')
    today_weekday = today.strftime('%A')  # 영어 요일
    today_weekday_korean = ['월요일', '화요일', '수요일', '목요일', '금요일', '토요일', '일요일'][today.weekday()]
    today_iso = today.strftime('%Y-%m-%d')
    
    def get_n_business_days_ago(n: int, from_date: datetime = None) -> datetime:
        """from_date에서 n 영업일 전 날짜 반환 (주말+공휴일 제외)"""
        if from_date is None:
            from_date = datetime.now()
        # pykrx에서 해당 연도 휴장일(공휴일+임시휴장) 리스트 가져오기
        holidays = set()
        for y in range(from_date.year-1, from_date.year+1):
            try:
                holidays.update(stock.get_market_holidays(year=y))
            except:
                pass
        holidays = set(pd.to_datetime(list(holidays)).date)
        days = 0
        current = from_date
        while days < n:
            current -= timedelta(days=1)
            # 주말 또는 공휴일이면 건너뜀
            if current.weekday() >= 5:
                continue
            if current.date() in holidays:
                continue
            days += 1
        return current
    
    try:
        llm = get_clova_llm()
        # N일 전 패턴 추출
        n_days_ago_match = re.search(r'(\d+)일[\s]*전', user_query)
        n_days_ago = None
        if n_days_ago_match:
            n_days_ago = int(n_days_ago_match.group(1))
            business_day = get_n_business_days_ago(n_days_ago, today)
            business_day_str = business_day.strftime('%Y-%m-%d')
        else:
            business_day_str = None
        date_calculation_prompt = f"""오늘: {today_str} ({today_weekday_korean}, {today_iso})

**핵심 목표: 사용자 질문에서 날짜 표현을 찾아서 반드시 YYYY-MM-DD 형식으로 변환해주세요.**

**연도 표현 변환 규칙 (현재 연도: 2025):**
- "작년", "지난해" → 2024년
- "재작년", "제작년", "전전년" → 2023년  
- "올해", "금년", "이번년" → 2025년
- "내년", "다음해" → 2026년

**상대적 날짜 계산:**
- N일 전 = 오늘 날짜에서 N일을 빼기 (단, 주말과 공휴일은 건너뛰고 영업일 기준으로 계산)
- 저번주 X요일 = 지난주(이번주 -7일)의 해당 요일

**구체적인 계산 예시 (오늘 기준: {today_iso}):**
- "1일 전" → {(get_n_business_days_ago(1, today)).strftime('%Y-%m-%d')}
- "8일 전" → {(get_n_business_days_ago(8, today)).strftime('%Y-%m-%d')}
- "어제" → {(get_n_business_days_ago(1, today)).strftime('%Y-%m-%d')}
- "오늘" → {today_iso}

**주간 계산 예시:**
- "저번주 금요일" → 2025-07-04 - 7일 = 2025-06-27
- "저번주 화요일" → 2025-07-01 - 7일 = 2025-06-24

사용자 질문: "{user_query}"

**중요한 지시사항:**
1. 날짜 표현이 있으면 반드시 "최종결과: YYYY-MM-DD" 형식으로 답변
2. 날짜 표현이 없으면 "최종결과: 없음"으로 답변
3. 절대로 다른 형식으로 답변하지 마세요

**응답 예시:**
- "제작년 9월 11일" → "제작년은 2023년을 의미합니다. 최종결과: 2023-09-11"
- "작년 12월 25일" → "작년은 2024년을 의미합니다. 최종결과: 2024-12-25"
- "8일 전" → "8일 전 = {today_iso} 기준 영업일 8일 전 = 최종결과: {get_n_business_days_ago(8, today).strftime('%Y-%m-%d')}"
- "저번주 금요일" → "저번주 금요일 = 2025-07-04 - 7일 = 최종결과: 2025-06-27"

답변: """
        from langchain_core.messages import HumanMessage
        print(f"📅 LLM에게 날짜 계산 요청 중...")
        print(f"📅 입력 질문: '{user_query}'")
        print(f"📅 오늘 날짜 컨텍스트: {today_iso} ({today_weekday_korean})")
        # N일 전이면 LLM 호출 생략하고 직접 반환
        if n_days_ago is not None:
            print(f"📅 영업일(공휴일 포함) 기준 {n_days_ago}일 전: {business_day_str}")
            return business_day_str
        messages = [HumanMessage(content=date_calculation_prompt)]
        response = llm.invoke(messages)
        calculated_date = response.content.strip()
        print(f"📅 LLM 원본 응답: '{calculated_date}'")
        # 최종 결과 날짜 추출 시도
        
        final_patterns = [
            r'최종결과\s*:?\s*(\d{4}-\d{2}-\d{2})',
            r'결과\s*:?\s*(\d{4}-\d{2}-\d{2})',
            r'답변\s*:?\s*(\d{4}-\d{2}-\d{2})',
            r'따라서.*?(\d{4}-\d{2}-\d{2})',
            r'그러므로.*?(\d{4}-\d{2}-\d{2})'
        ]
        extracted_date = None
        for pattern in final_patterns:
            match = re.search(pattern, calculated_date, re.IGNORECASE)
            if match:
                extracted_date = match.group(1)
                print(f"📅 최종 결과 패턴으로 추출된 날짜: {extracted_date}")
                break
        if not extracted_date:
            all_dates = re.findall(r'(\d{4}-\d{2}-\d{2})', calculated_date)
            if all_dates:
                extracted_date = all_dates[-1]
                print(f"📅 마지막 날짜로 추출: {extracted_date}")
        if extracted_date:
            print(f"📅 최종 추출된 날짜: {extracted_date}")
            try:
                parsed_date = datetime.strptime(extracted_date, '%Y-%m-%d')
                print(f"📅 날짜 검증 성공: {extracted_date}")
                return extracted_date
            except ValueError:
                print(f"📅 날짜 형식 오류: {extracted_date}")
                return "없음"
        else:
            if "없음" in calculated_date:
                print(f"📅 날짜 표현 없음 감지")
                return "없음"
            print(f"📅 날짜 추출 실패: {calculated_date}")
            return "없음"
    except Exception as e:
        print(f"LLM 날짜 계산 오류: {e}")
        return "없음"

def get_stock_price_at_date(ticker: str, date: str) -> Optional[Tuple[float, float, int]]:
    """지정된 티커와 날짜의 주식 시가, 종가, 거래량을 가져옵니다."""
    try:
        target_date = pd.to_datetime(date)
        today = pd.Timestamp.now()
        
        # 미래 날짜인 경우 가장 최근 거래일 사용
        if target_date > today:
            print(f"Info: {date}는 미래 날짜입니다. 가장 최근 거래일 데이터를 사용합니다.")
            target_date = today
        
        # pykrx로 한국 주식 데이터 조회 시도
        if ticker.endswith('.KS') or ticker.endswith('.KQ'):
            try:
                ticker_num = ticker.split('.')[0]
                attempts = 0
                max_attempts = 10
                original_date = target_date
                while attempts < max_attempts:
                    date_str = target_date.strftime('%Y%m%d')
                    if target_date.weekday() >= 5:
                        target_date = target_date - pd.Timedelta(days=target_date.weekday()-4)
                        attempts += 1
                        continue
                    try:
                        if ticker.endswith('.KS'):
                            df = stock.get_market_ohlcv_by_ticker(date_str, market="KOSPI")
                        else:
                            df = stock.get_market_ohlcv_by_ticker(date_str, market="KOSDAQ")
                        if not df.empty and ticker_num in df.index:
                            open_price = df.loc[ticker_num, '시가']
                            close_price = df.loc[ticker_num, '종가']
                            volume = df.loc[ticker_num, '거래량']
                            if target_date.strftime('%Y-%m-%d') != date:
                                print(f"Info: {date}은 거래일이 아닙니다. 가장 가까운 거래일인 {target_date.strftime('%Y-%m-%d')}의 데이터를 사용합니다.")
                            return float(open_price), float(close_price), int(volume)
                    except Exception as e:
                        pass
                    target_date = target_date - pd.Timedelta(days=1)
                    attempts += 1
                print(f"pykrx에서 {ticker} 데이터를 찾을 수 없습니다. yfinance로 대체합니다.")
            except Exception as e:
                print(f"pykrx 조회 실패: {e}. yfinance로 대체합니다.")
        # yfinance로 조회
        stock_yf = yf.Ticker(ticker)
        if pd.to_datetime(date) > today:
            hist = stock_yf.history(period="5d")
        else:
            hist = stock_yf.history(start=date, end=(pd.to_datetime(date) + pd.Timedelta(days=1)).strftime('%Y-%m-%d'))
        if not hist.empty:
            if pd.to_datetime(date) > today:
                latest = hist.iloc[-1]
                return float(latest['Open']), float(latest['Close']), int(latest['Volume'])
            else:
                row = hist.iloc[0]
                return float(row['Open']), float(row['Close']), int(row['Volume'])
        else:
            hist_before = stock_yf.history(end=date, period="5d")
            if not hist_before.empty:
                latest = hist_before.iloc[-1]
                return float(latest['Open']), float(latest['Close']), int(latest['Volume'])
            return None
    except Exception as e:
        print(f"주가 조회 오류 발생: {e}")
        return None

def get_top_volume_stocks_pykrx(date: str, top_n: int = 10, market: str = "ALL") -> Tuple[Optional[List[str]], Optional[str]]:
    """pykrx를 사용하여 거래량 상위 종목 조회"""
    try:
        target_date = pd.to_datetime(date)
        today = pd.Timestamp.now()
        
        if target_date > today:
            return None, f"{date}는 미래 날짜입니다. 현재 날짜까지의 데이터만 조회 가능합니다."
        
        # 주말이나 휴일인 경우 가장 최근 거래일로 조정
        original_date = target_date
        attempts = 0
        max_attempts = 10
        
        while attempts < max_attempts:
            date_str = target_date.strftime('%Y%m%d')
            
            # 주말인지 확인 (토요일: 5, 일요일: 6)
            if target_date.weekday() >= 5:
                # 주말이면 금요일로 이동
                target_date = target_date - pd.Timedelta(days=target_date.weekday()-4)
                attempts += 1
                continue
            
            # 데이터 조회 시도
            try:
                if market == "ALL":
                    kospi_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSPI")
                    kosdaq_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSDAQ")
                    if not kospi_data.empty or not kosdaq_data.empty:
                        break
                else:
                    test_data = stock.get_market_ohlcv_by_ticker(date_str, market=market)
                    if not test_data.empty:
                        break
            except:
                pass
            
            # 데이터가 없으면 하루 전으로 이동
            target_date = target_date - pd.Timedelta(days=1)
            attempts += 1
        
        if attempts >= max_attempts:
            return None, f"{date} 근처의 거래일 데이터를 찾을 수 없습니다."
        
        # 날짜가 조정되었으면 알림
        if target_date.date() != original_date.date():
            print(f"Info: {original_date.strftime('%Y-%m-%d')}은 비거래일입니다. 가장 가까운 거래일인 {target_date.strftime('%Y-%m-%d')}의 데이터를 사용합니다.")
        
        date_str = target_date.strftime('%Y%m%d')
        
        # 시장 구분에 따른 조회 메시지
        if market == "ALL":
            print(f"{date} 전체 시장(KOSPI+KOSDAQ) 거래량 상위 종목을 조회 중입니다...")
        elif market == "KOSPI":
            print(f"{date} KOSPI 거래량 상위 종목을 조회 중입니다...")
        elif market == "KOSDAQ":
            print(f"{date} KOSDAQ 거래량 상위 종목을 조회 중입니다...")
        
        print("한국거래소 공식 데이터를 사용하여 정확한 정보를 제공합니다.")
        
        all_data = pd.DataFrame()
        
        if market == "ALL":
            print("KOSPI 데이터 조회 중...")
            kospi_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSPI")
            print("KOSDAQ 데이터 조회 중...")
            kosdaq_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSDAQ")
            all_data = pd.concat([kospi_data, kosdaq_data])
        elif market == "KOSPI":
            print("KOSPI 데이터 조회 중...")
            all_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSPI")
        elif market == "KOSDAQ":
            print("KOSDAQ 데이터 조회 중...")
            all_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSDAQ")
        
        if all_data.empty:
            return None, f"{date}은 거래일이 아닙니다. 거래일 데이터만 조회 가능합니다."
        
        # 거래량 기준 정렬
        all_data = all_data.sort_values('거래량', ascending=False)
        top_stocks = all_data.head(top_n)
        
        # 티커를 회사명으로 변환하고 시장 정보 및 거래량 정보 추가
        stock_names = []
        for ticker in top_stocks.index:
            try:
                company_name = stock.get_market_ticker_name(ticker)
                volume = top_stocks.loc[ticker, '거래량']
                
                # 거래량을 읽기 쉬운 형태로 변환
                if volume >= 100000000:  # 1억 이상
                    volume_str = f"{volume/100000000:.1f}억주"
                elif volume >= 10000:  # 1만 이상
                    volume_str = f"{volume/10000:.1f}만주"
                else:
                    volume_str = f"{volume:,}주"
                
                # 시장 구분 표시 (전체 조회 시에만)
                if market == "ALL":
                    try:
                        kospi_check = stock.get_market_ohlcv_by_ticker(date_str, market="KOSPI")
                        if ticker in kospi_check.index:
                            stock_names.append(f"{company_name} (KOSPI, {volume_str})")
                        else:
                            stock_names.append(f"{company_name} (KOSDAQ, {volume_str})")
                    except:
                        stock_names.append(f"{company_name} ({volume_str})")
                else:
                    stock_names.append(f"{company_name} ({volume_str})")
            except:
                volume = top_stocks.loc[ticker, '거래량']
                volume_str = f"{volume:,}주"
                stock_names.append(f"{ticker} ({volume_str})")
        
        market_desc = "전체 시장" if market == "ALL" else market
        print(f"{market_desc}에서 총 {len(all_data)}개 종목 중 거래량 상위 {top_n}개 종목을 선별했습니다.")
        
        return stock_names, None
        
    except Exception as e:
        print(f"pykrx 조회 중 오류 발생: {e}")
        return get_fallback_volume_stocks(date, top_n)

def get_volume_change_stocks(date: str, threshold_percent: float, market: str = "ALL") -> Tuple[Optional[List[str]], Optional[str]]:
    """전날 대비 거래량이 특정 % 이상 증가한 종목들을 조회"""
    try:
        target_date = pd.to_datetime(date)
        
        # 주말/휴일 처리: 가장 최근 거래일로 조정
        while target_date.weekday() >= 5:
            target_date = target_date - pd.Timedelta(days=1)
        
        # 전날은 현재 거래일의 이전 거래일로 설정
        prev_date = target_date - pd.Timedelta(days=1)
        while prev_date.weekday() >= 5:
            prev_date = prev_date - pd.Timedelta(days=1)
        
        date_str = target_date.strftime('%Y%m%d')
        prev_date_str = prev_date.strftime('%Y%m%d')
        
        market_desc = "전체 시장" if market == "ALL" else market
        print(f"거래량 변화 분석: {prev_date_str} -> {date_str} ({market_desc}, 기준: {threshold_percent}% 이상)")
        
        # 현재 날짜와 전날 데이터 조회
        current_data = pd.DataFrame()
        prev_data = pd.DataFrame()
        
        if market == "ALL":
            current_kospi = stock.get_market_ohlcv_by_ticker(date_str, market="KOSPI")
            current_kosdaq = stock.get_market_ohlcv_by_ticker(date_str, market="KOSDAQ")
            prev_kospi = stock.get_market_ohlcv_by_ticker(prev_date_str, market="KOSPI")
            prev_kosdaq = stock.get_market_ohlcv_by_ticker(prev_date_str, market="KOSDAQ")
            current_data = pd.concat([current_kospi, current_kosdaq])
            prev_data = pd.concat([prev_kospi, prev_kosdaq])
        elif market == "KOSPI":
            current_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSPI")
            prev_data = stock.get_market_ohlcv_by_ticker(prev_date_str, market="KOSPI")
        elif market == "KOSDAQ":
            current_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSDAQ")
            prev_data = stock.get_market_ohlcv_by_ticker(prev_date_str, market="KOSDAQ")
        
        if current_data.empty or prev_data.empty:
            return None, f"데이터 조회 실패: {date} 또는 전날 데이터를 찾을 수 없습니다."
        
        # 거래량 변화 계산
        volume_change_stocks = []
        
        for ticker in current_data.index:
            if ticker in prev_data.index:
                current_volume = current_data.loc[ticker, '거래량']
                prev_volume = prev_data.loc[ticker, '거래량']
                
                if prev_volume > 0:
                    change_percent = ((current_volume - prev_volume) / prev_volume) * 100
                    
                    if change_percent >= threshold_percent:
                        try:
                            company_name = stock.get_market_ticker_name(ticker)
                            
                            # 거래량 정보 포맷팅
                            if current_volume >= 100000000:
                                volume_str = f"{current_volume/100000000:.1f}억주"
                            elif current_volume >= 10000:
                                volume_str = f"{current_volume/10000:.1f}만주"
                            else:
                                volume_str = f"{current_volume:,}주"
                            
                            volume_change_stocks.append({
                                'name': company_name,
                                'ticker': ticker,
                                'change_percent': change_percent,
                                'current_volume': current_volume,
                                'prev_volume': prev_volume,
                                'volume_str': volume_str
                            })
                        except:
                            volume_change_stocks.append({
                                'name': ticker,
                                'ticker': ticker,
                                'change_percent': change_percent,
                                'current_volume': current_volume,
                                'prev_volume': prev_volume,
                                'volume_str': f"{current_volume:,}주"
                            })
        
        if not volume_change_stocks:
            return None, f"전날 대비 거래량이 {threshold_percent}% 이상 증가한 종목이 없습니다."
        
        # 변화율 기준으로 정렬
        volume_change_stocks.sort(key=lambda x: x['change_percent'], reverse=True)
        
        # 결과 개수 제한 (최대 20개)
        max_results = 20
        limited_stocks = volume_change_stocks[:max_results]
        
        # 결과 포맷팅
        result_list = []
        for stock_info in limited_stocks:
            result_list.append(
                f"{stock_info['name']} (거래량: {stock_info['volume_str']}, "
                f"전일대비: +{stock_info['change_percent']:.1f}%)"
            )
        
        total_count = len(volume_change_stocks)
        print(f"조건을 만족하는 종목 {total_count}개 발견 (상위 {min(max_results, total_count)}개 표시)")
        return result_list, None
        
    except Exception as e:
        print(f"거래량 변화 분석 중 오류 발생: {e}")
        return None, f"거래량 변화 분석 중 오류가 발생했습니다: {str(e)}"

def get_stock_ohlcv_data(ticker: str, date: str) -> Optional[dict]:
    """종목의 OHLCV와 등락률 정보를 조회 (비거래일 처리 기능 추가)"""
    try:
        ticker_num = ticker.split('.')[0]
        market = "KOSPI" if ticker.endswith('.KS') else "KOSDAQ"
        
        # 1. 비거래일 처리를 위해 조회일 탐색
        target_date = pd.to_datetime(date)
        original_date_str = target_date.strftime('%Y-%m-%d')
        
        current_data = None
        adjusted_date = None

        for i in range(10): # 최대 10일 전까지 탐색
            date_str_yyyymmdd = target_date.strftime('%Y%m%d')
            try:
                # 주말은 pykrx에서 어차피 에러나 빈 df를 반환하므로 별도 체크 불필요
                df = stock.get_market_ohlcv_by_ticker(date_str_yyyymmdd, market=market)
                if ticker_num in df.index:
                    current_data = df.loc[ticker_num]
                    adjusted_date = target_date
                    if original_date_str != adjusted_date.strftime('%Y-%m-%d'):
                        print(f"Info: {original_date_str}은(는) 비거래일입니다. 가장 가까운 거래일인 {adjusted_date.strftime('%Y-%m-%d')}의 데이터를 사용합니다.")
                    break
            except Exception:
                pass
            target_date -= pd.Timedelta(days=1)

        if current_data is None:
            # yfinance 백업 로직으로 가기 위해 에러 발생
            raise ValueError("pykrx failed to find data")

        # 2. 등락률 계산을 위한 전날 데이터 조회
        prev_date = adjusted_date - pd.Timedelta(days=1)
        prev_close = None
        for i in range(10):
            prev_date_str_yyyymmdd = prev_date.strftime('%Y%m%d')
            try:
                prev_df = stock.get_market_ohlcv_by_ticker(prev_date_str_yyyymmdd, market=market)
                if ticker_num in prev_df.index:
                    prev_close = prev_df.loc[ticker_num, '종가']
                    break
            except Exception:
                pass
            prev_date -= pd.Timedelta(days=1)

        change_rate = 0.0
        if prev_close is not None and prev_close > 0:
            change_rate = ((current_data['종가'] - prev_close) / prev_close) * 100

        # weekend_msg는 generate_response_node에서 처리하므로 여기서는 반환하지 않음
        return {
            'ticker': ticker,
            'date': original_date_str,
            'company_name': stock.get_market_ticker_name(ticker_num),
            'open': current_data['시가'],
            'high': current_data['고가'],
            'low': current_data['저가'],
            'close': current_data['종가'],
            'volume': current_data['거래량'],
            'change_rate': change_rate,
            'weekend_msg': None
        }

    except Exception as e:
        # yfinance 백업 로직
        try:
            stock_yf = yf.Ticker(ticker)
            # yfinance는 날짜를 지정하면 알아서 이후 날짜를 찾아주므로 end를 넉넉하게 줌
            hist = stock_yf.history(start=date, end=(pd.to_datetime(date) + pd.Timedelta(days=3)).strftime('%Y-%m-%d'))
            if hist.empty: # 해당 날짜 이후로 데이터가 없으면 이전 5일 데이터를 가져옴
                hist = stock_yf.history(end=date, period="5d")
            
            if not hist.empty:
                # 날짜에 가장 가까운 데이터 선택
                # 만약 요청 날짜가 과거면 hist의 마지막 행, 미래면 첫 행
                if pd.to_datetime(date).date() < datetime.now().date():
                    row = hist.iloc[-1]
                else:
                    row = hist.iloc[0]

                change_rate = 0.0
                # 등락률 계산을 위해 hist에 최소 2개 행이 있어야 함
                if len(hist) > 1:
                    # row 바로 이전의 종가 사용
                    row_idx = hist.index.get_loc(row.name)
                    if row_idx > 0:
                        prev_close = hist['Close'].iloc[row_idx - 1]
                        if prev_close > 0:
                            change_rate = ((row['Close'] - prev_close) / prev_close) * 100

                return {
                    'ticker': ticker,
                    'date': date,
                    'company_name': ticker,
                    'open': float(row['Open']),
                    'high': float(row['High']),
                    'low': float(row['Low']),
                    'close': float(row['Close']),
                    'volume': int(row['Volume']),
                    'change_rate': change_rate,
                    'weekend_msg': None
                }
        except:
            pass
        
        return None

def get_fallback_volume_stocks(date: str, top_n: int) -> Tuple[Optional[List[str]], Optional[str]]:
    """pykrx가 실패했을 때 사용하는 대체 방법"""
    print("대체 방법으로 주요 종목들을 조회합니다...")
    
    # 주요 한국 종목들 (백업용) - 더 많은 종목 추가
    major_korean_stocks = {
        # 대형주
        '005930.KS': '삼성전자', '000660.KS': 'SK하이닉스', '035420.KS': 'NAVER',
        '051910.KS': 'LG화학', '006400.KS': '삼성SDI', '035720.KS': '카카오',
        '207940.KS': '삼성바이오로직스', '005380.KS': '현대차', '000270.KS': '기아',
        '068270.KS': '셀트리온', '003670.KS': '포스코홀딩스', '096770.KS': 'SK이노베이션',
        '323410.KS': '카카오뱅크', '017670.KS': 'SK텔레콤', '030200.KS': 'KT',
        '018260.KS': '삼성에스디에스', '066570.KS': 'LG전자', '003550.KS': 'LG',
        '012330.KS': '현대모비스', '028260.KS': '삼성물산', '105560.KS': 'KB금융',
        '055550.KS': '신한지주', '086790.KS': '하나금융지주', '032830.KS': '삼성생명',
        '010950.KS': 'S-Oil', '034730.KS': 'SK', '015760.KS': '한국전력',
        '009150.KS': '삼성전기', '011070.KS': 'LG이노텍', '047050.KS': '포스코인터내셔널',
        # 중형주
        '036570.KS': '엔씨소프트', '251270.KS': '넷마블', '112040.KS': '위메이드',
        '078930.KS': 'GS', '010130.KS': '고려아연', '000810.KS': '삼성화재',
        '005490.KS': 'POSCO홀딩스', '161390.KS': '한국타이어앤테크놀로지',
        '034020.KS': '두산에너빌리티', '000720.KS': '현대건설'
    }
    
    target_date = pd.to_datetime(date)
    volume_data = []
    
    # 더 나은 날짜 조정 로직
    adjusted_date = target_date
    attempts = 0
    max_attempts = 10
    
    while attempts < max_attempts:
        if adjusted_date.weekday() < 5:  # 평일인 경우
            break
        adjusted_date = adjusted_date - pd.Timedelta(days=1)
        attempts += 1
    
    print(f"거래량 조회 대상 날짜: {adjusted_date.strftime('%Y-%m-%d')}")
    
    for ticker, name in major_korean_stocks.items():
        try:
            stock_yf = yf.Ticker(ticker)
            # 더 넓은 범위로 데이터 조회
            hist = stock_yf.history(start=adjusted_date - timedelta(days=7), 
                               end=adjusted_date + timedelta(days=1))
            
            if not hist.empty:
                hist.index = pd.to_datetime(hist.index.date)
                
                if adjusted_date.date() in hist.index.date:
                    volume = hist.loc[hist.index.date == adjusted_date.date(), 'Volume'].iloc[0]
                    volume_data.append({'Name': name, 'Volume': volume, 'Ticker': ticker})
                else:
                    # 가장 가까운 거래일 데이터 사용
                    past_data = hist[hist.index.date <= adjusted_date.date()]
                    if not past_data.empty:
                        latest_volume = past_data['Volume'].iloc[-1]
                        volume_data.append({'Name': name, 'Volume': latest_volume, 'Ticker': ticker})
                        
        except Exception as e:
            continue
    
    if not volume_data:
        return None, f"{date}의 거래량 데이터를 찾을 수 없습니다."
    
    # 거래량 기준 정렬
    volume_df = pd.DataFrame(volume_data)
    volume_df = volume_df.sort_values(by='Volume', ascending=False).head(top_n)
    
    # 결과 포맷팅
    result_names = []
    for _, row in volume_df.iterrows():
        volume = row['Volume']
        if volume >= 100000000:  # 1억 이상
            volume_str = f"{volume/100000000:.1f}억주"
        elif volume >= 10000:  # 1만 이상
            volume_str = f"{volume/10000:.1f}만주"
        else:
            volume_str = f"{volume:,}주"
        result_names.append(f"{row['Name']} ({volume_str})")
    
    print(f"대체 방법으로 {len(volume_data)}개 주요 종목 중 상위 {top_n}개를 선별했습니다.")
    
    return result_names, None


def get_rsi_stocks(date: str, threshold: float, condition: str, market: str = "ALL") -> Tuple[Optional[List[str]], Optional[str]]:
    """RSI 조건을 만족하는 종목들 조회 (벡터화 연산 및 일괄 데이터 조회로 최적화)
    
    Args:
        date: 조회 날짜
        threshold: RSI 임계값 (70, 80, 20, 25 등)
        condition: "overbought" (>=threshold) 또는 "oversold" (<=threshold)
        market: "ALL", "KOSPI", "KOSDAQ"
    """
    try:
        print(f"🚀 고속 RSI 분석 시작: {date} (조건: {condition} {threshold})")
        
        # 1. 필요한 거래일 계산 (14일 + 여유분)
        end_date = pd.to_datetime(date)
        start_date = end_date - pd.Timedelta(days=35)  # 더 넉넉하게 35일 전부터
        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        trading_dates = [d for d in date_range if d.weekday() < 5][-20:]  # 최대 20일 수집
        
        print(f"📅 분석 기간: {len(trading_dates)}개 거래일 ({trading_dates[0].strftime('%Y-%m-%d')} ~ {trading_dates[-1].strftime('%Y-%m-%d')})")
        
        # 2. 일괄 데이터 조회 및 캐싱
        print(f"📊 일괄 데이터 수집 중...")
        all_price_data = {}  # {date_str: DataFrame}
        
        for i, trading_date in enumerate(trading_dates):
            date_str = trading_date.strftime('%Y%m%d')
            print(f"   수집 중: {date_str} ({i+1}/{len(trading_dates)})")
            
            try:
                if market == "ALL":
                    kospi_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSPI")
                    kosdaq_data = stock.get_market_ohlcv_by_ticker(date_str, market="KOSDAQ")
                    combined_data = pd.concat([kospi_data, kosdaq_data])
                    all_price_data[date_str] = combined_data
                    print(f"   ✅ {date_str}: KOSPI {len(kospi_data)} + KOSDAQ {len(kosdaq_data)} = {len(combined_data)} 종목")
                else:
                    market_data = stock.get_market_ohlcv_by_ticker(date_str, market=market)
                    all_price_data[date_str] = market_data
                    print(f"   ✅ {date_str}: {market} {len(market_data)} 종목")
            except Exception as e:
                print(f"   ❌ {date_str}: 데이터 수집 실패 - {e}")
                continue
        
        if not all_price_data:
            return None, "필요한 기간의 데이터를 수집할 수 없습니다."
        
        print(f"📊 데이터 수집 완료: {len(all_price_data)}개 거래일")
        
        # 3. 모든 종목의 종가 데이터를 DataFrame으로 구성
        print(f"🔄 가격 매트릭스 생성 중...")
        
        # 모든 날짜에서 공통으로 나타나는 종목들 찾기
        all_tickers_by_date = {}
        for date_str, df in all_price_data.items():
            all_tickers_by_date[date_str] = set(df.index)
        
        # 실제 수집된 거래일 수 확인
        actual_trading_days = len(all_price_data)
        print(f"📅 실제 수집된 거래일: {actual_trading_days}개")
        
        # RSI 계산에 필요한 최소 일수 조정 (수집된 데이터에 맞춰)
        min_required_days = min(14, actual_trading_days - 1)  # 최소 13일이라도 RSI 계산 시도
        print(f"📊 RSI 계산 최소 필요 일수: {min_required_days}개")
        
        # 최소 필요 일수 이상 데이터가 있는 종목들만 선택
        ticker_counts = {}
        for date_str, tickers in all_tickers_by_date.items():
            for ticker in tickers:
                ticker_counts[ticker] = ticker_counts.get(ticker, 0) + 1
        
        valid_tickers = [ticker for ticker, count in ticker_counts.items() if count >= min_required_days]
        print(f"📈 분석 대상: {len(valid_tickers)}개 종목 ({min_required_days}일 이상 데이터)")
        
        # 가격 매트릭스 생성: 행(종목), 열(날짜)
        price_matrix = pd.DataFrame(index=valid_tickers, columns=[d.strftime('%Y%m%d') for d in trading_dates])
        
        for date_str, df in all_price_data.items():
            for ticker in valid_tickers:
                if ticker in df.index:
                    price = df.loc[ticker, '종가']
                    # 0 가격은 휴장일이므로 NaN으로 처리
                    if price > 0:
                        price_matrix.loc[ticker, date_str] = price
                    else:
                        price_matrix.loc[ticker, date_str] = pd.NA
        
        print(f"📊 가격 매트릭스 크기: {price_matrix.shape} (종목 x 날짜)")
        
        # 4. 벡터화 RSI 계산 (디버깅 강화)
        print(f"⚡ 벡터화 RSI 계산 중...")
        
        # 각 종목(행)별로 RSI 계산
        rsi_results = {}
        valid_rsi_count = 0
        error_count = 0
        
        # 처음 몇 개 종목은 상세히 로그 출력
        for i, ticker in enumerate(valid_tickers):
            try:
                # 해당 종목의 가격 시계열 추출
                price_series = price_matrix.loc[ticker].dropna()
                
                # 상세 디버깅: 처음 5개 종목
                if i < 5:
                    print(f"   🔍 종목 {ticker}: {len(price_series)}개 가격 데이터")
                    print(f"      가격 범위: {price_series.min():.0f} ~ {price_series.max():.0f}")
                    print(f"      가격 샘플: {list(price_series.head(3))}")
                
                if len(price_series) >= min_required_days:
                    # pandas_ta로 RSI 계산 (길이를 동적으로 조정)
                    try:
                        rsi_length = min(14, len(price_series))  # 데이터 길이에 맞춰 RSI 기간 조정
                        rsi_values = ta.rsi(price_series.astype(float), length=rsi_length)
                        
                        # 상세 디버깅
                        if i < 5:
                            print(f"      RSI 계산 기간: {rsi_length}일")
                            print(f"      RSI 시리즈 길이: {len(rsi_values)}")
                            print(f"      RSI 마지막 값: {rsi_values.iloc[-1] if not rsi_values.empty else 'Empty'}")
                        
                        if not rsi_values.empty and not pd.isna(rsi_values.iloc[-1]):
                            current_rsi = rsi_values.iloc[-1]
                            rsi_results[ticker] = current_rsi
                            valid_rsi_count += 1
                            
                            if i < 5:
                                print(f"      ✅ RSI 계산 성공: {current_rsi:.2f}")
                        else:
                            if i < 5:
                                print(f"      ❌ RSI 값이 NaN 또는 빈 시리즈")
                    except Exception as rsi_error:
                        error_count += 1
                        if i < 5:
                            print(f"      ❌ RSI 계산 오류: {rsi_error}")
                else:
                    if i < 5:
                        print(f"      ⚠️ 데이터 부족: {len(price_series)}개 ({min_required_days}개 필요)")
                        
            except Exception as e:
                error_count += 1
                if i < 5:
                    print(f"   ❌ 종목 {ticker} 처리 오류: {e}")
                continue
            
            # 진행률 표시
            if i % 500 == 0 and i > 0:
                print(f"   진행률: {i}/{len(valid_tickers)} ({i/len(valid_tickers)*100:.1f}%) - 성공: {valid_rsi_count}, 오류: {error_count}")
        
        print(f"📊 RSI 계산 완료: {valid_rsi_count}개 종목 성공, {error_count}개 오류")
        
        # 5. 조건에 맞는 종목 필터링
        result_stocks = []
        for ticker, rsi_value in rsi_results.items():
            if condition == "overbought" and rsi_value >= threshold:
                try:
                    company_name = stock.get_market_ticker_name(ticker)
                    result_stocks.append(f"{company_name}(RSI:{rsi_value:.1f})")
                    print(f"🎯 발견! {company_name}({ticker}) - RSI: {rsi_value:.1f}")
                except:
                    result_stocks.append(f"{ticker}(RSI:{rsi_value:.1f})")
                    print(f"🎯 발견! {ticker} - RSI: {rsi_value:.1f}")
            elif condition == "oversold" and rsi_value <= threshold:
                try:
                    company_name = stock.get_market_ticker_name(ticker)
                    result_stocks.append(f"{company_name}(RSI:{rsi_value:.1f})")
                    print(f"🎯 발견! {company_name}({ticker}) - RSI: {rsi_value:.1f}")
                except:
                    result_stocks.append(f"{ticker}(RSI:{rsi_value:.1f})")
                    print(f"🎯 발견! {ticker} - RSI: {rsi_value:.1f}")
        
        # 6. 결과 정리
        print(f"📊 분석 완료!")
        print(f"   - 총 대상 종목: {len(valid_tickers)}개")
        print(f"   - RSI 계산 성공: {valid_rsi_count}개")
        print(f"   - 조건 만족 종목: {len(result_stocks)}개")
        
        if not result_stocks:
            return [], f"'{date}' 기준, RSI {condition} 조건(임계값: {threshold})을 만족하는 종목이 없습니다."
        
        # RSI 기준으로 정렬
        if condition == "overbought":
            result_stocks.sort(key=lambda x: float(x.split('RSI:')[1].split(')')[0]), reverse=True)
        else:
            result_stocks.sort(key=lambda x: float(x.split('RSI:')[1].split(')')[0]))
        
        return result_stocks[:15], None
        
    except Exception as e:
        import traceback
        error_msg = traceback.format_exc()
        print(f"❌ RSI 분석 중 오류: {str(e)}\n{error_msg}")
        return None, f"RSI 분석 중 오류: {str(e)}"

def analyze_intent_simple(user_query: str) -> Tuple[str, str, str, str, Optional[float], dict]:
    """확장된 의도 분석"""
    user_query_lower = user_query.lower()
    
    # 새로운 리턴 타입: (intent, company_name, ticker, date, threshold_percent, extra_params)
    extra_params = {}
    
    # 기존 로직
    date_to_check = calculate_date_with_llm(user_query)
    if date_to_check != "없음":
        print(f"LLM 날짜 계산 결과: {date_to_check}")
    
    # 1. 주가 정보 확장 패턴 (시가, 고가, 저가, 등락률)
    price_patterns = {
        'open': [r'시가', r'시초가', r'장 시작', r'개장가'],
        'high': [r'고가', r'최고가', r'일중 최고'],
        'low': [r'저가', r'최저가', r'일중 최저'],
        'close': [r'종가', r'마감가', r'장 마감'],
        'change_rate': [r'등락률', r'변동률', r'상승률', r'하락률']
    }
    
    # 회사명과 티커 매핑 (주요 종목들)
    company_ticker_map = {
        "삼성전자": "005930.KS", "삼전": "005930.KS",
        "sk하이닉스": "000660.KS", "하이닉스": "000660.KS",
        "현대차": "005380.KS", "현차": "005380.KS", "현대자동차": "005380.KS",
        "기아": "000270.KS",
        "네이버": "035420.KS",
        "카카오": "035720.KS",
        "lg화학": "051910.KS",
        "삼성sdi": "006400.KS", "삼성에스디아이": "006400.KS"
    }
    
    for price_type, patterns in price_patterns.items():
        for pattern in patterns:
            if re.search(pattern, user_query_lower):
                # 회사명 찾기
                for company_name, ticker in company_ticker_map.items():
                    if company_name in user_query_lower:
                        extra_params['price_type'] = price_type
                        return "get_stock_ohlcv", company_name, ticker, date_to_check, None, extra_params
    
    
    # 먼저 RSI 패턴 체크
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
    
    # 기존 로직들 (거래량 변화, 거래량 상위 등)
    # price_type 판별
    if "시가" in user_query or "open" in user_query_lower:
        price_type = "open"
    elif "종가" in user_query or "close" in user_query_lower:
        price_type = "close"
    elif "거래량" in user_query or "volume" in user_query_lower:
        price_type = "volume"
    else:
        price_type = "all"
    # 거래량 변화 패턴 등 기존 코드 동일
    volume_change_patterns = [
        r'거래량.*전날.*대비.*?(\d+(?:\.\d+)?)%.*이상.*오른.*종목',
        r'거래량.*전일.*대비.*?(\d+(?:\.\d+)?)%.*이상.*오른.*종목',
        r'거래량.*전일.*대비.*?(\d+(?:\.\d+)?)%.*이상.*상승.*종목',
        r'거래량.*전일.*대비.*?(\d+(?:\.\d+)?)%.*이상.*증가.*종목',
        r'거래량.*전날.*대비.*?(\d+(?:\.\d+)?)%.*이상.*증가.*종목',
        r'거래량.*전날.*대비.*?(\d+(?:\.\d+)?)%.*이상.*상승.*종목',
        r'거래량.*오늘.*기준.*전일.*대비.*?(\d+(?:\.\d+)?)%.*이상.*오른.*종목',
        r'거래량.*오늘.*기준.*전날.*대비.*?(\d+(?:\.\d+)?)%.*이상.*오른.*종목',
        r'거래량.*오늘.*기준.*전일.*대비.*?(\d+(?:\.\d+)?)%.*이상.*상승.*종목',
        r'거래량.*오늘.*기준.*전일.*대비.*?(\d+(?:\.\d+)?)%.*이상.*증가.*종목',
        r'거래량.*오늘.*기준.*전날.*대비.*?(\d+(?:\.\d+)?)%.*이상.*증가.*종목',
        r'거래량.*오늘.*기준.*전날.*대비.*?(\d+(?:\.\d+)?)%.*이상.*상승.*종목',
        r'.*거래량.*?(\d+(?:\.\d+)?)%.*이상.*오른.*종목',
        r'.*거래량.*?(\d+(?:\.\d+)?)%.*이상.*상승.*종목',
        r'.*거래량.*?(\d+(?:\.\d+)?)%.*이상.*증가.*종목',
        r'.*거래량.*?(\d+(?:\.\d+)?)%.*이상.*오른',
        r'.*거래량.*?(\d+(?:\.\d+)?)%.*이상.*상승',
        r'.*거래량.*?(\d+(?:\.\d+)?)%.*이상.*증가'
    ]
    for pattern in volume_change_patterns:
        volume_change_match = re.search(pattern, user_query_lower)
        if volume_change_match:
            threshold = float(volume_change_match.group(1))
            if date_to_check == "없음":
                date_to_check = datetime.now().strftime('%Y-%m-%d')
            return "get_volume_change_stocks", "없음", "없음", date_to_check, threshold, extra_params
    # 거래량 상위 종목 질문인지 확인 (거래량 변화 패턴이 아닌 경우에만)
    volume_keywords = ["거래량", "상위", "탑", "top", "많이", "인기"]
    exclude_keywords = ["%", "이상", "오른", "상승", "증가", "전일", "전날"]  # 거래량 변화 키워드
    has_volume_keywords = any(keyword in user_query_lower for keyword in volume_keywords)
    has_exclude_keywords = any(keyword in user_query_lower for keyword in exclude_keywords)
    if has_volume_keywords and not has_exclude_keywords and date_to_check != "없음":
        return "get_top_volume_stocks", "없음", "없음", date_to_check, None, extra_params
    # 회사명과 티커 매핑 (주요 종목들)
    company_ticker_map = {
        "삼성전자": "005930.KS", "삼전": "005930.KS",
        "sk하이닉스": "000660.KS", "하이닉스": "000660.KS",
        "현대차": "005380.KS", "현차": "005380.KS", "현대자동차": "005380.KS",
        "기아": "000270.KS",
        "네이버": "035420.KS",
        "카카오": "035720.KS",
        "lg화학": "051910.KS",
        "삼성sdi": "006400.KS", "삼성에스디아이": "006400.KS"
    }
    for company_name, ticker in company_ticker_map.items():
        if company_name in user_query_lower:
            price_keywords = ["주가", "종가", "가격", "얼마", "시가", "거래량"]
            # 날짜가 "없음"이어도, 오늘 날짜로 대체해서라도 티커 매칭이 되도록 보완
            if any(keyword in user_query_lower for keyword in price_keywords):
                if date_to_check == "없음":
                    date_to_check = datetime.now().strftime('%Y-%m-%d')
                extra_params['price_type'] = price_type
                return "get_stock_price", company_name, ticker, date_to_check, None, extra_params
    return "general_question", "없음", "없음", date_to_check, None, extra_params

# --------------------------------------------------------------------------
# LangGraph 노드들
# --------------------------------------------------------------------------
def analyze_intent_node(state: AgentState) -> AgentState:
    """사용자 질문의 의도와 엔티티를 분석하는 노드"""
    print("�� 1단계: 의도 분석 중...")
    
    user_query = state["user_query"]
    
    # 먼저 간단한 패턴 매칭으로 의도 분석 시도 (확장됨)
    intent, company_name, ticker, date_to_check, threshold_percent, extra_params = analyze_intent_simple(user_query)
    
    # 패턴 매칭이 실패하면 LLM 사용
    if intent == "general_question" and any(keyword in user_query.lower() for keyword in ["거래량", "주가", "종가"]):
        try:
            llm = get_clova_llm()
            
            intent_extraction_prompt = f"""사용자 질문의 의도를 파악하고, 주식 정보 조회에 필요한 정보를 추출해줘.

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

**추출 결과 (JSON 형식, '의도' 라는 키를 사용해야 함):**"""
            
            from langchain_core.messages import HumanMessage
            
            messages = [HumanMessage(content=intent_extraction_prompt)]
            response = llm.invoke(messages)
            extracted_info_str = response.content
            print(f"LLM 추출된 정보: {extracted_info_str}")
            
            # JSON 파싱 시도
            import json
            json_match = re.search(r'\{.*\}', extracted_info_str, re.DOTALL)
            if json_match:
                extracted_info = json.loads(json_match.group())
                intent = extracted_info.get("의도") or extracted_info.get("의도 종류") or intent
                company_name = extracted_info.get("회사명", company_name)
                ticker = extracted_info.get("주식 티커", ticker)
                date_to_check = extracted_info.get("날짜", date_to_check)
                
        except Exception as e:
            print(f"LLM 분석 실패, 패턴 매칭 결과 사용: {e}")
    
    print(f"분석 결과 - 의도: {intent}, 회사: {company_name}, 티커: {ticker}, 날짜: {date_to_check}")
    
    # 시장 구분 의도 파악
    market = "ALL"
    if "코스피" in user_query or "KOSPI" in user_query.upper():
        market = "KOSPI"
    elif "코스닥" in user_query or "KOSDAQ" in user_query.upper():
        market = "KOSDAQ"
    
    state.update({
        "intent": intent,
        "company_name": company_name,
        "ticker": ticker,
        "date": date_to_check,
        "market": market,
        "threshold_percent": threshold_percent,
        "price_type": extra_params.get("price_type", "all"),
        "condition_type": extra_params.get("condition_type", ""),
        "rsi_threshold": extra_params.get("rsi_threshold", None),
        "rsi_condition": extra_params.get("rsi_condition", None),
        "step": "intent_analyzed"
    })
    
    return state

def get_stock_price_node(state: AgentState) -> AgentState:
    """특정 종목의 주가를 조회하는 노드"""
    print(" 2단계: 주가 조회 중...")
    ticker = state["ticker"]
    date = state["date"]
    company_name = state["company_name"]
    print(f"도구 사용: get_stock_price_at_date(ticker='{ticker}', date='{date}')")
    result = get_stock_price_at_date(ticker, date)
    if result is not None:
        open_price, close_price, volume = result
        state.update({
            "open_price": open_price,
            "stock_price": close_price,
            "volume": volume,
            "success": True,
            "step": "stock_price_retrieved"
        })
    else:
        state.update({
            "error_message": f"'{company_name}'({ticker})의 {date} 시가/종가/거래량 정보를 조회하는 데 실패했습니다.",
            "success": False,
            "step": "stock_price_failed"
        })
    return state

def get_volume_stocks_node(state: AgentState) -> AgentState:
    """거래량 상위 종목을 조회하는 노드"""
    print("📊 2단계: 거래량 상위 종목 조회 중...")
    
    date = state["date"]
    market = state["market"]
    
    print(f"도구 사용: get_top_volume_stocks_pykrx(date='{date}', market='{market}')")
    
    top_stocks, error_message = get_top_volume_stocks_pykrx(date, market=market)
    
    if top_stocks:
        state.update({
            "top_stocks": top_stocks,
            "success": True,
            "step": "volume_stocks_retrieved"
        })
    else:
        state.update({
            "error_message": error_message,
            "success": False,
            "step": "volume_stocks_failed"
        })
    
    return state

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
            "open_price": stock_data['open'],
            "volume": stock_data['volume'],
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
    
    # rsi_stocks가 None이 아니면 성공으로 간주 (빈 리스트 []도 성공)
    if rsi_stocks is not None:
        state.update({
            "filtered_stocks": rsi_stocks,
            "success": True,
            "step": "rsi_stocks_retrieved",
            # 에러 메시지가 있더라도 성공일 수 있으므로, 조건에 맞는 종목이 없을 때의 메시지를 error_message로 설정
            "error_message": error_message 
        })
    else:
        state.update({
            "error_message": error_message,
            "success": False,
            "step": "rsi_stocks_failed"
        })
    
    return state

def get_volume_change_node(state: AgentState) -> AgentState:
    """거래량 변화 종목을 조회하는 노드 (TASK 2)"""
    print("📊 2단계: 거래량 변화 종목 조회 중...")
    
    date = state["date"]
    threshold_percent = state["threshold_percent"]
    market = state["market"]
    
    print(f"도구 사용: get_volume_change_stocks(date='{date}', threshold_percent={threshold_percent}, market='{market}')")
    
    volume_change_stocks, error_message = get_volume_change_stocks(date, threshold_percent, market)
    
    if volume_change_stocks:
        state.update({
            "volume_change_stocks": volume_change_stocks,
            "success": True,
            "step": "volume_change_retrieved"
        })
    else:
        state.update({
            "error_message": error_message,
            "success": False,
            "step": "volume_change_failed"
        })
    
    return state

def generate_response_node(state: AgentState) -> AgentState:
    """최종 응답을 생성하는 노드 (항상 간결한 응답)"""
    print("✨ 3단계: 최종 답변 생성 중...")
    user_query = state["user_query"]
    intent = state["intent"]
    success = state["success"]
    price_type = state.get("price_type", "all")
    
    if intent == "get_stock_price" and success:
        company_name = state["company_name"]
        date = state["date"]
        open_price = state["open_price"]
        close_price = state["stock_price"]
        volume = state["volume"]
        
        # 휴일 체크
        price_names = {
            "open": "시가", "close": "종가", "volume": "거래량", "all": "데이터"
        }
        
        weekend_response = format_weekend_response(date, f"{price_names.get(price_type, '데이터')}")
        if weekend_response:
            final_answer = weekend_response
        else:
            if price_type == "open":
                final_answer = f"{open_price:,.0f}원"
            elif price_type == "close":
                final_answer = f"{close_price:,.0f}원"
            elif price_type == "volume":
                final_answer = f"{volume:,}주"
            else:
                final_answer = f"시가: {open_price:,.0f}원, 종가: {close_price:,.0f}원, 거래량: {volume:,}주"
        
        state.update({
            "final_answer": final_answer,
            "step": "response_generated"
        })
        return state
    elif intent == "get_top_volume_stocks" and success:
        date = state["date"]
        market = state["market"]
        top_stocks = state["top_stocks"]
        
        # 휴일 체크
        weekend_response = format_weekend_response(date, "거래량 데이터")
        if weekend_response:
            final_answer = weekend_response
        else:
            # 간결한 형태로 상위 5개만 표시
            top_5 = top_stocks[:5] if len(top_stocks) >= 5 else top_stocks
            final_answer = ', '.join(top_5)
        
        state.update({
            "final_answer": final_answer,
            "step": "response_generated"
        })
        return state
        
    elif intent == "get_volume_change_stocks" and success:
        date = state["date"]
        threshold_percent = state["threshold_percent"]
        market = state["market"]
        volume_change_stocks = state["volume_change_stocks"]
        
        # 휴일 체크
        weekend_response = format_weekend_response(date, "거래량 데이터")
        if weekend_response:
            final_answer = weekend_response
        else:
            # 간결한 형태로 상위 5개만 표시
            top_5 = volume_change_stocks[:5] if len(volume_change_stocks) >= 5 else volume_change_stocks
            final_answer = ', '.join(top_5)
        
        state.update({
            "final_answer": final_answer,
            "step": "response_generated"
        })
        return state
        
    elif intent == "get_stock_ohlcv" and success:
        # 새로운 OHLCV 데이터 처리
        stock_data = state["stock_data"]
        price_type = state.get("price_type", "close")
        date = state["date"]
        
        # 휴일 체크
        weekend_response = format_weekend_response(date, f"{price_type} 데이터")
        if weekend_response:
            final_answer = weekend_response
        else:
            if price_type == "open":
                final_answer = f"{stock_data['open']:,.0f}원"
            elif price_type == "high":
                final_answer = f"{stock_data['high']:,.0f}원"
            elif price_type == "low":
                final_answer = f"{stock_data['low']:,.0f}원"
            elif price_type == "close":
                final_answer = f"{stock_data['close']:,.0f}원"
            elif price_type == "change_rate":
                final_answer = f"{stock_data['change_rate']:+.2f}%"
            else:
                final_answer = f"시가: {stock_data['open']:,.0f}원, 고가: {stock_data['high']:,.0f}원, 저가: {stock_data['low']:,.0f}원, 종가: {stock_data['close']:,.0f}원"
        
        state.update({
            "final_answer": final_answer,
            "step": "response_generated"
        })
        return state
        
    elif intent == "get_rsi_stocks" and success:
        date = state["date"]
        filtered_stocks = state["filtered_stocks"]
        
        # 휴일 체크
        weekend_response = format_weekend_response(date, "RSI 데이터")
        if weekend_response:
            final_answer = weekend_response
        else:
            if not filtered_stocks:
                # get_rsi_stocks에서 반환된 메시지 (e.g., "조건 만족 종목 없음")를 사용
                final_answer = state.get("error_message") or "조건을 만족하는 종목이 없습니다."
            else:
                # 간결한 형태로 상위 5개만 표시
                top_5 = filtered_stocks[:5] if len(filtered_stocks) >= 5 else filtered_stocks
                final_answer = ', '.join(top_5)

        state.update({
            "final_answer": final_answer,
            "step": "response_generated"
        })
        return state
        
    elif not success:
        error_message = state["error_message"]
        final_answer = "조회 실패"
        
        state.update({
            "final_answer": final_answer,
            "step": "response_generated"
        })
        return state
        
    else:
        # 일반 질문
        final_answer = "지원하지 않는 질문입니다"
        
        state.update({
            "final_answer": final_answer,
            "step": "response_generated"
        })
        return state

# --------------------------------------------------------------------------
# 라우팅 함수들
# --------------------------------------------------------------------------
def route_after_intent(state: AgentState) -> Literal["get_stock_price", "get_stock_ohlcv", "get_rsi_stocks", "get_volume_stocks", "get_volume_change", "generate_response"]:
    """의도 분석 후 다음 노드를 결정"""
    intent = state["intent"]
    
    if intent == "get_stock_price" and state["ticker"] != "없음" and state["date"] != "없음":
        return "get_stock_price"
    elif intent == "get_stock_ohlcv" and state["ticker"] != "없음" and state["date"] != "없음":
        return "get_stock_ohlcv"
    elif intent == "get_rsi_stocks" and state["date"] != "없음":
        return "get_rsi_stocks"
    elif intent == "get_top_volume_stocks" and state["date"] != "없음":
        return "get_volume_stocks"
    elif intent == "get_volume_change_stocks" and state["date"] != "없음" and state["threshold_percent"] is not None:
        return "get_volume_change"
    else:
        return "generate_response"

def route_after_tools(state: AgentState) -> Literal["generate_response"]:
    """도구 사용 후 응답 생성으로 이동"""
    return "generate_response"

# --------------------------------------------------------------------------
# LangGraph 워크플로우 구성
# --------------------------------------------------------------------------
def create_stock_agent() -> CompiledStateGraph:
    """주식 정보 조회 에이전트 그래프 생성"""
    
    # 그래프 생성
    workflow = StateGraph(AgentState)
    
    # 노드 추가
    workflow.add_node("analyze_intent", analyze_intent_node)
    workflow.add_node("get_stock_price", get_stock_price_node)
    workflow.add_node("get_stock_ohlcv", get_stock_ohlcv_node)
    workflow.add_node("get_rsi_stocks", get_rsi_stocks_node)
    workflow.add_node("get_volume_stocks", get_volume_stocks_node)
    workflow.add_node("get_volume_change", get_volume_change_node)
    workflow.add_node("generate_response", generate_response_node)
    
    # 엣지 추가
    workflow.add_edge(START, "analyze_intent")
    workflow.add_conditional_edges(
        "analyze_intent",
        route_after_intent,
        {
            "get_stock_price": "get_stock_price",
            "get_stock_ohlcv": "get_stock_ohlcv",
            "get_rsi_stocks": "get_rsi_stocks",
            "get_volume_stocks": "get_volume_stocks",
            "get_volume_change": "get_volume_change",
            "generate_response": "generate_response"
        }
    )
    workflow.add_conditional_edges(
        "get_stock_price",
        route_after_tools,
        {"generate_response": "generate_response"}
    )
    workflow.add_conditional_edges(
        "get_stock_ohlcv",
        route_after_tools,
        {"generate_response": "generate_response"}
    )
    workflow.add_conditional_edges(
        "get_rsi_stocks",
        route_after_tools,
        {"generate_response": "generate_response"}
    )
    workflow.add_conditional_edges(
        "get_volume_stocks", 
        route_after_tools,
        {"generate_response": "generate_response"}
    )
    workflow.add_conditional_edges(
        "get_volume_change",
        route_after_tools,
        {"generate_response": "generate_response"}
    )
    workflow.add_edge("generate_response", END)
    
    # 컴파일
    return workflow.compile()

# --------------------------------------------------------------------------
# 메인 실행 함수
# --------------------------------------------------------------------------
def run_stock_agent(user_query: str) -> str:
    """LangGraph 에이전트 실행"""
    
    # 초기 상태 설정
    initial_state: AgentState = {
        "user_query": user_query,
        "intent": "",
        "company_name": "",
        "ticker": "",
        "date": "",
        "market": "ALL",
        "threshold_percent": None,
        "price_type": "all", # 초기값 설정
        "condition_type": "",
        "price_min": None,
        "price_max": None,
        "change_rate_min": None,
        "change_rate_max": None,
        "volume_absolute_min": None,
        "rsi_threshold": None,
        "rsi_condition": None,
        "stock_price": None,
        "open_price": None,
        "volume": None,
        "top_stocks": None,
        "volume_change_stocks": None,
        "error_message": None,
        "stock_data": None,
        "filtered_stocks": None,
        "market_stats": None,
        "final_answer": "",
        "step": "initialized",
        "success": False
    }
    
    # 에이전트 생성 및 실행
    agent = create_stock_agent()
    result = agent.invoke(initial_state)
    
    return result["final_answer"]

# --------------------------------------------------------------------------
# 실행부
# --------------------------------------------------------------------------
if __name__ == "__main__":
    load_dotenv()
    
    print("🤖 LangGraph 기반 주식 정보 조회 에이전트 (CLOVA X)")
    print("=" * 60)
    
    user_question = input("무엇이 궁금하신가요?: ")
    
    print(f"\n사용자 질문: {user_question}")
    print("-" * 30)
    
    try:
        final_answer = run_stock_agent(user_question)
        print(f"\n답변:\n{final_answer}")
    except Exception as e:
        print(f"오류 발생: {e}")
        import traceback
        traceback.print_exc()
