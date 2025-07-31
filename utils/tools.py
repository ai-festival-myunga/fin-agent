import requests
import json
from bs4 import BeautifulSoup
import yfinance as yf
from typing import Optional, Tuple, List, Dict, Union, Literal
import pandas as pd
import FinanceDataReader as fdr
from datetime import timedelta, datetime
import pandas_ta as ta
from concurrent.futures import ThreadPoolExecutor, as_completed
from pandas.tseries.offsets import BDay
from collections import defaultdict


def get_n_business_days_ago(n):
    """ 오늘로부터 n 영업일 전을 계산 """
    today = datetime.today()
    business_days = pd.bdate_range(end=today, periods=n + 1)
    target_date = business_days[0]
    return target_date.strftime('%Y-%m-%d')

# ----------------------------공통 유틸리티 함수----------------------------

def validate_and_normalize_date(date: str) -> pd.Timestamp:
    """ 날짜 검증 및 정규화 (미래 날짜 처리 포함) """
    target_date = pd.to_datetime(date)
    today = pd.Timestamp.now()
    
    if target_date > today:
        print(f"Info: {date}는 미래 날짜입니다. 가장 최근 거래일 데이터를 사용합니다.")
        target_date = today
    
    return target_date

def get_stock_listing_safe(market: str, date: Optional[str] = None) -> pd.DataFrame:
    """ 안전한 종목 리스트 조회 (에러 처리 포함) """
    try:
        if date:
            stocks_df = fdr.StockListing(market, date)
        else:
            stocks_df = fdr.StockListing(market)
        
        if stocks_df.empty:
            print(f"Warning: {market} 시장의 종목 리스트가 비어있습니다.")
            return pd.DataFrame()
        
        # Market 컬럼이 있는 경우만 필터링
        if 'Market' in stocks_df.columns:
            stocks_df = stocks_df[stocks_df['Market'].notna()]
        
        return stocks_df
    except Exception as e:
        print(f"종목 리스트 조회 실패: {e}")
        return pd.DataFrame()

def execute_parallel_analysis(analysis_function, data_list: List, max_workers: int = 20) -> List:
    """ 병렬 분석 실행 공통 패턴 """
    results = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_data = {
            executor.submit(analysis_function, data): data for data in data_list
        }
        
        for future in as_completed(future_to_data):
            try:
                result = future.result()
                if result:
                    results.append(result)
            except Exception as e:
                print(f"병렬 분석 중 오류 발생: {e}")
                continue
    
    return results

