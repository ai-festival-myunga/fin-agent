# p

완성도: 68%
생성 일시: 2025년 7월 23일 오후 5:10
최종 편집자:: 병수 강
최종 업데이트 시간: 2025년 7월 25일 오전 11:51
생성자: 병수 강
카테고리: 전략 문서

- [x]  Q1: 2025-06-23에 상승한 종목은 몇 개인가?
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
            "intent": "get_stock_count",
            "entities": {
                "specific_date": "2025-06-23",
                "criteria_price_type": "change_rate",
                "min_val": 0,
                "count_requested": true
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stock_count",
            "entities": {
                "specific_date": "2025-06-23",
                "criteria_price_type": "change_rate",
                "min_val": 0,
                "count_requested": true
            }
        }
        📊 조건에 맞는 종목 개수를 조회합니다... (date: 2025-06-23, type: change_rate)
        🔧 State에서 가져온 값들: min_val=None, max_val=None
        🔧 최종 kwargs: {}
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-06-23, price_type=change_rate, market=KRX
        🔍 [DEBUG] kwargs={}
        ✅ 총 2875개 종목 발견
        
        [답변]
        2875개
        ```
        
    
- [x]  Q2: 2025-01-20에서 KOSPI에서 상승률 높은 종목 5개는?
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
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 0
                    }
                ],
                "count_requested": true,
                "specific_count": 5,
                "start_date": "2025-01-20",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 0
                    }
                ],
                "count_requested": true,
                "specific_count": 5,
                "start_date": "2025-01-20",
                "output_format": "simple"
            }
        }
        📊 조건에 맞는 종목 개수를 조회합니다... (date: 2025-01-20, type: change_rate)
        🔧 State에서 가져온 값들: min_val=0, max_val=None
        🔧 min_val 설정: 0
        🔧 최종 kwargs: {'min_val': 0}
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-01-20, price_type=change_rate, market=KOSPI
        🔍 [DEBUG] kwargs={'min_val': 0}
        ✅ 총 253개 종목 발견
        
        [답변]
        5개: SK하이닉스, LG에너지솔루션, 삼성바이오로직스, 한화에어로스페이스, KB금융
        ```
        
    
    **~~5개를 선정하긴 했지만 상승률로 5개인지는 모르겠음~~**
    
- [x]  Q3: 2024-07-15 KOSPI 지수는?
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
            "intent": "get_market_index",
            "entities": {
                "index_type": "KOSPI",
                "specific_date": "2024-07-15"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_market_index",
            "entities": {
                "index_type": "KOSPI",
                "specific_date": "2024-07-15"
            }
        }
        📈 KOSPI 지수를 조회합니다... (date: 2024-07-15)
        KOSPI 지수 (2024-07-15): 2,860.92
        
        [답변]
        2,860.92
        ```
        
    
- [x]  Q4: 2024-07-30 KOSPI 시장에서 상승한 종목 수는?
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
            "intent": "get_stock_count",
            "entities": {
                "market": "KOSPI",
                "count_requested": true,
                "specific_count": null,
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 0
                    }
                ],
                "start_date": "2024-07-30"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stock_count",
            "entities": {
                "market": "KOSPI",
                "count_requested": true,
                "specific_count": null,
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 0
                    }
                ],
                "start_date": "2024-07-30"
            }
        }
        📊 조건에 맞는 종목 개수를 조회합니다... (date: 2024-07-30, type: change_rate)
        🔧 State에서 가져온 값들: min_val=0, max_val=None
        🔧 min_val 설정: 0
        🔧 최종 kwargs: {'min_val': 0}
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2024-07-30, price_type=change_rate, market=KOSPI
        🔍 [DEBUG] kwargs={'min_val': 0}
        ✅ 총 253개 종목 발견
        
        [답변]
        253개
        ```
        

