
- [ ]  Q1: 2025-06-23에 상승한 종목은 몇 개인가?
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-06-23에 상승한 종목은 몇 개인가?
        
        [질문] 2025-06-23에 상승한 종목은 몇 개인가?
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-06-23'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2025-06-23",
                "criteria_price_type": "change_rate",
                "min_val": 0
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2025-06-23",
                "criteria_price_type": "change_rate",
                "min_val": 0
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-06-23, price_type=change_rate, market=KRX
        🔍 [DEBUG] kwargs={}
        
        [답변]
        삼성전자, SK하이닉스, LG에너지솔루션, 삼성바이오로직스, 한화에어로스페이스, 현대차, 삼성전자우, KB금융, 기아, 두산에너빌리티, 셀트리온, NAVER, HD현대중공업, 신한지주, 삼성물산, 현대모비스, POSCO홀딩스, 하나금융지주, 삼성생명, 알테오젠
        ```
        
    
    **“몇 개” 인식 못함**
    
    get_statisfied_stock에서 change_rate 의 min을 0으로 해서 상승한걸 찾은건 잘했음
    하지만 “몇 개”를 인식 못했음
    
    1. 마지막에 질문과 함수로 구한 자료를 가지고 llm이 답변 생성을 하거나
    2. “개” 라는 단어를 인식해서 어떻게 하던가
    
    이정도 해결 방법이 있을 것 같음
    
- [ ]  Q2: 2025-01-20에서 KOSPI에서 상승률 높은 종목 5개는?
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-01-20에서 KOSPI에서 상승률 높은 종목 5개는?
        
        [질문] 2025-01-20에서 KOSPI에서 상승률 높은 종목 5개는?
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-01-20'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "start_date": "2025-01-20",
                "criteria_price_type": "change_rate",
                "min_val": 0,
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "start_date": "2025-01-20",
                "criteria_price_type": "change_rate",
                "min_val": 0,
                "output_format": "simple"
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-01-20, price_type=change_rate, market=KOSPI
        🔍 [DEBUG] kwargs={}
        
        [답변]
        삼성전자, SK하이닉스, LG에너지솔루션, 삼성바이오로직스, 한화에어로스페이스, 현대차, 삼성전자우, KB금융, 기아, 두산에너빌리티, 셀트리온, NAVER, HD현대중공업, 신한지주, 삼성물산, 현대모비스, POSCO홀딩스, 하나금융지주, 삼성생명, 한화오션
        ```
        
    
    **5개 인식 못함**
    
    Q1과 마찬가지
    
- [ ]  Q3: 2024-07-15 KOSPI 지수는?
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-07-15 KOSPI 지수는?
        
        [질문] 2024-07-15 KOSPI 지수는?
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-07-15'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "general_question",
            "entities": {
                "date": "2024-07-15",
                "market": "KOSPI"
            }
        }
        🔍 추출된 JSON: {
            "intent": "general_question",
            "entities": {
                "date": "2024-07-15",
                "market": "KOSPI"
            }
        }
        
        [답변]
        알 수 없는 요청입니다. 조금 더 자세히 말씀해주시겠어요?
        ```
        
    
    KOSPI 지수를 물어봤는데 이걸 종목의 market이고 종목 이름은 주어지지 않은 걸로 이해함
    
    `get_stock_ohlcv_at_date`   이 함수에 KOSPI: “^KS11”, KOSDAQ: “^KQ11”로 하면 지수의 ohlcv를 얻을 수 있는데 보통 지수 물어보는건 종가 기준이라서 close 값 return 하면 될듯 함
    
- [ ]  Q4: 2024-07-30 KOSPI 시장에서 상승한 종목 수는?
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-07-30 KOSPI 시장에서 상승한 종목 수는?
        
        [질문] 2024-07-30 KOSPI 시장에서 상승한 종목 수는?
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-07-30'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "change_type": "rise",
                "start_date": "2024-07-30",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "change_type": "rise",
                "start_date": "2024-07-30",
                "output_format": "simple"
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2024-07-30, price_type=None, market=KOSPI
        🔍 [DEBUG] kwargs={}
        
        [답변]
        조건 검색 중 오류가 발생했습니다: 지원하지 않는 price_type 입니다: None
        ```
        
    
    조건 검색 중 오류가 발생했습니다: 지원하지 않는 price_type 입니다: None
    
    이건 아예 어디선가 오류가 뜨는거라서 한번 로직같은걸 자세히 봐야 할 것 같아
    
    이것도 Q1과 같은 해결책이 있을 것 같아
    