def execute_parallel_analysis_with_timeout(analysis_function, data_list: List, max_workers: int = 20, timeout: int = 300) -> List:
    """ Phase 2: 타임아웃이 있는 병렬 분석 실행 """
    results = []
    total_items = len(data_list)
    completed_items = 0
    
    print(f"📊 총 {total_items}개 항목 분석 시작 (최대 {timeout}초 대기)")
    
    try:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_data = {
                executor.submit(analysis_function, data): data for data in data_list
            }
            
            for future in as_completed(future_to_data, timeout=timeout):
                try:
                    result = future.result(timeout=10)  # 개별 작업 타임아웃
                    if result is not None:
                        results.append(result)
                    
                    completed_items += 1
                    if completed_items % max(1, total_items // 10) == 0:  # 10% 간격으로 진행률 표시
                        progress = (completed_items / total_items) * 100
                        print(f"⏳ 진행률: {progress:.1f}% ({completed_items}/{total_items})")
                        
                except Exception as e:
                    # KRX 점검 중 jsonDecodeError 대응
                    if "JSON" in str(e) or "json" in str(e).lower():
                        print(f"⚠️ 데이터 파싱 오류 (KRX 점검 중일 가능성): {e}")
                    else:
                        print(f"⚠️ 개별 작업 오류: {e}")
                    completed_items += 1
                    continue
                    
    except Exception as e:
        if "timeout" in str(e).lower():
            print(f"⏰ 타임아웃 발생: {timeout}초 초과. 현재까지 {len(results)}개 결과 수집")
        else:
            print(f"❌ 병렬 처리 중 전체 오류: {e}")
    
    print(f"✅ 분석 완료: {len(results)}개 결과 수집 (총 {completed_items}/{total_items} 처리)")
    return results

def safe_fdr_call(func, *args, **kwargs):
    """ Phase 2: FDR 호출 시 KRX 점검 중 에러 처리 """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        error_msg = str(e).lower()
        if any(keyword in error_msg for keyword in ['json', 'decode', 'parse', '점검', 'maintenance']):
            print(f"🚧 KRX 시스템 점검 중이거나 데이터 파싱 오류: {e}")
            return None
        else:
            print(f"❌ FDR 호출 오류: {e}")
            raise e

# ----------------------------단순 조회----------------------------

def get_stock_ohlcv_at_date(ticker: str, date: str) -> Optional[Tuple[float, float, float, float, int]]:
    """ 지정된 티커와 날짜의 주식 시가, 종가, 거래량 가져옴 """
    
    try:
        # 공통 유틸리티 함수 사용
        target_date = validate_and_normalize_date(date)
        today = pd.Timestamp.now()
            
        # yfinance 조회
        stocks_df = yf.Ticker(ticker)
        
        if target_date >= today:
            # 최신 또는 미래 날짜인 경우
            hist = stocks_df.history(period="5d")
        else:
            # 과거 조회
            hist = stocks_df.history(start=date, end=(target_date + pd.Timedelta(days=1)).strftime('%Y-%m-%d'))
            
        # 주말, 공휴일 이라서 비어있다면, 최근 5일
        if hist.empty:
            hist = stocks_df.history(end=date, period="5d")    
        
        # 가장 최근 날짜 반환
        if not hist.empty:
            row = hist.iloc[-1]
            return float(row['Open']), float(row['High']), float(row['Low']), float(row['Close']), int(row['Volume'])
        
        # 그래도 없으면 None
        return None
        
    except Exception as e:
        print(f"주가 조회 오류 발생: {e}")
        return None

def get_top_volume_stocks(date: str, top_n: int = 20, market: str = "KRX") -> Optional[list[str]]:
    """ 거래량 상위 종목 조회 """
    try:
        # 공통 유틸리티 함수 사용
        target_date = validate_and_normalize_date(date)
        stocks_df = get_stock_listing_safe(market, target_date.strftime('%Y-%m-%d'))
        
        if stocks_df.empty:
            return []
        
        sorted_stocks = stocks_df.sort_values(by='Volume', ascending=False).head(top_n)['Name'].tolist()
        
        return sorted_stocks
        
    except Exception as e:
        print(f"거래량 조회 오류 발생: {e}")
        return None

def count_stocks_changes(date:str, market:str="KRX", condition:str="rising")-> Optional[int]:
    '''해당일 상승장/하락장 카운트'''
    df = fdr.StockListing(market, date)
    changes = pd.to_numeric(df["Changes"])
    up_count   = int((changes > 0).sum())
    down_count = int((changes < 0).sum())
    
    # 1) 날짜 파싱 & 미래 날짜 체크
    target = pd.to_datetime(date)
    if target > pd.Timestamp.today():
        # 미래 날짜는 None을 반환해서 호출 측에서 처리하도록
        return None

    # 2) 변경율 데이터 로드
    df: pd.DataFrame = fdr.StockListing(market, date)
    changes: pd.Series = pd.to_numeric(df["Changes"], errors="coerce")

    # 3) 상승/하락 카운트
    up_count: int   = int((changes > 0).sum())
    down_count: int = int((changes < 0).sum())

    # 4) 조건에 맞게 반환
    if condition == "rising":
        return up_count
    else:
        return down_count

def top_n_by_change_rate(date: str, market: str = "KRX", direction: str = "rising", top_n: int = 5) -> List[str]:
    """가장 많이 오르거나 내린 종목명을 반환한다."""

    # 1) 상장 목록 로드 (버전별로 date 인자 지원이 다를 수 있어 예외 처리)
    try:
        df = fdr.StockListing(market, date=date)
    except TypeError:        # date 파라미터 없던 구버전 대비
        df = fdr.StockListing(market)
        if 'Date' in df.columns:
            df = df[df['Date'] == date]

    if 'ChagesRatio' not in df.columns:
        raise ValueError("'ChagesRatio' 컬럼을 찾을 수 없습니다. FDR 버전을 확인하세요.")

    # 2) direction 값에 따라 정렬
    direction = direction.lower()
    if direction == "rising":
        df_sorted = df.sort_values("ChagesRatio", ascending=False)
    elif direction == "falling":
        df_sorted = df.sort_values("ChagesRatio", ascending=True)
    else:
        raise ValueError("direction은 'rising' 또는 'falling'만 가능합니다.")

    # 3) top_n개 종목명만 반환
    return df_sorted.head(top_n)["Name"].tolist()

def get_total_trading_amount(date: str, market: str = "KRX") -> Optional[float]:
    """ 전체 시장 거래대금 합계"""
    # 1) 날짜 체크
    target = pd.to_datetime(date)
    if target > pd.Timestamp.today():
        return None

    # 2) 메타정보 로드
    df = fdr.StockListing(market, date)
    if df.empty or "Amount" not in df.columns:
        return 0.0

    # 3) Amount 컬럼 숫자형 변환 & 합계
    amounts = pd.to_numeric(df["Amount"], errors="coerce").fillna(0)
    total_amount = float(amounts.sum())

    return total_amount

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
            print(f"지원하지 않는 지수 타입입니다: {index_type}")
            return None
            
        result = get_stock_ohlcv_at_date(ticker, date)
        if result:
            # (open, high, low, close, volume) 중 close만 반환
            close_price = result[3]
            print(f"{index_type} 지수 ({date}): {close_price:,.2f}")
            return close_price
        else:
            print(f"{index_type} 지수 데이터를 찾을 수 없습니다 ({date})")
            return None
        
    except Exception as e:
        print(f"시장 지수 조회 오류: {e}")
        return None

# ----------------------------조건 검색----------------------------

# get_satisfied_stocks 를 위한 filter 함수
def filter_by_open_price(df: pd.DataFrame, min_val: Optional[float], max_val: Optional[float]) -> pd.DataFrame:
    "시가 조건 검색"
    conditions = pd.Series(True, index=df.index)
    
    if min_val is not None:
        conditions &= (df['Open'] >= min_val)
        
    if max_val is not None:
        conditions &= (df['Open'] <= max_val)
        
    return df[conditions]['Name'].tolist() 

def filter_by_high_price(df: pd.DataFrame, min_val: Optional[float], max_val: Optional[float]) -> pd.DataFrame:
    """ 고가 조건 검색 """
    conditions = pd.Series(True, index=df.index)
    
    if min_val is not None:
        conditions &= (df['High'] >= min_val)
        
    if max_val is not None:
        conditions &= (df['High'] <= max_val)
        
    return df[conditions]['Name'].tolist() 

def filter_by_low_price(df: pd.DataFrame, min_val: Optional[float], max_val: Optional[float]) -> pd.DataFrame:
    """ 저가 조건 검색 """
    conditions = pd.Series(True, index=df.index)
    
    if min_val is not None:
        conditions &= (df['Low'] >= min_val)
        
    if max_val is not None:
        conditions &= (df['Low'] <= max_val)
        
    return df[conditions]['Name'].tolist() 
 
def filter_by_close_price(df: pd.DataFrame, min_val: Optional[float], max_val: Optional[float]) -> pd.DataFrame:
    """ 종가 조건 검색 """
    conditions = pd.Series(True, index=df.index)
    
    if min_val is not None:
        conditions &= (df['Close'] >= min_val)
        
    if max_val is not None:
        conditions &= (df['Close'] <= max_val)
        
    return df[conditions]['Name'].tolist()

def filter_by_volume(df: pd.DataFrame, min_val: Optional[int], max_val: Optional[int]) -> pd.DataFrame:
    """ 거래량 조건 검색 """
    conditions = pd.Series(True, index=df.index)
    
    if min_val is not None:
        conditions &= (df['Volume'] >= min_val)
        
    if max_val is not None:
        conditions &= (df['Volume'] <= max_val)
        
    return df[conditions]['Name'].tolist()

def filter_by_change_rate(df: pd.DataFrame, min_val: Optional[float], max_val: Optional[float], sort_by: str = None, limit: int = None) -> pd.DataFrame:
    """ 등락율 조건 검색 """
    conditions = pd.Series(True, index=df.index)
    
    if min_val is not None:
        conditions &= (df['ChagesRatio'] >= min_val)
        
    if max_val is not None:
        conditions &= (df['ChagesRatio'] <= max_val)
    
    filtered_df = df[conditions]
    
    # 정렬 처리
    if sort_by == 'desc':
        # 등락률 내림차순 정렬 (상승률 높은 순)
        filtered_df = filtered_df.sort_values('ChagesRatio', ascending=False)
    elif sort_by == 'asc':
        # 등락률 오름차순 정렬 (하락률 높은 순)
        filtered_df = filtered_df.sort_values('ChagesRatio', ascending=True)
    
    # 개수 제한
    if limit and limit > 0:
        filtered_df = filtered_df.head(limit)
        
    return filtered_df['Name'].tolist()

# 위의 filter 함수들을 사용해 조건 검색
def get_satisfied_stocks(date: str, price_type: str, market: str = "KRX", sort_by: str = None, **kwargs) -> Optional[list[str]]:
    """ 조건에 맞는 주식들 조회 """
    # DEBUG: 함수 호출 인수 확인
    print(f"🔍 [DEBUG] get_satisfied_stocks 호출됨:")
    print(f"🔍 [DEBUG] date={date}, price_type={price_type}, market={market}")
    print(f"🔍 [DEBUG] kwargs={kwargs}")
    
    # TODO: validate_and_normalize_date(), get_stock_listing_safe() 공통 함수 사용으로 리팩토링 필요
    
    target_date = pd.to_datetime(date)
    today = pd.Timestamp.now()

    if target_date > today:
        # 미래 날짜인 경우 가장 최근 거래일 사용
        print(f"Info: {date}는 미래 날짜입니다. 가장 최근 거래일 데이터를 사용합니다.")
        target_date = today

    stocks_df = safe_fdr_call(fdr.StockListing, market, target_date.strftime('%Y-%m-%d'))
    
    if stocks_df is None:  # KRX 점검 중인 경우
        print(f"🚧 {market} 시장 데이터를 조회할 수 없습니다. 나중에 다시 시도해주세요.")
        return []
    
    # 데이터 타입 변환 (문자열을 숫자로)
    numeric_columns = ['Open', 'High', 'Low', 'Close', 'Volume', 'ChagesRatio']
    for col in numeric_columns:
        if col in stocks_df.columns:
            stocks_df[col] = pd.to_numeric(stocks_df[col], errors='coerce')
    
    # NaN 값 제거 및 디버깅 로그 추가
    original_count = len(stocks_df)
    stocks_df = stocks_df.dropna(subset=['ChagesRatio'])
    valid_count = len(stocks_df)
    print(f"🔍 [DEBUG] 데이터 정제: {original_count}개 → {valid_count}개 (ChagesRatio NaN 제거)")
    
    filter_map = {
        'open': filter_by_open_price,
        'high': filter_by_high_price,
        'low': filter_by_low_price,
        'close': filter_by_close_price,
        'volume': filter_by_volume,
        'change_rate': filter_by_change_rate
    }
    
    filter_function = filter_map.get(price_type)
    
    if filter_function:
        min_val = kwargs.get('min_val')
        max_val = kwargs.get('max_val')
        limit = kwargs.get('limit')
        
        # change_rate의 경우 정렬 지원
        if price_type == 'change_rate':
            return filter_function(stocks_df, min_val, max_val, sort_by, limit)
        else:
            return filter_function(stocks_df, min_val, max_val)
    else:
        raise ValueError(f"지원하지 않는 price_type 입니다: {price_type}")
    
def get_most_xx(date: str, pivot: str = "price", direction: str = "up", market: str = "KRX"):
    """
    지정된 날짜(date)와 시장(market)에서 특정 기준(pivot)으로 정렬했을 때,
    가장 높은(direction="up") 또는 가장 낮은(direction="down") 종목을 찾습니다.

    Args:
        date (str): 조회할 날짜 (YYYY-MM-DD 형식).
        pivot (str, optional): 정렬 기준. 
            - "price": 종가 (기본값)
            - "volume": 거래량
            - "amount": 거래대금
            - "marcap": 시가총액
            - "changes_ratio": 등락률
            - "changes": 전일 대비 변동폭
        direction (str, optional): 정렬 방향. "up" (가장 높은 값) 또는 "down" (가장 낮은 값). 기본값은 "up".
        market (str, optional): 시장 구분. "KRX", "KOSPI", "KOSDAQ" 등. 기본값은 "KRX".

    Returns:
        tuple: (종목명, 해당 값). 데이터가 없거나 오류 발생 시 (None, None).
    """
    # 1. 인자를 실제 데이터프레임 컬럼명으로 매핑합니다.
    pivot_map = {
        "price": "Close",
        "volume": "Volume",
        "amount": "Amount",
        "marcap": "Marcap",
        "changes_ratio": "ChagesRatio",
        "changes": "Changes"
    }

    if pivot not in pivot_map:
        raise ValueError(f"지원하지 않는 pivot 값입니다: {pivot}. 사용 가능한 값: {list(pivot_map.keys())}")

    column_to_sort = pivot_map[pivot]

    # 2. fdr.StockListing을 사용하여 주식 데이터를 가져옵니다.
    try:
        df = fdr.StockListing(market, date)
        if df.empty:
            return None, None
    except Exception as e:
        print(f"Error: 데이터를 가져오는 중 오류 발생: {e}")
        return None, None

    # 3. 데이터 타입을 숫자로 변환합니다. (문자열이 섞여 있을 경우 대비)
    # 변환할 수 없는 값은 NaN(결측치)으로 만듭니다.
    df[column_to_sort] = pd.to_numeric(df[column_to_sort], errors='coerce')
    df['Volume'] = pd.to_numeric(df['Volume'], errors='coerce') # 거래량도 안전하게 변환

    # 변환 실패로 NaN이 된 행은 분석에서 제외합니다.
    df.dropna(subset=[column_to_sort, 'Volume'], inplace=True)
    
    # 4. 거래정지 종목 등을 제외하기 위해 거래량이 0보다 큰 종목만 필터링합니다.
    df_filtered = df[df['Volume'] > 0].copy()
    
    if df_filtered.empty:
        # print(f"Warning: {date}에 거래된 종목이 없습니다.")
        return None, None
    
    # 5. direction에 따라 정렬 순서를 결정하고 데이터를 정렬합니다.
    is_ascending = direction.lower() == "down"
    sorted_df = df_filtered.sort_values(by=column_to_sort, ascending=is_ascending)

    # 6. 정렬된 결과의 최상단 종목 정보(이름, 값)를 추출하여 반환합니다.
    top_stock = sorted_df.iloc[0]
    stock_name = top_stock['Name']
    stock_value = top_stock[column_to_sort]

    return stock_name, stock_value

# ----------------------------시그널 감지----------------------------

def get_rsi_stocks_all(date: str, threshold: float, condition: str, market: str = "KRX") -> Optional[Tuple[list[str]]]:
    """ FinanceDataReader 사용해서 RSI 조회 """
    # TODO: get_stock_listing_safe(), execute_parallel_analysis() 공통 함수 사용으로 리팩토링 필요
    # TODO: validate_and_normalize_date() 사용 필요

    # 종목 리스트 가져오기 (KRX 점검 대응)
    all_stocks = safe_fdr_call(fdr.StockListing, market)
    
    if all_stocks is None:  # KRX 점검 중인 경우
        print(f"🚧 {market} 시장 데이터를 조회할 수 없습니다. 나중에 다시 시도해주세요.")
        return None

    # 날짜 설정
    end_date = pd.to_datetime(date)
    start_date = end_date - timedelta(days=28)

    # 병렬로 종목 데이터 수집
    def fetch_stock_rsi(code, name):
        try:
            # FinanceDataReader로 데이터 가져오기 (KRX 점검 대응)
            df = safe_fdr_call(fdr.DataReader, code, start_date, end_date)
            
            if df is None:  # KRX 점검 중인 경우
                return None

            if len(df) < 14:
                return None

            # RSI 계산
            df['RSI'] = ta.rsi(df['Close'], length=16)

            # 목표 날짜의 RSI 확인
            if end_date in df.index and not pd.isna(df.loc[end_date, 'RSI']):
                rsi_value = df.loc[end_date, 'RSI']

                # 조건 체크
                if (condition == "overbought" and rsi_value >= threshold) or \
                   (condition == "oversold" and rsi_value <= threshold):
                    return {
                        'name': name,
                        'code': code,
                        'rsi': rsi_value,
                        'close': df.loc[end_date, 'Close']
                    }
            return None

        except Exception as e:
            return None

    # Phase 2: 타임아웃이 있는 병렬 처리로 교체
    print("📊 RSI 분석을 시작합니다...")
    
    # 개별 종목 분석 함수를 래핑
    def analyze_single_stock(row):
        return fetch_stock_rsi(row['Code'], row['Name'])
    
    # 전체 종목 리스트를 타임아웃이 있는 병렬 처리로 실행
    stock_rows = [row for _, row in all_stocks.iterrows()]
    results = execute_parallel_analysis_with_timeout(
        analyze_single_stock, 
        stock_rows, 
        max_workers=20,  # 성능 개선을 위해 10에서 20으로 증가
        timeout=180      # 3분 타임아웃
    )

    # 결과 정렬
    if condition == "overbought":
        results.sort(key=lambda x: x['rsi'], reverse=True)
    else:
        results.sort(key=lambda x: x['rsi'])

    # 결과 포맷팅
    if not results:
        return None

    formatted_results = [f"{r['name']}(RSI:{r['rsi']:.1f})" for r in results]

    return formatted_results

def get_one_moving_average(ticker: str, date: str, period: int) -> Optional[float]:
    """
    단일 종목 이동평균을 조회합니다.
    yfinance의 end 날짜 특성 및 날짜 비교 문제를 수정한 버전입니다.
    """
    try:
        period = int(period)
        target_date = pd.to_datetime(date)
        # 시간을 제외한 '오늘 날짜'와 비교하기 위해 정규화합니다.
        today = pd.to_datetime(pd.Timestamp.now().date())
        
        stocks = yf.Ticker(ticker)

        if target_date > today:
            print(f"Info: {date}는 미래 날짜입니다. 가장 최근 거래일 데이터를 사용합니다.")
            hist = stocks.history(period=f"{period + 10}d")
        else:
            # 1. 넉넉하게 시작일 계산
            start_date = target_date - BDay(period + 10)
            
            # 2. end 날짜가 포함되도록 하루를 더해줍니다.
            end_date_for_api = target_date + timedelta(days=1)
            
            hist = stocks.history(start=start_date, end=end_date_for_api)

        if hist.empty or len(hist) < period:
            print(f"Warning: 이동평균 계산에 데이터가 부족합니다. (필요: {period}일, 조회: {len(hist)}일)")
            return None

        # 3. 가장 최근 'period' 만큼의 데이터를 사용합니다.
        recent_hist = hist.tail(period)
        moving_average = recent_hist['Close'].sum() / period
        
        return moving_average
        
    except Exception as e:
        print(f"오류 발생: {e}")
        return None

def get_moving_average_break(date: str, period: int = 20, market: str = 'KRX', threshold: float = 0.1, max_workers: int = 20) -> list[dict]:
    """ 이동평균선 돌파를 확인하는 함수 """

    period = int(period)
    target_date = pd.to_datetime(date)
    start_date = target_date - timedelta(days=period*2)

    # 종목 로딩
    stock_df = fdr.StockListing(market)
    stock_df = stock_df[stock_df['Market'].notna()]
    tickers = stock_df[['Code', 'Name']].to_dict('records')

    results = []

    def analyze_stock(stock):
        ticker = stock['Code']
        name = stock['Name']
        try:
            # 각 종목별로 과거 시세 가져오기
            stock_data = fdr.DataReader(ticker, start_date, target_date)
            # 데이터가 이동평균 기간보다 짧으면 분석 X
            if len(stock_data) < period:
                return None
            # 이동평균 계산
            stock_data[f'MA{period}'] = stock_data['Close'].rolling(window=period).mean()
            # 지수 이동평균 (최근 값에 가중치 부여)
            # stock_data[f'MA{period}'] = stock_data['Close'].ewm(span=period).mean()
            
            if not stock_data.empty and target_date in stock_data.index:
                row = stock_data.loc[target_date]
                close_price = row['Close']
                ma_price = row[f'MA{period}']
                
                # 이동평균 값이 유효하고, 종가가 이평을 threshold 이상으로 돌파한지 확인
                if pd.notna(ma_price) and close_price > ma_price * (1 + threshold):
                    # 이동평균선 넘은 비율
                    pct_above_ma = ((close_price - ma_price) / ma_price) * 100
                    return {
                        'name': name,
                        'code': ticker,
                        'pct_above_ma': round(pct_above_ma, 2)
                    }
        except Exception:
            return None
        return None

    # Phase 2: 타임아웃이 있는 병렬 처리로 교체
    print("📊 이동평균선 돌파 분석을 시작합니다...")
    
    results = execute_parallel_analysis_with_timeout(
        analyze_stock, 
        tickers, 
        max_workers=max_workers,
        timeout=180      # 3분 타임아웃
    )

    # 돌파율 높은 순으로 정렬
    results = sorted(results, key=lambda x: x['pct_above_ma'], reverse=True)
    
    return results

def get_bollinger_band_touch(date: str, band_type: str = 'upper', period: int = 20, market: str = 'KRX', threshold: float = 1.0, std_dev: int = 2, output_format: str = 'simple') -> list[str]:
    """
    볼린저 밴드 상단/하단 터치 종목을 찾는 함수

    Args:
        date: 조회 날짜
        band_type: 'upper' 또는 'lower'
        period: 이동평균 기간 (기본 20일)
        std_dev: 표준편차 배수 (기본 2)
        market: 시장 (기본 KRX)
        threshold: 터치 판단 기준. 1.0 = 정확한 터치. 
                   0.98 (상단) = 상단 밴드의 98% 이상 도달 시.
                   0.98 (하단) = 하단 밴드의 102% 이내 도달 시.
        output_format: 'simple' (종목명만) 또는 'detailed' (상세 정보 포함)
    Returns:
        터치한 종목 리스트 (simple: 종목명만, detailed: 포맷팅된 문자열)
    """

    # threshold가 0이나 음수인 경우의 예외 처리
    if threshold <= 0:
        raise ValueError("threshold는 0보다 커야 합니다.")

    target_date = pd.to_datetime(date)
    start_date = target_date - timedelta(days=period * 2)

    stock_df = fdr.StockListing(market)
    stock_df = stock_df[stock_df['Market'].notna()]
    tickers = stock_df[['Code', 'Name']].to_dict('records')

    results = []

    def check_bollinger_touch(stock):
        ticker = stock['Code']
        name = stock['Name']

        try:
            df = fdr.DataReader(ticker, start_date, target_date)
            if len(df) < period or target_date not in df.index:
                return None

            df['MA'] = df['Close'].rolling(window=period).mean()
            df['STD'] = df['Close'].rolling(window=period).std()
            df['Upper'] = df['MA'] + (std_dev * df['STD'])
            df['Lower'] = df['MA'] - (std_dev * df['STD'])

            row = df.loc[target_date]
            close_price = row['Close']

            result_data = None
            if band_type == 'upper':
                band_value = row['Upper']
                # close_price가 band_value의 threshold 배수보다 크거나 같을 때
                if pd.notna(band_value) and close_price >= band_value * threshold:
                    touch_ratio = (close_price / band_value) * 100
                    result_data = {'band_value': band_value, 'touch_ratio': touch_ratio}
            else: # lower
                band_value = row['Lower']
                lower_threshold = 1 + (1 - threshold)
                if pd.notna(band_value) and band_value > 0 and close_price <= band_value * lower_threshold:
                    touch_ratio = (close_price / band_value) * 100
                    result_data = {'band_value': band_value, 'touch_ratio': touch_ratio}
            
            if result_data:
                return {
                    'name': name,
                    'code': ticker,
                    'close': close_price,
                    'band_value': result_data['band_value'],
                    'touch_ratio': round(result_data['touch_ratio'], 2)
                }
                
        except Exception as e:
            # print(f"종목 분석 실패 - {name}({ticker}): {e}") 
            return None
        return None

    # Phase 2: 타임아웃이 있는 병렬 처리로 교체
    print("📊 볼린저 밴드 터치 분석을 시작합니다...")
    
    results = execute_parallel_analysis_with_timeout(
        check_bollinger_touch, 
        tickers, 
        max_workers=20,  # 성능 개선을 위해 10에서 20으로 증가
        timeout=180      # 3분 20초 타임아웃
    )

    if band_type == 'upper':
        results.sort(key=lambda x: x['touch_ratio'], reverse=True)
    else:
        results.sort(key=lambda x: x['touch_ratio'])

    if output_format == 'simple':
        return [r['name'] for r in results]
    else:  # detailed
        formatted_results = []
        for r in results:
            band_name = "상단" if band_type == 'upper' else "하단"
            formatted_results.append(
                f"{r['name']}(종가:{r['close']:,}원, {band_name}:{r['band_value']:,.0f}원, 비율:{r['touch_ratio']}%)"
            )
        return formatted_results

def get_volume_change_stocks(date: str, period: int = 20, change_type: str = 'surge', threshold: float = 5.0, market: str = 'KRX', output_format: str = 'simple') -> list[str]:
    """
    특정 날짜에 거래량이 N일 평균 대비 급등 또는 급락한 종목을 찾는 함수
    
    Args:
        date: 조회 날짜 (YYYY-MM-DD 형식)
        period: 평균 거래량 계산 기간 (기본 20일)
        change_type: 'surge' (급등), 'plunge' (급락), 'both' (모두)
        threshold: 변화 판단 기준
                  - surge: 배수 (예: 5.0 = 500% = 5배)
                  - plunge: 비율 (예: 0.2 = 20% = 1/5)
        market: 시장 (기본 KRX)
        output_format: 'simple' (종목명만) 또는 'detailed' (상세 정보 포함)
    
    Returns:
        조건 충족 종목 리스트 (simple: 종목명만, detailed: 포맷팅된 문자열)
    """

    if threshold is None:
        threshold = 5.0
    elif threshold > 100:
        # 300% 증가 = 원래 거래량의 3배 (300% = 3.0배)
        # threshold를 증가율에서 배수로 변환: threshold% / 100%
        threshold = threshold / 100

    # 입력값 확인
    if change_type not in ['surge', 'plunge', 'both']:
        return None
    
    target_date = pd.to_datetime(date)
    start_date = target_date - timedelta(days=period*2)
    
    # 전체 종목 리스트 가져오기
    stock_df = fdr.StockListing(market)
    stock_df = stock_df[stock_df['Market'].notna()]
    tickers = stock_df[['Code', 'Name']].to_dict('records')

    results = []
    
    def analyzed_volume_change(stock):
        """ 개별 종목의 거래량 변화 분석 """
        ticker = stock['Code']
        name = stock['Name']

        try:
            # 종목별 과거 데이터 가져오기
            stock_data = fdr.DataReader(ticker, start_date, target_date)

            # 데이터 충분하지 않으면 분석 X
            if len(stock_data) < period + 1:
                return None
            
            # target_date가 데이터에 있는지 확인
            if target_date not in stock_data.index:
                return None
            
            # target_date의 거래량
            target_volume = stock_data.loc[target_date, 'Volume']

            # period 일 간의 평균 거래량 계산
            date_idx = stock_data.index.get_loc(target_date)
            if date_idx < period:
                return None
            
            previous_data = stock_data.iloc[date_idx - period:date_idx]
            avg_volume = previous_data['Volume'].mean()

            # 평균 거래량이 0이거나 매우 작으면 그만
            if avg_volume < 1:
                return None
            
            # 변화 비율 계산
            change_ratio = target_volume / avg_volume
            
            # 조건 확인
            is_surge = change_type in ['surge', 'both'] and change_ratio >= threshold
            is_plunge = change_type in ['plunge', 'both'] and change_ratio <= threshold
            
            if is_surge or is_plunge:
                if  is_surge:
                    change_label = 'surge'
                    change_desc = '급등'
                else:
                    change_label = 'plunge'
                    change_desc = '급락'

                return {
                    'name': name,
                    'code': ticker,
                    'change_type': change_label,
                    'change_desc': change_desc,
                    'target_volume': int(target_volume),
                    'avg_volume': int(avg_volume),
                    'change_ratio': round(change_ratio, 2),
                    'change_percent': round((change_ratio - 1) * 100, 1)
                }
                
        except Exception as e:
            return None
        
        return None
    
    # Phase 2: 타임아웃이 있는 병렬 처리로 교체
    print("📊 거래량 변화 분석을 시작합니다...")
    
    results = execute_parallel_analysis_with_timeout(
        analyzed_volume_change, 
        tickers, 
        max_workers=20,  # 성능 개선을 위해 10에서 20으로 증가
        timeout=180      # 3분 타임아웃
    )
                
    if change_type == 'surge':
        results.sort(key=lambda x: x['change_ratio'], reverse=True)
    elif change_type == 'plunge':
        results.sort(key=lambda x: x['change_ratio'])
    else: # both
        surge_results = [r for r in results if r['change_type'] == 'surge']
        plunge_results = [r for r in results if r['change_type'] == 'plunge']
        surge_results.sort(key=lambda x: x['change_ratio'], reverse=True)
        plunge_results.sort(key=lambda x: x['change_ratio'])
        results = surge_results + plunge_results
    
    if output_format == 'simple':
        return [r['name'] for r in results]
    else:  # detailed
        formatted_results = []
        for r in results:
            formatted_results.append(
                f"{r['name']}({r['change_desc']}: {r['target_volume']:,}주 → {r['avg_volume']:,}주, 변화율:{r['change_ratio']}배, {r['change_percent']:+.1f}%)"
            )
        return formatted_results
        
def find_crosses_for_stock(
    code: str,
    name: str,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
    short_period: int,
    long_period: int,
    cross_type: str
) -> List[Dict]:
    """단일 종목의 골든/데드크로스를 분석하는 헬퍼 함수"""
    print(f"🔍 [DEBUG] find_crosses_for_stock 함수로 전달받은 cross_type: {cross_type}")
    
    # 날짜 유효성 검사
    if start_date is None or end_date is None:
        print(f"❌ [DEBUG] {name}: 날짜가 None입니다. start_date={start_date}, end_date={end_date}")
        return []
    
    if pd.isna(start_date) or pd.isna(end_date):
        print(f"❌ [DEBUG] {name}: 날짜가 NaT입니다. start_date={start_date}, end_date={end_date}")
        return []
    
    print(f"🔍 [DEBUG] {name}: 유효한 날짜 확인 - start_date={start_date}, end_date={end_date}")
    
    try:
        print(f"🔍 [DEBUG] {name}: 데이터 조회 시작")
        
        # 이동평균 계산을 위해 시작일보다 훨씬 이전부터 데이터 조회
        try:
            fetch_start_date = start_date - timedelta(days=long_period * 2)
            print(f"🔍 [DEBUG] {name}: fetch_start_date 계산 완료 - {fetch_start_date}")
        except Exception as e:
            print(f"❌ [DEBUG] {name}: fetch_start_date 계산 오류 - {e}")
            return []
        
        try:
            df = fdr.DataReader(code, fetch_start_date, end_date)
            print(f"🔍 [DEBUG] {name}: DataReader 호출 완료 - df 크기: {len(df)}")
        except Exception as e:
            print(f"❌ [DEBUG] {name}: DataReader 호출 오류 - {e}")
            return []

        if df is None or df.empty:
            print(f"❌ [DEBUG] {name}: DataFrame이 비어있음")
            return []
            
        if len(df) < long_period:
            print(f"❌ [DEBUG] {name}: 데이터 부족 - {len(df)} < {long_period}")
            return []

        print(f"🔍 [DEBUG] {name}: 이동평균 계산 시작")
        try:
            # 이동평균 계산
            df[f'MA_short'] = df['Close'].rolling(window=short_period, min_periods=short_period).mean()
            df[f'MA_long'] = df['Close'].rolling(window=long_period, min_periods=long_period).mean()
            print(f"🔍 [DEBUG] {name}: 이동평균 계산 완료")
        except Exception as e:
            print(f"❌ [DEBUG] {name}: 이동평균 계산 오류 - {e}")
            return []

        # 계산 후 생긴 NA 값 제거
        try:
            df.dropna(subset=[f'MA_short', f'MA_long'], inplace=True)
            print(f"🔍 [DEBUG] {name}: NA 값 제거 완료 - 남은 데이터: {len(df)}")
        except Exception as e:
            print(f"❌ [DEBUG] {name}: NA 값 제거 오류 - {e}")
            return []
            
        if df.empty:
            print(f"❌ [DEBUG] {name}: NA 제거 후 DataFrame이 비어있음")
            return []

        # 어제(t-1)의 이동평균 값을 오늘의 행에 추가
        try:
            df['MA_short_prev'] = df['MA_short'].shift(1)
            df['MA_long_prev'] = df['MA_long'].shift(1)
            print(f"🔍 [DEBUG] {name}: 이전 값 shift 완료")
        except Exception as e:
            print(f"❌ [DEBUG] {name}: shift 연산 오류 - {e}")
            return []

        found_crosses = []

        print(f"🔍 [DEBUG] {name}: 크로스 조건 계산 시작")
        try:
            # 크로스 조건 정의
            is_golden = (df['MA_short'] > df['MA_long']) & (df['MA_short_prev'] < df['MA_long_prev'])
            is_dead = (df['MA_short'] < df['MA_long']) & (df['MA_short_prev'] > df['MA_long_prev'])
            print(f"🔍 [DEBUG] {name}: 크로스 조건 계산 완료")
        except Exception as e:
            print(f"❌ [DEBUG] {name}: 크로스 조건 계산 오류 - {e}")
            return []
        
        # 실제 사용자가 요청한 기간 내에서만 필터링
        print(f"🔍 [DEBUG] {name}: 날짜 필터링 시작")
        try:
            # 날짜 인덱스가 timezone-aware인지 확인
            if hasattr(df.index, 'tz') and df.index.tz is not None:
                # df 인덱스가 timezone-aware라면 start_date, end_date도 맞춰줌
                if start_date.tz is None:
                    start_date = start_date.tz_localize(df.index.tz)
                if end_date.tz is None:
                    end_date = end_date.tz_localize(df.index.tz)
            
            target_mask = (df.index >= start_date) & (df.index <= end_date)
            target_df = df[target_mask].copy()
            print(f"🔍 [DEBUG] {name}: 날짜 필터링 완료 - target_df 크기: {len(target_df)}")
        except Exception as e:
            print(f"❌ [DEBUG] {name}: 날짜 필터링 중 오류 - {e}")
            print(f"🔍 [DEBUG] df.index 타입: {type(df.index)}")
            print(f"🔍 [DEBUG] df.index.dtype: {df.index.dtype}")
            print(f"🔍 [DEBUG] start_date 타입: {type(start_date)}, end_date 타입: {type(end_date)}")
            if not df.empty:
                print(f"🔍 [DEBUG] df.index 첫 5개: {df.index[:5]}")
            return []

        print(f"🔍 [DEBUG] {name}: target_df 크기={len(target_df)}, 기간={start_date}~{end_date}")
        
        if cross_type in ['golden', 'both']:
            golden_count = is_golden[target_df.index].sum()
            print(f"🔍 [DEBUG] {name}: 골든크로스 발견={golden_count}개")
            
        if cross_type in ['dead', 'both']:
            dead_count = is_dead[target_df.index].sum()
            print(f"🔍 [DEBUG] {name}: 데드크로스 발견={dead_count}개")

        if cross_type in ['golden', 'both']:
            golden_crosses = target_df[is_golden[target_df.index]]
            for date, row in golden_crosses.iterrows():
                found_crosses.append({
                    'name': name,
                    'code': code,
                    'cross_type': 'Golden Cross',
                    'date': date.strftime('%Y-%m-%d'),
                    'close': f"{row['Close']:,}원",
                    f'ma_{short_period}': f"{row['MA_short']:,.1f}",
                    f'ma_{long_period}': f"{row['MA_long']:,.1f}",
                })

        if cross_type in ['dead', 'both']:
            dead_crosses = target_df[is_dead[target_df.index]]
            for date, row in dead_crosses.iterrows():
                found_crosses.append({
                    'name': name,
                    'code': code,
                    'cross_type': 'Dead Cross',
                    'date': date.strftime('%Y-%m-%d'),
                    'close': f"{row['Close']:,}원",
                    f'ma_{short_period}': f"{row['MA_short']:,.1f}",
                    f'ma_{long_period}': f"{row['MA_long']:,.1f}",
                })

        return found_crosses

    except Exception:
        return []

def detect_moving_average_cross(
    start_date: str,
    end_date: str,
    ticker: Optional[str] = None,
    name: Optional[str] = None,
    short_period: int = 5,
    long_period: int = 20,
    market: str = 'KRX',
    cross_type: str = 'both',
    output_format: str = 'detailed'
) -> Union[List[str], int, List[Dict], Dict[str, List[str]]]:
    """
    지정된 기간 동안 골든크로스 또는 데드크로스가 발생한 종목을 찾거나,
    단일 종목에 대한 크로스 발생 횟수를 계산합니다.

    Args:
        start_date: 검색 시작 날짜 (YYYY-MM-DD)
        end_date: 검색 종료 날짜 (YYYY-MM-DD)
        ticker: (선택) 분석할 단일 종목의 티커 코드. 지정 시 해당 종목만 분석.
        name: (선택) 분석할 단일 종목의 이름. ticker가 없을 경우 이름으로 검색.
        short_period: 단기 이동평균 기간 (기본 20일)
        long_period: 장기 이동평균 기간 (기본 60일)
        market: 'ticker' 또는 'name'이 없을 경우 검색할 시장 (기본 KRX)
        cross_type: 'golden', 'dead', 'both' 중 검색할 크로스 타입 (기본 'both')
        output_format: 'count' (횟수), 'simple' (종목명:날짜리스트 딕셔너리), 'detailed' (상세정보)

    Returns:
        - 단일 종목 분석 시:
            - output_format='count': 발생 횟수 (int)
            - 그 외: 발생 내역 리스트 (List[Dict])
        - 전체 시장 분석 시:
            - output_format='simple': {종목명: [날짜1, 날짜2]} 형태의 딕셔너리
            - 그 외: 발생 내역 리스트 (List[Dict])
    """
    print(f"🔍 [DEBUG] detect_moving_average_cross 함수로 전달받은 cross_type: {cross_type}")
    
    # 함수 매개변수 전체 검증
    print(f"🔍 [DEBUG] 함수 매개변수 검증:")
    print(f"  - start_date: {start_date} (type: {type(start_date)}, is None: {start_date is None})")
    print(f"  - end_date: {end_date} (type: {type(end_date)}, is None: {end_date is None})")
    print(f"  - ticker: {ticker} (type: {type(ticker)}, is None: {ticker is None})")
    print(f"  - name: {name} (type: {type(name)}, is None: {name is None})")
    print(f"  - short_period: {short_period} (type: {type(short_period)}, is None: {short_period is None})")
    print(f"  - long_period: {long_period} (type: {type(long_period)}, is None: {long_period is None})")
    print(f"  - market: {market} (type: {type(market)}, is None: {market is None})")
    print(f"  - cross_type: {cross_type} (type: {type(cross_type)}, is None: {cross_type is None})")
    print(f"  - output_format: {output_format} (type: {type(output_format)}, is None: {output_format is None})")
    
    # 날짜 유효성 검사 - 안전한 방식으로 체크
    print(f"🔍 [DEBUG] 날짜 유효성 검사 시작")
    
    if start_date is None or end_date is None:
        raise ValueError(f"start_date와 end_date는 필수입니다. start_date={start_date}, end_date={end_date}")
    
    if str(start_date).strip() == "" or str(end_date).strip() == "":
        raise ValueError(f"start_date와 end_date는 공백일 수 없습니다. start_date='{start_date}', end_date='{end_date}'")
    
    print(f"🔍 [DEBUG] 날짜 문자열 검사 통과")
    
    # period 유효성 검사 - 안전한 방식으로 체크  
    print(f"🔍 [DEBUG] period 유효성 검사 시작")
    
    if short_period is None or long_period is None:
        raise ValueError(f"short_period와 long_period는 필수입니다. short_period={short_period}, long_period={long_period}")
    
    try:
        short_period = int(short_period)
        long_period = int(long_period)
    except (ValueError, TypeError) as e:
        raise ValueError(f"period는 정수여야 합니다. short_period={short_period}, long_period={long_period}, 오류: {e}")
    
    if short_period >= long_period:
        raise ValueError(f"short_period는 long_period보다 작아야 합니다. short_period={short_period}, long_period={long_period}")
    
    print(f"🔍 [DEBUG] period 검사 통과 - short_period={short_period}, long_period={long_period}")

    # 날짜 변환 시도
    print(f"🔍 [DEBUG] pd.to_datetime 변환 시작")
    try:
        start_dt = pd.to_datetime(start_date)
        print(f"🔍 [DEBUG] start_dt 변환 성공: {start_dt} (type: {type(start_dt)})")
        
        end_dt = pd.to_datetime(end_date)
        print(f"🔍 [DEBUG] end_dt 변환 성공: {end_dt} (type: {type(end_dt)})")
    except Exception as e:
        print(f"❌ [DEBUG] pd.to_datetime 변환 오류: {e}")
        raise ValueError(f"날짜 형식 오류: {e}")
    
    print(f"🔍 [DEBUG] pd.isna 검사 시작")
    try:
        start_dt_isna = pd.isna(start_dt)
        end_dt_isna = pd.isna(end_dt)
        print(f"🔍 [DEBUG] pd.isna 결과 - start_dt_isna: {start_dt_isna}, end_dt_isna: {end_dt_isna}")
        
        if start_dt_isna or end_dt_isna:
            raise ValueError(f"유효하지 않은 날짜입니다. start_date={start_date}, end_date={end_date}")
    except Exception as e:
        print(f"❌ [DEBUG] pd.isna 검사 오류: {e}")
        raise ValueError(f"날짜 유효성 검사 오류: {e}")
    
    print(f"🔍 [DEBUG] 모든 검증 완료 - start_dt: {start_dt}, end_dt: {end_dt}")

    # --- 단일 종목 분석 ---
    if ticker or name:
        print(f"🔍 [DEBUG] 단일 종목 분석 시작 - ticker: {ticker}, name: {name}")
        
        stock_code = ticker
        stock_name = name
        
        print(f"🔍 [DEBUG] 초기 설정 - stock_code: {stock_code}, stock_name: {stock_name}")
        
        if not stock_code:
            print(f"🔍 [DEBUG] ticker가 없어서 name으로 검색: {name}")
            try:
                stock_list = fdr.StockListing(market)
                stock_info = stock_list[stock_list['Name'] == name]
                if stock_info.empty:
                    raise ValueError(f"'{name}'에 해당하는 종목을 찾을 수 없습니다.")
                stock_code = stock_info.iloc[0]['Code']
                stock_name = stock_info.iloc[0]['Name']
                print(f"🔍 [DEBUG] 종목 코드 검색 성공 - stock_code: {stock_code}, stock_name: {stock_name}")
            except Exception as e:
                print(f"❌ [DEBUG] 종목 코드 검색 오류: {e}")
                return 0 if output_format == 'count' else []

        # 변수 유효성 최종 검사
        if not stock_code or not stock_name:
            print(f"❌ [DEBUG] 종목 정보 부족 - stock_code: {stock_code}, stock_name: {stock_name}")
            return 0 if output_format == 'count' else []
            
        if start_dt is None or end_dt is None:
            print(f"❌ [DEBUG] 날짜 정보 부족 - start_dt: {start_dt}, end_dt: {end_dt}")
            return 0 if output_format == 'count' else []
            
        print(f"🔍 [DEBUG] find_crosses_for_stock 호출 준비:")
        print(f"  - stock_code: {stock_code} (type: {type(stock_code)})")
        print(f"  - stock_name: {stock_name} (type: {type(stock_name)})")
        print(f"  - start_dt: {start_dt} (type: {type(start_dt)})")
        print(f"  - end_dt: {end_dt} (type: {type(end_dt)})")
        print(f"  - short_period: {short_period} (type: {type(short_period)})")
        print(f"  - long_period: {long_period} (type: {type(long_period)})")
        print(f"  - cross_type: {cross_type} (type: {type(cross_type)})")

        try:
            print(f"🔍 [DEBUG] find_crosses_for_stock 호출 시작")
            crosses = find_crosses_for_stock(stock_code, stock_name, start_dt, end_dt, short_period, long_period, cross_type)
            print(f"🔍 [DEBUG] find_crosses_for_stock 호출 완료 - 결과 개수: {len(crosses) if crosses else 0}")
        except Exception as e:
            print(f"❌ [DEBUG] find_crosses_for_stock 호출 오류: {e}")
            print(f"❌ [DEBUG] 오류 타입: {type(e)}")
            import traceback
            print(f"❌ [DEBUG] 상세 오류:\n{traceback.format_exc()}")
            return 0 if output_format == 'count' else []

        if output_format == 'count':
            return len(crosses)
        else: # simple, detailed 모두 동일하게 상세 결과 반환
            return crosses

    # --- 전체 시장 분석 ---
    else:
        all_stocks = fdr.StockListing(market)
        all_stocks = all_stocks[all_stocks['Market'].isin(['KOSPI', 'KOSDAQ'])]
        tickers = all_stocks[['Code', 'Name']].to_dict('records')

        # Phase 2: 타임아웃이 있는 병렬 처리로 교체
        print("📊 이동평균 크로스 분석을 시작합니다...")
        
        def analyze_cross_for_stock(stock):
            try:
                results = find_crosses_for_stock(stock['Code'], stock['Name'], start_dt, end_dt, short_period, long_period, cross_type)
                return results if results else []
            except Exception:
                return []
        
        # 모든 결과를 flat list로 수집
        all_results_list = execute_parallel_analysis_with_timeout(
            analyze_cross_for_stock, 
            tickers, 
            max_workers=20,  # 성능 개선을 위해 10에서 20으로 증가
            timeout=240      # 4분 타임아웃
        )
        
        # 중첩 리스트를 평탄화
        all_results = []
        for result_list in all_results_list:
            if isinstance(result_list, list):
                all_results.extend(result_list)
            elif result_list:  # 단일 결과인 경우
                all_results.append(result_list)

        # 결과가 있는 경우에만 정렬 수행
        if all_results:
            try:
                # 유효한 딕셔너리 결과만 필터링
                valid_results = [r for r in all_results if isinstance(r, dict) and 'date' in r and 'name' in r]
                if valid_results:
                    valid_results.sort(key=lambda x: x['date'])
                    all_results = valid_results
                    print(f"✅ 분석 완료: {len(all_results)}개 종목에서 크로스 발견")
                else:
                    print("✅ 분석 완료: 유효한 크로스 결과 없음")
                    all_results = []
            except Exception as e:
                print(f"❌ 결과 정렬 중 오류: {e}")
                all_results = []

        if output_format == 'simple':
            if all_results:
                result_dict = defaultdict(list)
                for r in all_results:
                    if isinstance(r, dict) and 'name' in r and 'date' in r:
                        result_dict[r['name']].append(r['date'])
                return dict(result_dict)
            else:
                return {}
        else:
            return all_results if all_results else []

# ----------------------------Phase 3 함수들----------------------------

def get_total_trading_amount(date: str, market: str = "KRX") -> Optional[float]:
    """
    지정된 날짜의 전체 시장 거래대금 합계를 조회합니다.
    
    Args:
        date: 조회 날짜 (YYYY-MM-DD)
        market: 시장 ("KRX", "KOSPI", "KOSDAQ")
    
    Returns:
        전체 거래대금 합계 (원) 또는 None
    """
    try:
        print(f"📊 {date} {market} 시장 거래대금을 조회합니다...")
        
        target_date = validate_and_normalize_date(date)
        
        # safe_fdr_call을 사용하여 주식 리스트 조회
        try:
            if market == "KRX":
                stock_df = safe_fdr_call(lambda: fdr.StockListing('KRX'))
            elif market == "KOSPI":
                stock_df = safe_fdr_call(lambda: fdr.StockListing('KOSPI'))
            elif market == "KOSDAQ":
                stock_df = safe_fdr_call(lambda: fdr.StockListing('KOSDAQ'))
            else:
                stock_df = safe_fdr_call(lambda: fdr.StockListing('KRX'))
                
            if stock_df is None or stock_df.empty:
                print("❌ 주식 리스트 조회 실패")
                return None
                
        except Exception as e:
            print(f"❌ 주식 리스트 조회 오류: {e}")
            return None
        
        # 거래대금 합계 계산을 위한 병렬 처리
        stock_df = stock_df[stock_df['Market'].notna()]
        tickers = stock_df[['Code', 'Name']].to_dict('records')
        
        def get_stock_trading_amount(stock):
            ticker = stock['Code']
            try:
                # safe_fdr_call을 사용하여 개별 종목 데이터 조회
                stock_data = safe_fdr_call(lambda: fdr.DataReader(ticker, target_date.strftime('%Y-%m-%d'), target_date.strftime('%Y-%m-%d')))
                
                if stock_data is not None and not stock_data.empty and target_date.strftime('%Y-%m-%d') in stock_data.index.astype(str):
                    row = stock_data.loc[target_date.strftime('%Y-%m-%d')]
                    close_price = row['Close']
                    volume = row['Volume']
                    # 거래대금 = 종가 × 거래량
                    trading_amount = close_price * volume
                    return trading_amount
                return 0
            except Exception as e:
                # print(f"종목 {ticker} 거래대금 조회 실패: {e}")
                return 0
        
        # 병렬 처리로 모든 종목의 거래대금 계산
        trading_amounts = execute_parallel_analysis_with_timeout(
            get_stock_trading_amount,
            tickers,
            max_workers=20,
            timeout=300  # 5분 타임아웃
        )
        
        total_amount = sum(amount for amount in trading_amounts if amount and amount > 0)
        
        print(f"✅ 총 거래대금: {total_amount:,.0f}원 ({total_amount/100000000:,.1f}억원)")
        
        return total_amount
        
    except Exception as e:
        print(f"거래대금 조회 오류: {e}")
        return None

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
        print(f"📊 복합 조건 검색을 시작합니다... ({len(criteria_list)}개 조건)")
        
        all_stocks = set()
        first_criteria = True
        
        for i, criteria in enumerate(criteria_list):
            print(f"🔍 조건 {i+1}: {criteria}")
            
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
            elif criteria["type"] == "volume":
                stocks = get_satisfied_stocks(
                    date, "volume", market,
                    min_val=criteria.get("min_val"),
                    max_val=criteria.get("max_val")
                )
            elif criteria["type"] == "close":
                stocks = get_satisfied_stocks(
                    date, "close", market,
                    min_val=criteria.get("min_val"),
                    max_val=criteria.get("max_val")
                )
            else:
                print(f"⚠️ 지원하지 않는 조건 타입: {criteria['type']}")
                continue
            
            if stocks:
                stock_set = set(stocks)
                print(f"✅ 조건 {i+1} 만족 종목: {len(stock_set)}개")
                
                if first_criteria:
                    all_stocks = stock_set
                    first_criteria = False
                else:
                    all_stocks = all_stocks.intersection(stock_set)
                    print(f"🔗 교집합 결과: {len(all_stocks)}개")
            else:
                print(f"❌ 조건 {i+1}을 만족하는 종목이 없습니다.")
                return []  # 하나라도 조건 만족 종목이 없으면 빈 리스트
        
        result = list(all_stocks)
        print(f"✅ 최종 복합 조건 만족 종목: {len(result)}개")
        
        return result
        
    except Exception as e:
        print(f"복합 조건 검색 오류: {e}")
        return None


def fetch_today_news() -> List[Dict[str, str]]:
    """
    네이버 금융 뉴스 메인 페이지에서 최신 뉴스 기사를 가져옵니다.
    """
    url = "https://finance.naver.com/news/mainnews.naver"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"}
    
    try:
        resp = requests.get(url, headers=headers, timeout=10) # 타임아웃 추가
        resp.raise_for_status() # HTTP 오류가 발생하면 예외 발생
    except requests.exceptions.RequestException as e:
        print(f"Error fetching news: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")

    # 스크린샷과 이전 대화에서 확인된 가장 유력한 셀렉터
    # ".newsList dd.articleSubject a" 또는 ".mainNewsList dd.articleSubject a"
    # 두 가지 가능성을 모두 시도해보고, 먼저 찾아지는 것을 사용합니다.

    items = soup.select(".newsList dd.articleSubject a")
    if not items:
        items = soup.select(".mainNewsList dd.articleSubject a")

    news_list = []
    for a in items:
        title = a.get_text(strip=True)
        link = "https://finance.naver.com" + a["href"]
        news_list.append({"title": title, "url": link})
    
    return news_list


# -----------------------------------------------------------------------------
# !!! 필독: 여기에 발급받은 클라이언트 ID와 Secret을 입력해야 합니다 !!!
# -----------------------------------------------------------------------------
NAVER_CLIENT_ID = "MxAr9lzsdqg20nYxHldA"     # 본인의 클라이언트 ID로 변경
NAVER_CLIENT_SECRET = "6x4G6Y8bA1" # 본인의 클라이언트 Secret으로 변경
# -----------------------------------------------------------------------------

def search_naver_news_api(keyword: str, display_count: int = 10, sort_type: str = "date") -> List[Dict[str, str]]:
    """
    네이버 뉴스 검색 API를 사용하여 특정 키워드에 대한 뉴스 기사를 검색하고,
    제목 및 본문(snippet)에서 키워드 관련성을 강화하여 필터링합니다.

    Args:
        keyword (str): 검색할 키워드.
        display_count (int): 가져올 뉴스 기사 수 (최대 100개).
        sort_type (str): 정렬 방식 ('sim' - 유사도순, 'date' - 날짜순).

    Returns:
        List[Dict[str, str]]: 필터링된 뉴스 기사 목록 (제목, URL).
    """
    # print(f"--- 네이버 뉴스 API로 '{keyword}' 뉴스 검색 시작 (최대 {display_count}건, 정렬: {sort_type}) ---")

    if NAVER_CLIENT_ID == "YOUR_NAVER_CLIENT_ID" or NAVER_CLIENT_SECRET == "YOUR_NAVER_CLIENT_SECRET":
        print("오류: NAVER_CLIENT_ID 또는 NAVER_CLIENT_SECRET을 본인의 값으로 변경해주세요.")
        return []

    url = "https://openapi.naver.com/v1/search/news.json"
    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET
    }
    params = {
        "query": keyword,
        "display": display_count,
        "sort": sort_type
    }

    news_results = []
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        response.raise_for_status() # HTTP 오류 발생 시 예외 발생
        
        data = response.json()
        
        if "items" in data:
            keyword_lower = keyword.lower()
            
            for item in data["items"]:
                title = BeautifulSoup(item.get("title", ""), "html.parser").get_text(strip=True)
                description = BeautifulSoup(item.get("description", ""), "html.parser").get_text(strip=True)
                link = item.get("link", "") 

                # 디버그 출력 제거 또는 주석 처리
                # print(f"  DEBUG: API 수신 - 제목: '{item.get('title', '')}', 링크: '{item.get('link', '')}'")
                
                title_lower = title.lower()
                description_lower = description.lower()

                is_related = False
                if keyword_lower in title_lower:
                    is_related = True 
                    
                    # 제목에 키워드 있고, 본문에도 키워드 있으면 더 관련성 높다고 간주 (강화된 필터링)
                    if keyword_lower in description_lower:
                        # 특정 키워드 ('카카오')에 대한 맞춤형 필터링 (필요시 활성화)
                        # if "카카오" in keyword_lower: 
                        #     if not any(sub_keyword in description_lower for sub_keyword in ["주가", "증권", "투자", "매출", "영업이익", "사업"]):
                        #         is_related = False 
                        # print(f"  DEBUG: 제목과 본문 모두 키워드 '{keyword}' 포함: {title}") # 디버그 출력 제거
                        pass
                        
                if is_related:
                    if link: 
                        news_results.append({"title": title, "url": link})
                    # else: # 디버그 출력 제거
                        # print(f"  DEBUG: 제목은 관련성이 있으나 링크가 없어 스킵됨: {title}") 
                # else: # 디버그 출력 제거
                    # print(f"  DEBUG: 제목에 키워드 '{keyword}'가 없거나 관련성이 낮아 필터링됨: {title}")

                if len(news_results) >= display_count:
                    break 

            # print(f"DEBUG: 네이버 API로 최종 필터링된 기사 {len(news_results)}개.") # 디버그 출력 제거
        else:
            print(f"API 응답에 'items'가 없습니다: {data}") # 이 부분은 API 오류 시 필요할 수 있으므로 남겨둠

    except requests.exceptions.RequestException as e:
        print(f"API 요청 중 오류 발생: {e}")
    except json.JSONDecodeError:
        print(f"API 응답 JSON 파싱 오류: {response.text}")
    except Exception as e:
        print(f"예상치 못한 오류 발생: {e}")

    # print(f"--- 네이버 뉴스 API 검색 완료: 총 {len(news_results)}개 기사 ---") # 디버그 출력 제거
    return news_results