- [x]  Q5: 2024-12-04 전체 시장 거래대금은?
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
        🎯 키워드 기반 의도 판단: get_market_trading_amount
        🔍 LLM 응답 원본: {
            "intent": "get_market_trading_amount",
            "entities": {
                "date": "2024-12-04"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_market_trading_amount",
            "entities": {
                "date": "2024-12-04"
            }
        }
        💰 KRX 시장 거래대금을 조회합니다...
        📊 2024-12-04 KRX 시장 거래대금을 조회합니다...
        📊 총 2875개 항목 분석 시작 (최대 300초 대기)
        ⏳ 진행률: 10.0% (287/2875)
        ⏳ 진행률: 20.0% (574/2875)
        ❌ FDR 호출 오류: 404 Client Error: Not Found for url: https://query2.finance.yahoo.com/v8/finance/chart/0030R0?period1=1733238000&period2=1733324400&interval=1d&includeAdjustedClose=true
        ⏳ 진행률: 29.9% (861/2875)
        ⏳ 진행률: 39.9% (1148/2875)
        ⏳ 진행률: 49.9% (1435/2875)
        ⏳ 진행률: 59.9% (1722/2875)
        ⏳ 진행률: 69.9% (2009/2875)
        ⏳ 진행률: 79.9% (2296/2875)
        ⏳ 진행률: 89.8% (2583/2875)
        ❌ FDR 호출 오류: 404 Client Error: Not Found for url: https://query2.finance.yahoo.com/v8/finance/chart/0037T0?period1=1733238000&period2=1733324400&interval=1d&includeAdjustedClose=true
        ❌ FDR 호출 오류: 404 Client Error: Not Found for url: https://query2.finance.yahoo.com/v8/finance/chart/0004Y0?period1=1733238000&period2=1733324400&interval=1d&includeAdjustedClose=true
        ❌ FDR 호출 오류: 404 Client Error: Not Found for url: https://query2.finance.yahoo.com/v8/finance/chart/0041J0?period1=1733238000&period2=1733324400&interval=1d&includeAdjustedClose=true
        ⏳ 진행률: 99.8% (2870/2875)
        ✅ 분석 완료: 2692개 결과 수집 (총 2875/2875 처리)
        ✅ 총 거래대금: 19,651,345,030,437원 (196,513.5억원)
        
        [답변]
        196,513.5억원
        ```
        
    
    **~~4분정도 걸림, 속도 개선할 수 있으면 좋을듯~~**
    
- [x]  Q6: 2025-02-15 KOSPI 시장에서 가장 비싼 종목은?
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
        🎯 키워드 기반 의도 판단: get_extreme_stock
        🔍 LLM 응답 원본: {
            "intent": "get_extreme_stock",
            "entities": {
                "market": "KOSPI",
                "extreme_type": "highest",
                "extreme_criteria": "price",
                "specific_date": "2025-02-15",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_extreme_stock",
            "entities": {
                "market": "KOSPI",
                "extreme_type": "highest",
                "extreme_criteria": "price",
                "specific_date": "2025-02-15",
                "output_format": "simple"
            }
        }
        🔍 highest price 종목을 조회합니다...
        ✅ 극값 종목 발견: 삼양식품 (1323000)
        
        [답변]
        삼양식품 (1,323,000원)
        ```
        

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
        📊 거래량 변화 분석을 시작합니다. 잠시만 기다려주세요...
        📊 거래량 변화 분석을 시작합니다...
        📊 총 2876개 항목 분석 시작 (최대 180초 대기)
        ⏳ 진행률: 10.0% (287/2876)
        ⏳ 진행률: 20.0% (574/2876)
        ⏳ 진행률: 29.9% (861/2876)
        ⏳ 진행률: 39.9% (1148/2876)
        ⏳ 진행률: 49.9% (1435/2876)
        ⏳ 진행률: 59.9% (1722/2876)
        ⏳ 진행률: 69.9% (2009/2876)
        ⏳ 진행률: 79.8% (2296/2876)
        ⏳ 진행률: 89.8% (2583/2876)
        ❌ 병렬 처리 중 전체 오류: 176 (of 2876) futures unfinished
        ✅ 분석 완료: 2585개 결과 수집 (총 2700/2876 처리)
        ✅ 분석 완료: 2585개 종목 발견
        
        [답변]
        루트락, 대성파인텍, 질경이, 태림포장, 볼빅, 이비테크, 이삭엔지니어링, 씨엔플러스, 선바이오, 아이크래프트, 아이티센코어, 케이엘넷, 다스코, 금양그린파워, 대명에너지, 워트, 상아프론테크, SK이터닉스, 대림통상, KCTC
        ```
        
    
    **~~3분정도 걸림, 300% 증가한 종목이 2875 종목 중 2725라는데 말이 안됨~~**
    
    **수정하긴 했음 이젠 2585개인데 아직 확인 필요함**
    

- [x]  Q8: 2024-08-30에 등락률이 +5% 이상이면서 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
    - 실행결과
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-08-30에 등락률이 +5% 이상이면서 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
        
        [질문] 2024-08-30에 등락률이 +5% 이상이면서 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-08-30'를 찾았습니다.
        🎯 키워드 기반 의도 판단: get_stocks_by_multiple_criteria
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_multiple_criteria",
            "entities": {
                "start_date": "2024-08-30",
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 5
                    },
                    {
                        "type": "volume_change",
                        "threshold": 300
                    }
                ],
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_multiple_criteria",
            "entities": {
                "start_date": "2024-08-30",
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 5
                    },
                    {
                        "type": "volume_change",
                        "threshold": 300
                    }
                ],
                "output_format": "simple"
            }
        }
        🔗 복합 조건 검색을 시작합니다... (2개 조건)
        📊 복합 조건 검색을 시작합니다... (2개 조건)
        🔍 조건 1: {'type': 'change_rate', 'min_val': 5.0}
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2024-08-30, price_type=change_rate, market=KRX
        🔍 [DEBUG] kwargs={'min_val': 5.0, 'max_val': None}
        ✅ 조건 1 만족 종목: 77개
        🔍 조건 2: {'type': 'volume_change', 'threshold': 300}
        📊 거래량 변화 분석을 시작합니다...
        📊 총 2875개 항목 분석 시작 (최대 240초 대기)
        ⏳ 진행률: 10.0% (287/2875)
        ⏳ 진행률: 20.0% (574/2875)
        ⏳ 진행률: 29.9% (861/2875)
        ⏳ 진행률: 39.9% (1148/2875)
        ⏳ 진행률: 49.9% (1435/2875)
        ⏳ 진행률: 59.9% (1722/2875)
        ⏳ 진행률: 69.9% (2009/2875)
        ⏳ 진행률: 79.9% (2296/2875)
        ⏳ 진행률: 89.8% (2583/2875)
        ⏳ 진행률: 99.8% (2870/2875)
        ✅ 분석 완료: 176개 결과 수집 (총 2875/2875 처리)
        ✅ 조건 2 만족 종목: 176개
        🔗 교집합 결과: 7개
        ✅ 최종 복합 조건 만족 종목: 7개
        ✅ 복합 조건 만족 종목: 7개
        
        [답변]
        메디안디노스틱, 티엘엔지니어링, 하이드로리튬, CSA 코스믹, 한화오션, 리튬포어스, 루트락
        ```
        
    
    **조건1 만족 종목을 찾고 조건 2만족 종목을 다시 찾고 교집합을 찾는 방식 같음**
    
    **하지만 조건 1만족 종목이 77개라서 먼저 찾은 77개 중 조건 2 만족 종목을 찾으면 시간을 훨씬 단축할 수 있을 듯**
    
    - 실행결과2
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-08-30에 등락률이 +5% 이상이면서 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
        
        [질문] 2024-08-30에 등락률이 +5% 이상이면서 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-08-30'를 찾았습니다.
        🎯 키워드 기반 의도 판단: get_stocks_by_multiple_criteria
        🔍 LLM 응답 원본: {
            "intent": "get_stocks_by_multiple_criteria",
            "entities": {
                "start_date": "2024-08-30",
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 5
                    },
                    {
                        "type": "volume_change",
                        "threshold": 300
                    }
                ],
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_multiple_criteria",
            "entities": {
                "start_date": "2024-08-30",
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 5
                    },
                    {
                        "type": "volume_change",
                        "threshold": 300
                    }
                ],
                "output_format": "simple"
            }
        }
        🔗 복합 조건 검색을 시작합니다... (2개 조건)
        📊 복합 조건 검색을 시작합니다... (2개 조건)
        🔍 조건 1: {'type': 'change_rate', 'min_val': 5.0}
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2024-08-30, price_type=change_rate, market=KRX
        🔍 [DEBUG] kwargs={'min_val': 5.0, 'max_val': None}
        ✅ 조건 1 만족 종목: 74개
        🔍 조건 2: {'type': 'volume_change', 'threshold': 300}
        📊 거래량 변화 분석을 시작합니다...
        📊 총 2876개 항목 분석 시작 (최대 180초 대기)
        ⏳ 진행률: 10.0% (287/2876)
        ⏳ 진행률: 20.0% (574/2876)
        ⏳ 진행률: 29.9% (861/2876)
        ⏳ 진행률: 39.9% (1148/2876)
        ⏳ 진행률: 49.9% (1435/2876)
        ⏳ 진행률: 59.9% (1722/2876)
        ⏳ 진행률: 69.9% (2009/2876)
        ⏳ 진행률: 79.8% (2296/2876)
        ⏳ 진행률: 89.8% (2583/2876)
        ❌ 병렬 처리 중 전체 오류: 177 (of 2876) futures unfinished
        ✅ 분석 완료: 106개 결과 수집 (총 2699/2876 처리)
        ✅ 조건 2 만족 종목: 106개
        🔗 교집합 결과: 5개
        ✅ 최종 복합 조건 만족 종목: 5개
        ✅ 복합 조건 만족 종목: 5개
        
        [답변]
        메디안디노스틱, 질경이, 위메이드플레이, 리튬포어스, 아센디오
        ```
        
    
    **조건 1 만족 종목을 조건 2에 못 넘겨주는 느낌임 그리고 `병렬 처리 중 전체 오류: 177 (of 2876) futures unfinished` 이런 오류도 발생함**
    
- [x]  Q9: 2024-11-22에 거래량이 2000만주 이상인 종목을 모두 보여줘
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
                "criteria_price_type": "volume",
                "min_val": 20000000
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "start_date": "2024-11-22",
                "criteria_price_type": "volume",
                "min_val": 20000000
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2024-11-22, price_type=volume, market=KRX
        🔍 [DEBUG] kwargs={'min_val': 20000000}
        
        [답변]
        HD현대인프라코어, 국일제지, 중앙첨단소재, 동양철관, 이브이첨단소재, 하이드로리튬, 하이스틸, 이렘, 리튬포어스, 이스트아시아홀딩스, 파라텍, 티케이지애강
        ```
        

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
        국일제지, 신대양제지, 매커스, 자람테크놀로지, 볼빅, 제노텍, 태양기계, 에스제이켐, 타이드, 지앤이헬스케어, 크로넥스
        ```
        
    
- [ ]  Q11: 2025-06-25에 KOSPI 시장에서 등락률이 +10% 이상인 종목을 모두 보여줘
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
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 10
                    }
                ],
                "start_date": "2025-06-25",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 10
                    }
                ],
                "start_date": "2025-06-25",
                "output_format": "simple"
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-06-25, price_type=change_rate, market=KOSPI
        🔍 [DEBUG] kwargs={}
        
        [답변]
        삼성전자, SK하이닉스, LG에너지솔루션, 삼성바이오로직스, 한화에어로스페이스, KB금융, 삼성전자우, 현대차, 두산에너빌리티, 기아, 셀트리온, HD현대중공업, NAVER, 신한지주, 삼성물산, 한화오션, 현대모비스, POSCO홀딩스, 하나금융지주, 삼성생명
        ```
        
    
    **올바르게 호출하고 결과 얻긴 했지만 모범답안과 다르기에 로직 확인 필요**
    
    - 실행결과2
        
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
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 10
                    }
                ],
                "start_date": "2025-06-25",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_stocks_by_criteria",
            "entities": {
                "market": "KOSPI",
                "criteria_list": [
                    {
                        "type": "change_rate",
                        "min_val": 10
                    }
                ],
                "start_date": "2025-06-25",
                "output_format": "simple"
            }
        }
        🔍 [DEBUG] get_satisfied_stocks 호출됨:
        🔍 [DEBUG] date=2025-06-25, price_type=change_rate, market=KOSPI
        🔍 [DEBUG] kwargs={'min_val': 10}
        
        [답변]
        한화엔진, 대창
        ```
        
    
    **왜 두개밖에 안나오는지…**
    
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
        KB금융, 기아, 셀트리온, 삼성물산, 삼성생명, 메리츠금융지주, 현대로템, SK스퀘어, SK이노베이션, KT&G, 삼성SDI, 삼성에스디에스, 포스코퓨처엠, 에코프로비엠, HD현대, 현대글로비스, 삼성전기, 유한양행, DB손해보험, HD현대마린솔루션
        ```
        

