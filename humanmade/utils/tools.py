import yfinance as yf
from typing import Optional, Tuple
import pandas as pd
import FinanceDataReader as fdr
from datetime import timedelta, datetime
import pandas_ta as ta
from concurrent.futures import ThreadPoolExecutor, as_completed
from pandas.tseries.offsets import BDay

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
    tickers = stock_df[['Code', 'Name'].to_dict('records')]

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

    # print(f"{market} 시장의 전체 {len(tickers)}개 종목에 대한 분석을 시작합니다")
    
    # 병렬로 연산
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_stock = {executor.submit(analyze_stock, stock): stock for stock in tickers}
        
        for future in as_completed(future_to_stock):
            result = future.result()
            if result:
                results.append(result)

    print("분석이 완료되었습니다.")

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

    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(check_bollinger_touch, stock) for stock in tickers]
        for future in as_completed(futures):
            result = future.result()
            if result:
                results.append(result)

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

    if threshold > 100:
        threshold /= 100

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
    
    # 병렬 처리
    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(analyzed_volume_change, stock) for stock in tickers]
        
        for future in as_completed(futures):
            result = future.result()
            if result:
                results.append(result)
                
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
        

'''
TODO:
- [ ] 2024-08-02에 거래량이 20일 평균 대비 500% 이상 급증한 종목을 알려줘
- [ ] 2024-09-11부터 2024-10-11까지 데드크로스가 발생한 종목을 알려줘
- [ ] 2025-03-05에 볼린저 밴드 하단/상단에 터치한 종목을 알려줘
- [X] 2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘
- [ ] 현대백화점에서 2024-06-01부터 2025-06-30까지 골든크로스가 몇번 발생했어?
- [ ] 디에이치엑스컴퍼니이 2024-06-01부터 2025-06-30까지 데드크로스 또는 골든크로스가 몇번 발생했어?
- [ ] 2025-02-10부터 2025-03-12까지 데드크로스가 발생한 종목을 알려줘
'''