- [ ]  Q5: 2024-12-04 전체 시장 거래대금은?
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-12-04 전체 시장 거래대금은?
        
        [질문] 2024-12-04 전체 시장 거래대금은?
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-12-04'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_top_volume_stocks",
            "entities": {
                "start_date": "2024-12-04",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_top_volume_stocks",
            "entities": {
                "start_date": "2024-12-04",
                "output_format": "simple"
            }
        }
        
        [답변]
        동양철관, 국일제지, 하이스틸, 이렘, 현대약품, 이스트아시아홀딩스, SGA, 디와이씨, 폴라리스세원, 리튬포어스, 하이드로리튬, 삼성전자, 제이엔케이글로벌, 우양, 피코그램, HD현대인프라코어, 형지글로벌, KR모터스, 도우인시스, 아이비젼웍스
        ```
        

거래대금을 인식하지 못한 것 같아

```python
def get_total_trading_amount(date, market):
    """
    지정한 날짜의 전체 시장 거래대금 합계를 계산합니다.
    (market: "KOSPI" or "KOSDAQ")
    """
    df = stock.get_market_ohlcv(date, market=market)
    return df["거래대금"].sum()
```

이런 코드로 해결할 수 있을 듯 해 (다른, 더 좋은 방법 환영)

- [ ]  Q6: 2025-02-15 KOSPI 시장에서 가장 비싼 종목은?
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-02-15 KOSPI 시장에서 가장 비싼 종목은?
        
        [질문] 2025-02-15 KOSPI 시장에서 가장 비싼 종목은?
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-02-15'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "criteria_price_type": "high",
                "output_format": "simple",
                "start_date": "2025-02-15"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "criteria_price_type": "high",
                "output_format": "simple",
                "start_date": "2025-02-15"
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-02-15, price_type=high, market=KOSPI
        🔍 [DEBUG] kwargs={}
        
        [답변]
        삼성전자, SK하이닉스, LG에너지솔루션, 삼성바이오로직스, 한화에어로스페이스, 현대차, 삼성전자우, KB금융, 기아, 두산에너빌리티, 셀트리온, NAVER, HD현대중공업, 신한지주, 삼성물산, 현대모비스, POSCO홀딩스, 하나금융지주, 삼성생명, 한화오션
        ```
        
    
    debug를 보면 kwargs에 잘 전달이 안되는 것 같고 답변도 틀렸어
    
    `get_most_xx` 함수를 만들었으니 이걸 사용하도록 states.py, nodes.py, agent.py, intent_parser.py 에 적용하면 될 것 같아
    

- [ ]  Q7: 2025-05-14에 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-05-14에 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
        
        [질문] 2025-05-14에 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-05-14'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_volume_change_stocks",
            "entities": {
                "start_date": "2025-05-14",
                "threshold_percent": 300,
                "change_type": "both",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_volume_change_stocks",
            "entities": {
                "start_date": "2025-05-14",
                "threshold_percent": 300,
                "change_type": "both",
                "output_format": "simple"
            }
        }
        ```
        
    
    **무한로딩걸림**
    
    intent는 올바르게 분석한 것 같은데 change_type이 왜 both인지 모르겠네 “증가한”이라는 말이 있는데 
    그리고 내가 local에서 `print(get_volume_change_stocks("2025-05-14",  1, "surge", 300))` 이렇게 실행해봤을 땐 2분정도 걸려서 답이 나왔는데 이 답변은 훨씬걸리는데 이유를 모르겠어
    

- [ ]  Q8: 2024-08-30에 등락률이 +5% 이상이면서 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-05-14에 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
        
        [질문] 2025-05-14에 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-05-14'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_volume_change_stocks",
            "entities": {
                "start_date": "2025-05-14",
                "threshold_percent": 300,
                "change_type": "both",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_volume_change_stocks",
            "entities": {
                "start_date": "2025-05-14",
                "threshold_percent": 300,
                "change_type": "both",
                "output_format": "simple"
            }
        }
        ```
        
    
    **무한로딩걸림**
    
    등락률 5% 이상인거 구하는건 가능하고 거래량 전날대비 300%도 가능할 것 같은데 이거 두개를 어떻게 같이 해야할지 모르겠어
    