- [x]  Q:13 2024-08-02에 거래량이 20일 평균 대비 500% 이상 급증한 종목을 알려줘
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
                "period": 20,
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_volume_change_stocks",
            "entities": {
                "start_date": "2024-08-02",
                "threshold_percent": 500,
                "change_type": "surge",
                "period": 20,
                "output_format": "simple"
            }
        }
        📊 거래량 변화 분석을 시작합니다. 잠시만 기다려주세요...
        📊 거래량 변화 분석을 시작합니다...
        📊 총 2875개 항목 분석 시작 (최대 240초 대기)
        ⏳ 진행률: 10.0% (287/2875)
        ⏳ 진행률: 20.0% (574/2875)
        ⏳ 진행률: 29.9% (861/2875)
        ⏳ 진행률: 39.9% (1148/2875)
        ⏳ 진행률: 49.9% (1435/2875)
        ⏳ 진행률: 59.9% (1722/2875)
        ⏳ 진행률: 69.9% (2009/2875)
        ⏳ 진행률: 79.9% (2296/2875)
        ⏳ 진행률: 89.8% (2583/2875)
        ⏳ 진행률: 99.8% (2870/2875)
        ✅ 분석 완료: 142개 결과 수집 (총 2875/2875 처리)
        ✅ 분석 완료: 142개 종목 발견
        
        [답변]
        펨토바이오메드, 아이오바이오, 탈로스, 바이오인프라생명과학, 켈스, 세븐브로이맥주, 코데즈컴바인, 대성하이텍, 휴니드, 에스티오, 나노엔텍, 진매트릭스, 유화증권, 랩지노믹스, 파워풀엑스, 소노스퀘어, 유투바이오, 미래생명자원, 더바이오메드, 피씨엘
        ```
        
    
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
        🎯 키워드 기반 의도 판단: detect_moving_average_cross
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
        📊 이동평균 크로스 분석을 시작합니다. 잠시만 기다려주세요...
        📊 이동평균 크로스 분석을 시작합니다...
        📊 총 2706개 항목 분석 시작 (최대 300초 대기)
        ⏳ 진행률: 10.0% (270/2706)
        ⏳ 진행률: 20.0% (540/2706)
        ⏳ 진행률: 29.9% (810/2706)
        ⏳ 진행률: 39.9% (1080/2706)
        ⏳ 진행률: 49.9% (1350/2706)
        ⏳ 진행률: 59.9% (1620/2706)
        ⏳ 진행률: 69.8% (1890/2706)
        ⏳ 진행률: 79.8% (2160/2706)
        ⏳ 진행률: 89.8% (2430/2706)
        ⏳ 진행률: 99.8% (2700/2706)
        ✅ 분석 완료: 81개 결과 수집 (총 2706/2706 처리)
        ✅ 분석 완료: 81개 종목 분석
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
    
    **81개 종목 분석했다면서 왜 최종 답변엔 없다는건지?**
    
    **정답이 정해진 문제라서 답이 없을 수는 없음**
    
    - 실행결과2
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2024-09-11부터 2024-10-11까지 데드크로스가 발생한 종목을 알려줘
        
        [질문] 2024-09-11부터 2024-10-11까지 데드크로스가 발생한 종목을 알려줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-09-11'를 찾았습니다.
        🎯 키워드 기반 의도 판단: detect_moving_average_cross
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
        📊 이동평균 크로스 분석을 시작합니다. 잠시만 기다려주세요...
        📊 이동평균 크로스 분석을 시작합니다...
        📊 총 2707개 항목 분석 시작 (최대 240초 대기)
        ⏳ 진행률: 10.0% (270/2707)
        ⏳ 진행률: 19.9% (540/2707)
        ⏳ 진행률: 29.9% (810/2707)
        ⏳ 진행률: 39.9% (1080/2707)
        ⏳ 진행률: 49.9% (1350/2707)
        ⏳ 진행률: 59.8% (1620/2707)
        ⏳ 진행률: 69.8% (1890/2707)
        ⏳ 진행률: 79.8% (2160/2707)
        ⏳ 진행률: 89.8% (2430/2707)
        ⏳ 진행률: 99.7% (2700/2707)
        ✅ 분석 완료: 81개 결과 수집 (총 2707/2707 처리)
        ✅ 분석 완료: 81개 종목에서 크로스 발견
        ✅ 분석 완료: 81개 종목 분석
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
    
    **81개 종목에서 크로스 발견했다면서 답변에서는 답이 없다고함**
    
- [x]  Q:15 2025-03-05에 볼린저 밴드 하단/상단에 터치한 종목을 알려줘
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
        🎯 키워드 기반 의도 판단: get_bollinger_band_touch
        🔍 LLM 응답 원본: {
            "intent": "get_bollinger_band_touch",
            "entities": {
                "start_date": "2025-03-05",
                "band_type": "upper",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_bollinger_band_touch",
            "entities": {
                "start_date": "2025-03-05",
                "band_type": "upper",
                "output_format": "simple"
            }
        }
        📊 볼린저 밴드 터치 분석을 시작합니다...
        📊 총 2875개 항목 분석 시작 (최대 200초 대기)
        ⏳ 진행률: 10.0% (287/2875)
        ⏳ 진행률: 20.0% (574/2875)
        ⏳ 진행률: 29.9% (861/2875)
        ⏳ 진행률: 39.9% (1148/2875)
        ⏳ 진행률: 49.9% (1435/2875)
        ⏳ 진행률: 59.9% (1722/2875)
        ⏳ 진행률: 69.9% (2009/2875)
        ⏳ 진행률: 79.9% (2296/2875)
        ⏳ 진행률: 89.8% (2583/2875)
        ⏳ 진행률: 99.8% (2870/2875)
        ✅ 분석 완료: 198개 결과 수집 (총 2875/2875 처리)
        
        [답변]
        휴스틸, 동양철관, 넥스틸, 하이스틸, 대성하이텍, 디모아, 대동스틸, HJ중공업, 화성밸브, 아이톡시, 문배철강, 포스코인터내셔널, 에이원알폼, 보로노이, 한일단조, 디케이락, SNT에너지, 씨큐브, 엠앤씨솔루션, 태영건설우
        ```
        
    
