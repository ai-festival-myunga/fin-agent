from typing import TypedDict, Optional, List, Union, Dict

class AgentState(TypedDict):
    """ 에이전트 상태 관리 """
    
    # 입력
    user_query: str
    
    # 의도 분석 결과
    intent: str
    company_name: str
    ticker: str
    date: str
    start_date: Optional[str]  # 기간 검색 시작일
    end_date: Optional[str]    # 기간 검색 종료일
    market: str # "KRX", "KOSPI", "KOSDAQ", "KONEX"
    threshold_percent: Optional[float] # 거래량 증가율 기준
    price_type: str # "open", "close", "volume", "all" 중 하나
    
    # 상세 조건들
    condition_type: str # "price_range", "change_rate", "volume_absolute", "rsi", "bollinger" ...
    price_min: Optional[float] # 가격 범위 검색용 e.g. "5만원 이상 종목 찾아줘"
    price_max: Optional[float]
    change_rate_min: Optional[float] # 등락율 조건
    change_rate_max: Optional[float]
    volume_absolute_min: Optional[int] # 거래량 범위 검색용 e.g. "거래량 "100만 주 이상 종목은?"
    volume_absolute_max: Optional[int]
    rsi_threshold: Optional[float] # RSI 임계값
    rsi_condition: Optional[str] # "overbought" (과매수), "oversold" (과매도)
    period: Optional[int]
    band_type: Optional[str] # "upper", "lower"
    change_type: Optional[str] # "surge" (급등), "plunge" (급락), "both" (모두)
    volume_threshold: Optional[float] # 거래량 변화 임계값
    output_format: Optional[str] # "simple" (간단), "detailed" (자세한 정보)
    
    # 데이터 조회 결과
    stock_price: Optional[float]
    open_price: Optional[float] # 시가
    close_price: Optional[float] # 종가
    high_price: Optional[float] # 고가
    low_price: Optional[float] # 저가
    volume: Optional[int] # 거래량
    volume_top_stocks: Optional[List[str]] # 거래량 상위 종목들
    volume_change_stocks: Optional[List[str]] # 거래량 변화 종목들
    stock_data: Optional[dict] # 상세 주가 정보 (OHLCV + 지표)
    filtered_stocks: Optional[List[str]] # 조건 만족 종목들
    satisfied_stocks: Optional[List[str]] # get_stocks_by_criteria 결과 종목들
    market_stats: Optional[dict]  # 시장 통계 정보 e.g. "오늘 시장 어때?" 정보들
    ma_break_stocks: Optional[List[str]]
    bollinger_touch_stocks: Optional[List[str]]
    error_message: Optional[str]
    min_val: Optional[float]
    max_val: Optional[float]
    criteria_price_type: Optional[str]
    
    # Phase 1 추가 필드들 - 개수 인식
    count_requested: Optional[bool]
    specific_count: Optional[int] 
    stock_count: Optional[int]
    total_count: Optional[int]
    
    # Phase 1 추가 필드들 - KOSPI 지수
    index_type: Optional[str]  # "KOSPI" 또는 "KOSDAQ"
    market_index_value: Optional[float]  # 지수 값
    
    # Phase 1 추가 필드들 - 거래대금
    trading_amount: Optional[float]  # 전체 거래대금 (원)
    trading_amount_billion: Optional[float]  # 거래대금 (억원)
    
    # Phase 1 추가 필드들 - 극값 종목
    extreme_type: Optional[str]  # "highest" 또는 "lowest"
    extreme_criteria: Optional[str]  # "price", "volume", "change_rate" 등
    extreme_stock_name: Optional[str]  # 극값 종목명
    extreme_stock_value: Optional[float]  # 극값
    
    # Phase 3 추가 필드들 - 복합 조건
    criteria_list: Optional[List[dict]]  # 복합 조건 리스트
    multiple_criteria_stocks: Optional[List[str]]  # 복합 조건 만족 종목들
    
    # 뉴스 관련 필드들
    category_keyword: Optional[str]  # 분야별 뉴스 검색 키워드
    
    # 이동평균 크로스 분석 필드들
    short_period: Optional[int]  # 단기 이동평균 기간 (기본값: 5)
    long_period: Optional[int]   # 장기 이동평균 기간 (기본값: 20)
    cross_type: Optional[str]    # 크로스 타입: "golden", "dead", "both"
    
    # 이동평균 크로스 분석 결과
    cross_analysis_results: Optional[Union[List, Dict, int]]  # 크로스 분석 결과
    
    # 최종 응답
    final_answer: str
    
    # 메타데이터
    step: Optional[str]
    success: Optional[bool]
