import yfinance as yf
from typing import Optional, Tuple
import pandas as pd
import FinanceDataReader as fdr
from datetime import timedelta, datetime
import pandas_ta as ta
from concurrent.futures import ThreadPoolExecutor, as_completed

def get_n_business_days_ago(n):
    """ 오늘로부터 n 영업일 전을 계산 """
    today = datetime.today()
    business_days = pd.bdate_range(end=today, periods=n + 1)
    target_date = business_days[0]
    return target_date.strftime('%Y-%m-%d')

# ----------------------------단순 조회----------------------------

def get_stock_ohlcv_at_date(ticker: str, date: str) -> Optional[Tuple[float, float, float, float, int]]:
    """ 지정된 티커와 날짜의 주식 시가, 종가, 거래량 가져옴 """
    
    try:
        target_date = pd.to_datetime(date)
        today = pd.Timestamp.now()
            
        # yfinance 조회
        stocks_df = yf.Ticker(ticker)
        
        if target_date > today:
            # 미래 날짜인 경우 가장 최근 거래일 사용
            print(f"Info: {date}는 미래 날짜입니다. 가장 최근 거래일 데이터를 사용합니다.")
            target_date = today
            hist = stocks_df.history(period="5d")
        else:
            # 오늘 또는 과거 조회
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
        target_date = pd.to_datetime(date)
        today = pd.Timestamp.now()

        if target_date > today:
            # 미래 날짜인 경우 가장 최근 거래일 사용
            print(f"Info: {date}는 미래 날짜입니다. 가장 최근 거래일 데이터를 사용합니다.")
            target_date = today

        stocks_df = fdr.StockListing(market, target_date.strftime('%Y-%m-%d'))
        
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


def top_n_by_change_rate(df: pd.DataFrame, n: int, direction: str = "rising") -> List[Tuple[str, float]]:
    """ 해당일 상승률/하락률률 topN """
    # 사용할 컬럼명 고정
    ratio_col = "ChangesRatio" if "ChangesRatio" in df.columns else "ChagesRatio"

    # 숫자형으로 변환 후 NaN 제거
    df = df.copy()
    df[ratio_col] = pd.to_numeric(df[ratio_col], errors="coerce")
    df = df.dropna(subset=[ratio_col])

    # 정렬: 상승은 내림, 하락은 오름
    ascending = (direction == "falling")
    df_sorted = df.sort_values(ratio_col, ascending=ascending)

    # 상위 n개, 튜플 리스트 반환
    top = df_sorted.head(n)
    return list(zip(top["Name"], top[ratio_col].round(2)))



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


'''
TODO:
- 2025-06-23에 상승한 종목은 몇 개인가?
- 2025-01-20에서 KOSPI에서 상승률 높은 종목 5개는?
- 2024-07-15 KOSPI 지수는?
- 2024-07-30 KOSPI 시장에서 상승한 종목 수는?
- 2024-12-04 전체 시장 거래대금은?
- 2025-02-15 KOSPI 시장에서 가장 비싼 종목은?
'''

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

def filter_by_change_rate(df: pd.DataFrame, min_val: Optional[float], max_val: Optional[float]) -> pd.DataFrame:
    """ 등락율 조건 검색 """
    conditions = pd.Series(True, index=df.index)
    
    if min_val is not None:
        conditions &= (df['ChagesRatio'] >= min_val)
        
    if max_val is not None:
        conditions &= (df['ChagesRatio'] <= max_val)
        
    return df[conditions]['ChagesRatio'].tolist()

# 위의 filter 함수들을 사용해 조건 검색
def get_satisfied_stocks(date: str, price_type: str, market: str = "KRX", **kwargs) -> Optional[list[str]]:
    """ 조건에 맞는 주식들 조회 """
    
    target_date = pd.to_datetime(date)
    today = pd.Timestamp.now()

    if target_date > today:
        # 미래 날짜인 경우 가장 최근 거래일 사용
        print(f"Info: {date}는 미래 날짜입니다. 가장 최근 거래일 데이터를 사용합니다.")
        target_date = today

    stocks_df = fdr.StockListing(market, target_date.strftime('%Y-%m-%d'))
    
    filter_map = {
        'open': filter_by_open_price,
        'high': filter_by_high_price,
        'low': filter_by_low_price,
        'close': filter_by_close_price,
        'volume': filter_by_volume,
        'chage_rate': filter_by_change_rate
    }
    
    filter_function = filter_map.get(price_type)
    
    if filter_function:
        return filter_function(stocks_df, **kwargs)
    else:
        raise ValueError(f"지원하지 않는 price_type 입니다: {price_type}")
    
# ----------------------------시그널 감지----------------------------

def get_rsi_stocks_all(date: str, threshold: float, condition: str, market: str = "KRX") -> Optional[Tuple[list[str]]]:
    """ FinanceDataReader 사용해서 RSI 조회 """

    # 종목 리스트 가져오기
    all_stocks = fdr.StockListing(market)

    # 날짜 설정
    end_date = pd.to_datetime(date)
    start_date = end_date - timedelta(days=28)

    # 병렬로 종목 데이터 수집
    def fetch_stock_rsi(code, name):
        try:
            # FinanceDataReader로 데이터 가져오기
            df = fdr.DataReader(code, start_date, end_date)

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

    # 병렬 처리
    results = []
    batch_size = 100  # 한 번에 처리할 종목 수

    with ThreadPoolExecutor(max_workers=20) as executor:
        # 배치로 나누어 처리 (메모리 관리)
        for i in range(0, len(all_stocks), batch_size):
            batch = all_stocks.iloc[i:i+batch_size]

            futures = {
                executor.submit(fetch_stock_rsi, row['Code'], row['Name']): row['Code']
                for _, row in batch.iterrows()
            }

            for future in as_completed(futures):
                result = future.result()
                if result:
                    results.append(result)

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