- [x]  Q:16 2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘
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
        🎯 키워드 기반 의도 판단: get_moving_average_break
        🔍 LLM 응답 원본: {
            "intent": "get_moving_average_break",
            "entities": {
                "start_date": "2025-03-10",
                "period": 20,
                "threshold": 10,
                "criteria_price_type": "close",
                "extreme_criteria": "price",
                "extreme_type": "highest",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_moving_average_break",
            "entities": {
                "start_date": "2025-03-10",
                "period": 20,
                "threshold": 10,
                "criteria_price_type": "close",
                "extreme_criteria": "price",
                "extreme_type": "highest",
                "output_format": "simple"
            }
        }
        📊 이동평균선 돌파 분석을 시작합니다...
        📊 총 2875개 항목 분석 시작 (최대 180초 대기)
        ⏳ 진행률: 10.0% (287/2875)
        ⏳ 진행률: 20.0% (574/2875)
        ⏳ 진행률: 29.9% (861/2875)
        ⏳ 진행률: 39.9% (1148/2875)
        ⏳ 진행률: 49.9% (1435/2875)
        ⏳ 진행률: 59.9% (1722/2875)
        ⏳ 진행률: 69.9% (2009/2875)
        ⏳ 진행률: 79.9% (2296/2875)
        ⏳ 진행률: 89.8% (2583/2875)
        ❌ 병렬 처리 중 전체 오류: 200 (of 2875) futures unfinished
        ✅ 분석 완료: 121개 결과 수집 (총 2675/2875 처리)
        에이전트 실행 중 오류 발생: sequence item 0: expected str instance, dict found
        Traceback (most recent call last):
          File "/Users/kbsoo/Codes/projects/aif/real/humanmade/agent.py", line 191, in <module>
            final_answer = run_stock_agent(user_question)
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
          File "/Users/kbsoo/Codes/projects/aif/real/humanmade/agent.py", line 130, in run_stock_agent
            final_state = stock_agent_app.invoke(initial_state)
                          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
          File "/opt/anaconda3/lib/python3.12/site-packages/langgraph/pregel/__init__.py", line 2843, in invoke
            for chunk in self.stream(
                         ^^^^^^^^^^^^
          File "/opt/anaconda3/lib/python3.12/site-packages/langgraph/pregel/__init__.py", line 2533, in stream
            for _ in runner.tick(
                     ^^^^^^^^^^^^
          File "/Users/kbsoo/Codes/projects/aif/real/humanmade/utils/nodes.py", line 563, in generate_response_node
            final_answer = ', '.join(top_20)
                           ^^^^^^^^^^^^^^^^^
        TypeError: sequence item 0: expected str instance, dict found
        During task with name 'generate_response' and id '73022879-f3e6-f9ad-e2e8-8be9c8b65d16'
        ```
        
        이건 일단 함수를 잘못호출한 것 같아 “2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘” 이런 질문의 경우 `get_moving_average_break` 함수로 연결되어야 해
        
    
    **~~코드 에러있음 수정 필요~~**
    
    - 실행결과2
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘
        
        [질문] 2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-03-10'를 찾았습니다.
        🎯 키워드 기반 의도 판단: get_moving_average_break
        🔍 LLM 응답 원본: {
            "intent": "get_moving_average_break",
            "entities": {
                "start_date": "2025-03-10",
                "period": 20,
                "threshold": 10,
                "criteria_price_type": "close",
                "extreme_criteria": "price",
                "extreme_type": "highest",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "get_moving_average_break",
            "entities": {
                "start_date": "2025-03-10",
                "period": 20,
                "threshold": 10,
                "criteria_price_type": "close",
                "extreme_criteria": "price",
                "extreme_type": "highest",
                "output_format": "simple"
            }
        }
        📊 이동평균선 돌파 분석을 시작합니다...
        📊 총 2876개 항목 분석 시작 (최대 180초 대기)
        ⏳ 진행률: 10.0% (287/2876)
        ⏳ 진행률: 20.0% (574/2876)
        ⏳ 진행률: 29.9% (861/2876)
        ⏳ 진행률: 39.9% (1148/2876)
        ⏳ 진행률: 49.9% (1435/2876)
        ⏳ 진행률: 59.9% (1722/2876)
        ⏳ 진행률: 69.9% (2009/2876)
        ⏳ 진행률: 79.8% (2296/2876)
        ⏳ 진행률: 89.8% (2583/2876)
        ❌ 병렬 처리 중 전체 오류: 177 (of 2876) futures unfinished
        ✅ 분석 완료: 121개 결과 수집 (총 2699/2876 처리)
        
        [답변]
        아센디오, 넥스틸, 프럼파스트, 동양철관, 평화홀딩스, 이니텍, HLB펩, 한국항공우주, 하이스틸, 알엔투테크놀로지, 비엘팜텍, 대동스틸, 인크레더블버즈, 휴스틸, 대성하이텍, 스튜디오미르, 화성밸브, 한울소재과학, 포스코스틸리온, 아이씨티케이
        ```
        
    
    **성공적으로 결과가 나오긴 하지만 `병렬 처리 중 전체 오류: 177 (of 2876) futures unfinished` 이런 에러도 뜸**
    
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
        🎯 키워드 기반 의도 판단: detect_moving_average_cross
        🔍 LLM 응답 원본: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "company_name": "현대백화점",
                "ticker": "069960",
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
                "ticker": "069960",
                "start_date": "2024-06-01",
                "end_date": "2025-06-30",
                "short_period": 5,
                "long_period": 20,
                "cross_type": "both"
            }
        }
        📊 이동평균 크로스 분석을 시작합니다. 잠시만 기다려주세요...
        ✅ 분석 완료: 0개 종목에서 크로스 발견
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
    
    **일단 crosstype이 golden이어야 할 것 같고 (현재는 both) 이건 몇번 일어났는지 찾는 문제인데 종목을 찾는 문제가 있어**
    
    - 실행결과2
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 현대백화점에서 2024-06-01부터 2025-06-30까지 골든크로스가 몇번 발생했어?
        
        [질문] 현대백화점에서 2024-06-01부터 2025-06-30까지 골든크로스가 몇번 발생했어?
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-06-01'를 찾았습니다.
        🎯 키워드 기반 의도 판단: detect_moving_average_cross
        🔍 LLM 응답 원본: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "company_name": "현대백화점",
                "ticker": "069960",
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
                "ticker": "069960",
                "start_date": "2024-06-01",
                "end_date": "2025-06-30",
                "short_period": 5,
                "long_period": 20,
                "cross_type": "both"
            }
        }
        📊 이동평균 크로스 분석을 시작합니다. 잠시만 기다려주세요...
        ✅ 분석 완료: 0번의 크로스 발견
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
    
    **로그를 보면 분석할 때는 “0번의 크로스 발견” 이라고 뜨는걸 봐서는 “몇번” 이라는걸 이해한 것 같은데 최종 답변에서는 “조건을 만족하는 종목이 없습니다”라고 질문과는 다른 답을 함 그리고 cross_type 도 golden이어야 하는데 both임, `print(detect_moving_average_cross(start_date="2025-02-10", end_date="2025-03-12",name="현대백화점", cross_type="golden"))` 이렇게 함수를 직접 실행해봐도 [] 를 return 함, 분명히 정답이 있는건데 왜 덩 빈 값을 return 하는지?**
    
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
        🎯 키워드 기반 의도 판단: detect_moving_average_cross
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
                "cross_type": "both",
                "output_format": "simple"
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
                "cross_type": "both",
                "output_format": "simple"
            }
        }
        📊 이동평균 크로스 분석을 시작합니다. 잠시만 기다려주세요...
        ✅ 분석 완료: 0개 종목에서 크로스 발견
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
    
    **이건 cross_type both는 맞지만 몇번 일어났는지 찾는 문제인데 종목을 찾는 문제가 있어**
    
    - 실행결과2
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 디에이치엑스컴퍼니이 2024-06-01부터 2025-06-30까지 데드크로스 또는 골든크로스가 몇번 발생했어?
        
        [질문] 디에이치엑스컴퍼니이 2024-06-01부터 2025-06-30까지 데드크로스 또는 골든크로스가 몇번 발생했어?
        ------------------------------
        🔍 정규표현식으로 날짜 '2024-06-01'를 찾았습니다.
        🎯 키워드 기반 의도 판단: detect_moving_average_cross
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
                "cross_type": "both",
                "output_format": "simple"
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
                "cross_type": "both",
                "output_format": "simple"
            }
        }
        📊 이동평균 크로스 분석을 시작합니다. 잠시만 기다려주세요...
        ✅ 분석 완료: 0번의 크로스 발견
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
    
    **Q17 과 똑같은 문제점**
    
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
        🎯 키워드 기반 의도 판단: detect_moving_average_cross
        🔍 LLM 응답 원본: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "start_date": "2025-02-10",
                "end_date": "2025-03-12",
                "cross_type": "dead",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "start_date": "2025-02-10",
                "end_date": "2025-03-12",
                "cross_type": "dead",
                "output_format": "simple"
            }
        }
        📊 이동평균 크로스 분석을 시작합니다. 잠시만 기다려주세요...
        📊 이동평균 크로스 분석을 시작합니다...
        📊 총 2706개 항목 분석 시작 (최대 300초 대기)
        ⏳ 진행률: 10.0% (270/2706)
        ⏳ 진행률: 20.0% (540/2706)
        ⏳ 진행률: 29.9% (810/2706)
        ⏳ 진행률: 39.9% (1080/2706)
        ⏳ 진행률: 49.9% (1350/2706)
        ⏳ 진행률: 59.9% (1620/2706)
        ⏳ 진행률: 69.8% (1890/2706)
        ⏳ 진행률: 79.8% (2160/2706)
        ⏳ 진행률: 89.8% (2430/2706)
        ⏳ 진행률: 99.8% (2700/2706)
        ✅ 분석 완료: 200개 결과 수집 (총 2706/2706 처리)
        ✅ 분석 완료: 200개 종목 분석
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
    
    **200개 결과 수집이라는데 결과는 만족 종목이 없다고 하네**
    
    **이 문제는 정답이 있는 문제라서 만족하는 종목이 없을 수가 없어**
    
    - 실행결과2
        
        ```python
        ❯ python -m humanmade.agent
        주식 정보 AGENT
        ==================================================
        무엇이 궁금하신가요?
        > 2025-02-10부터 2025-03-12까지 데드크로스가 발생한 종목을 알려줘
        
        [질문] 2025-02-10부터 2025-03-12까지 데드크로스가 발생한 종목을 알려줘
        ------------------------------
        🔍 정규표현식으로 날짜 '2025-02-10'를 찾았습니다.
        🎯 키워드 기반 의도 판단: detect_moving_average_cross
        🔍 LLM 응답 원본: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "start_date": "2025-02-10",
                "end_date": "2025-03-12",
                "cross_type": "dead",
                "output_format": "simple"
            }
        }
        🔍 추출된 JSON: {
            "intent": "detect_moving_average_cross",
            "entities": {
                "start_date": "2025-02-10",
                "end_date": "2025-03-12",
                "cross_type": "dead",
                "output_format": "simple"
            }
        }
        📊 이동평균 크로스 분석을 시작합니다. 잠시만 기다려주세요...
        📊 이동평균 크로스 분석을 시작합니다...
        📊 총 2707개 항목 분석 시작 (최대 240초 대기)
        ⏳ 진행률: 10.0% (270/2707)
        ⏳ 진행률: 19.9% (540/2707)
        ⏳ 진행률: 29.9% (810/2707)
        ⏳ 진행률: 39.9% (1080/2707)
        ⏳ 진행률: 49.9% (1350/2707)
        ⏳ 진행률: 59.8% (1620/2707)
        ⏳ 진행률: 69.8% (1890/2707)
        ⏳ 진행률: 79.8% (2160/2707)
        ⏳ 진행률: 89.8% (2430/2707)
        ⏳ 진행률: 99.7% (2700/2707)
        ✅ 분석 완료: 200개 결과 수집 (총 2707/2707 처리)
        ✅ 분석 완료: 200개 종목에서 크로스 발견
        ✅ 분석 완료: 200개 종목 분석
        
        [답변]
        조건을 만족하는 종목이 없습니다.
        ```
        
    
    **기존에 비해 수정된게 거의 없음**