- [ ]  Q9: 2024-11-22에 거래량이 2000만주 이상인 종목을 모두 보여줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-11-22에 거래량이 2000만주 이상인 종목을 모두 보여줘
        
        [질문] 2024-11-22에 거래량이 2000만주 이상인 종목을 모두 보여줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-11-22'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2024-11-22",
                "parameters": {
                    "volume": 2000000
                },
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2024-11-22",
                "parameters": {
                    "volume": 2000000
                },
                "output_format": "simple"
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2024-11-22, price_type=None, market=KRX
        🔍 [DEBUG] kwargs={}
        
        [답변]
        조건 검색 중 오류가 발생했습니다: 지원하지 않는 price_type 입니다: None
        ```
        
    
    debug를 보면 kwargs에 잘 전달이 안되는 것 같고
    
    조건 검색 중 오류가 발생했습니다: 지원하지 않는 price_type 입니다: None
    
    이건 아예 어디선가 오류가 뜨는거라서 한번 로직같은걸 자세히 봐야 할 것 같아
    

- [x]  Q10: 2024-09-09에 등락률이 -10% 이하인 종목을 모두 보여줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-09-09에 등락률이 -10% 이하인 종목을 모두 보여줘
        
        [질문] 2024-09-09에 등락률이 -10% 이하인 종목을 모두 보여줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-09-09'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2024-09-09",
                "criteria_price_type": "change_rate",
                "max_val": -10,
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2024-09-09",
                "criteria_price_type": "change_rate",
                "max_val": -10,
                "output_format": "simple"
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2024-09-09, price_type=change_rate, market=KRX
        🔍 [DEBUG] kwargs={'max_val': -10}
        
        [답변]
        부국증권, YG PLUS, 뉴파워프라즈마, SGA, 하이드로리튬, 리튬포어스, 하이퍼코퍼레이션, 아이오바이오, 엘에스스팩1호, 코셋, 럭스피아, 켈스, 타이드
        ```
        
    
    **올바르게 호출하고 결과 얻긴 했지만 모범답안과 다르기에 로직 확인 필요**
    
- [x]  Q11: 2025-06-25에 KOSPI 시장에서 등락률이 +10% 이상인 종목을 모두 보여줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-06-25에 KOSPI 시장에서 등락률이 +10% 이상인 종목을 모두 보여줘
        
        [질문] 2025-06-25에 KOSPI 시장에서 등락률이 +10% 이상인 종목을 모두 보여줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-06-25'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "start_date": "2025-06-25",
                "criteria_price_type": "change_rate",
                "min_val": 10
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "start_date": "2025-06-25",
                "criteria_price_type": "change_rate",
                "min_val": 10
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-06-25, price_type=change_rate, market=KOSPI
        🔍 [DEBUG] kwargs={'min_val': 10}
        
        [답변]
        HD현대인프라코어, 에스엘, HD현대건설기계, 풀무원, 세아제강, 넥스틸, 동양철관, 하이스틸
        ```
        
    
    **올바르게 호출하고 결과 얻긴 했지만 모범답안과 다르기에 로직 확인 필요**
    
- [x]  Q:12 2025-05-16에 종가가 10만원 이상 20만원 이하인 종목을 모두 보여줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-05-16에 종가가 10만원 이상 20만원 이하인 종목을 모두 보여줘
        
        [질문] 2025-05-16에 종가가 10만원 이상 20만원 이하인 종목을 모두 보여줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-05-16'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2025-05-16",
                "criteria_price_type": "close",
                "min_val": 100000,
                "max_val": 200000,
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2025-05-16",
                "criteria_price_type": "close",
                "min_val": 100000,
                "max_val": 200000,
                "output_format": "simple"
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-05-16, price_type=close, market=KRX
        🔍 [DEBUG] kwargs={'min_val': 100000, 'max_val': 200000}
        
        [답변]
        KB금융, 기아, 셀트리온, 삼성물산, 삼성생명, 메리츠금융지주, 현대로템, SK스퀘어, SK이노베이션, KT&G, 삼성SDI, 삼성에스디에스, 포스코퓨처엠, HD현대, 현대글로비스, 에코프로비엠, 삼성전기, 유한양행, DB손해보험, 한국금융지주
        ```
        

