import yfinance as yf
from typing import Optional, Tuple
import pandas as pd
import FinanceDataReader as fdr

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