- [ ]  Q:13 2024-08-02에 거래량이 20일 평균 대비 500% 이상 급증한 종목을 알려줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-08-02에 거래량이 20일 평균 대비 500% 이상 급증한 종목을 알려줘
        
        [질문] 2024-08-02에 거래량이 20일 평균 대비 500% 이상 급증한 종목을 알려줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-08-02'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_volume_change_stocks",
            "entities": {
                "start_date": "2024-08-02",
                "threshold_percent": 500,
                "change_type": "surge",
                "period": 20
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_volume_change_stocks",
            "entities": {
                "start_date": "2024-08-02",
                "threshold_percent": 500,
                "change_type": "surge",
                "period": 20
            }
        }
        ```
        
    
    **무한로딩걸림**
    
    내가 local에서 `print(get_volume_change_stocks("2025-05-14",  1, "surge", 300))` 이렇게 실행해봤을 땐 2분정도 걸려서 답이 나왔는데 이 답변은 훨씬걸리는데 이유를 모르겠어
    
- [ ]  Q:14 2024-09-11부터 2024-10-11까지 데드크로스가 발생한 종목을 알려줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-09-11부터 2024-10-11까지 데드크로스가 발생한 종목을 알려줘
        
        [질문] 2024-09-11부터 2024-10-11까지 데드크로스가 발생한 종목을 알려줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-09-11'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "start_date": "2024-09-11",
                "end_date": "2024-10-11",
                "cross_type": "dead"
            }
        }
        🔍 추출된 JSON: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "start_date": "2024-09-11",
                "end_date": "2024-10-11",
                "cross_type": "dead"
            }
        }
        ```
        
    
    **무한로딩걸림**
    
    `print(detect_moving_average_cross(start_date="2024-09-11", end_date="2024-10-11", cross_type="dead"))` 내가 local 에서 이렇게 실행했을 땐 2분정도 걸려서 답이 나왔는데 이 답변은 훨씬 오래 걸리는 이유를 모르겠어
    
- [ ]  Q:15 2025-03-05에 볼린저 밴드 하단/상단에 터치한 종목을 알려줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-03-05에 볼린저 밴드 하단/상단에 터치한 종목을 알려줘
        
        [질문] 2025-03-05에 볼린저 밴드 하단/상단에 터치한 종목을 알려줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-03-05'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_bollinger_band_touch",
            "entities": {
                "start_date": "2025-03-05",
                "band_type": "both",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_bollinger_band_touch",
            "entities": {
                "start_date": "2025-03-05",
                "band_type": "both",
                "output_format": "simple"
            }
        }
        ```
        
    
    **무한로딩걸림**
    
    `print(get_bollinger_band_touch("2025-03-05", "upper"))` 내가 local에서 이렇게 실행해봤을 때 2분만에 답을 냈는데 이 답변은 훨씬 오래 걸리는 이유를 모르겠어
    
- [ ]  Q:16 2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘
        
        [질문] 2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-03-10'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2025-03-10",
                "criteria_price_type": "close",
                "min_val": 1.1,
                "period": 20,
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2025-03-10",
                "criteria_price_type": "close",
                "min_val": 1.1,
                "period": 20,
                "output_format": "simple"
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-03-10, price_type=close, market=KRX
        🔍 [DEBUG] kwargs={'min_val': 1.1}
        
        [답변]
        삼성전자, SK하이닉스, LG에너지솔루션, 삼성바이오로직스, 한화에어로스페이스, 현대차, 삼성전자우, KB금융, 기아, 두산에너빌리티, 셀트리온, NAVER, HD현대중공업, 신한지주, 삼성물산, 현대모비스, POSCO홀딩스, 하나금융지주, 삼성생명, 알테오젠
        ```
        
        이건 일단 함수를 잘못호출한 것 같아 “2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘” 이런 질문의 경우 `get_moving_average_break` 함수로 연결되어야 해
        
    
- [ ]  Q: 17 현대백화점에서 2024-06-01부터 2025-06-30까지 골든크로스가 몇번 발생했어?
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 현대백화점에서 2024-06-01부터 2025-06-30까지 골든크로스가 몇번 발생했어?
        
        [질문] 현대백화점에서 2024-06-01부터 2025-06-30까지 골든크로스가 몇번 발생했어?
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-06-01'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "company_name": "현대백화점",
                "ticker": "069960.KS",
                "start_date": "2024-06-01",
                "end_date": "2025-06-30",
                "short_period": 5,
                "long_period": 20,
                "cross_type": "both"
            }
        }
        🔍 추출된 JSON: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "company_name": "현대백화점",
                "ticker": "069960.KS",
                "start_date": "2024-06-01",
                "end_date": "2025-06-30",
                "short_period": 5,
                "long_period": 20,
                "cross_type": "both"
            }
        }
        "069960.KS" invalid symbol or has no data
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
        이건 내가 직접  `detect_moving_average_cross` 함수를 실행해보니까 뒤에 ticker 뒤에 .KS가 붙어서 발생하는 오류야
        
    
- [ ]  Q: 18 디에이치엑스컴퍼니이 2024-06-01부터 2025-06-30까지 데드크로스 또는 골든크로스가 몇번 발생했어?
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 디에이치엑스컴퍼니이 2024-06-01부터 2025-06-30까지 데드크로스 또는 골든크로스가 몇번 발생했어?
        
        [질문] 디에이치엑스컴퍼니이 2024-06-01부터 2025-06-30까지 데드크로스 또는 골든크로스가 몇번 발생했어?
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-06-01'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "company_name": "디에이치엑스컴퍼니",
                "ticker": "없음",
                "market": "KRX",
                "start_date": "2024-06-01",
                "end_date": "2025-06-30",
                "short_period": 5,
                "long_period": 20,
                "cross_type": "both"
            }
        }
        🔍 추출된 JSON: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "company_name": "디에이치엑스컴퍼니",
                "ticker": "없음",
                "market": "KRX",
                "start_date": "2024-06-01",
                "end_date": "2025-06-30",
                "short_period": 5,
                "long_period": 20,
                "cross_type": "both"
            }
        }
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
    
    **조건 만족 종목 없음** 이라고 뜨는데
    
    내가 직접 `detect_moving_average_cross("2024-06-01", "2025-06-30",ticker=None, name="디에이치엑스컴퍼니")` 이렇게 실행해보니 이름만 알고 ticker를 모를 때는 ticker=None을 해줘야 해
    
- [ ]  Q:19 2025-02-10부터 2025-03-12까지 데드크로스가 발생한 종목을 알려줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-02-10부터 2025-03-12까지 데드크로스가 발생한 종목을 알려줘
        
        [질문] 2025-02-10부터 2025-03-12까지 데드크로스가 발생한 종목을 알려줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-02-10'를 찾았습니다.
        🔍 LLM 응답 원본: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "start_date": "2025-02-10",
                "end_date": "2025-03-12",
                "cross_type": "dead"
            }
        }
        🔍 추출된 JSON: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "start_date": "2025-02-10",
                "end_date": "2025-03-12",
                "cross_type": "dead"
            }
        }
        ```
        
    
    **무한로딩걸림**
    
    `print(detect_moving_average_cross(start_date="2025-02-10", end_date="2025-03-12", cross_type="dead"))` 이렇게 실행할 때는 3분만에 실행이 되는데 이 에이전트에서는 너무 오래걸려