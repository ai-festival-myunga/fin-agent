## [폴더 구조 (출처: LangGraph Platform Application)](https://langchain-ai.github.io/langgraph/concepts/application_structure/#overview)
```
my-app/
├── humanmade # all project code lies within here
│   ├── utils # utilities for your graph
│   │   ├── __init__.py
│   │   ├── tools.py # tools for your graph
│   │   ├── nodes.py # node functions for your graph
│   │   └── state.py # state definition of your graph
│   ├── __init__.py
│   └── agent.py # code for constructing your graph
├── .env # environment variables
├── requirements.txt # package dependencies
└── langgraph.json # configuration file for LangGraph
```

## 기능 완성 현황
### 단순 조회
- [ ] 2025-06-23에 상승한 종목은 몇 개인가? -> [count_stocks_changes]
- [ ] 2025-01-20에서 KOSPI에서 상승률 높은 종목 5개는? -> [top_n_by_change_rate] (코스피로 묶어야함)
- [ ] 2024-07-15 KOSPI 지수는?
- [ ] 2024-07-30 KOSPI 시장에서 상승한 종목 수는? -> [count_stocks_changes]
- [ ] 2024-12-04 전체 시장 거래대금은? -> [get_total_trading_amount]
- [ ] 2025-02-15 KOSPI 시장에서 가장 비싼 종목은? 

### 조건 검색
- [ ] 2025-05-14에 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
- [ ] 2024-08-30에 등락률이 +5% 이상이면서 거래량이 전날대비 300% 이상 증가한 종목을 모두 보여줘
- [X] 2024-11-22에 거래량이 2000만주 이상인 종목을 모두 보여줘 -> [get_satisfied_stocks]
- [X] 2024-09-09에 등락률이 -10% 이하인 종목을 모두 보여줘 -> [get_satisfied_stocks]
- [X] 2025-06-25에 KOSPI 시장에서 등락률이 +10% 이상인 종목을 모두 보여줘 -> [get_satisfied_stocks]
- [X] 2025-05-16에 종가가 10만원 이상 20만원 이하인 종목을 모두 보여줘 -> [get_satisfied_stocks]

### 시그널 감지
- [X] 2024-08-02에 거래량이 20일 평균 대비 500% 이상 급증한 종목을 알려줘 -> [get_volume_change_stocks]
- [X] 2024-09-11부터 2024-10-11까지 데드크로스가 발생한 종목을 알려줘 -> [detect_moving_average_cross]
- [X] 2025-03-05에 볼린저 밴드 하단/상단에 터치한 종목을 알려줘 -> [get_bollinger_band_touch]
- [X] 2025-03-10에 종가가 20일 이동평균보다 10% 이상 높은 종목을 알려줘 -> [get_moving_average_break]
- [X] 현대백화점에서 2024-06-01부터 2025-06-30까지 골든크로스가 몇번 발생했어? -> [detect_moving_average_cross]
- [X] 디에이치엑스컴퍼니이 2024-06-01부터 2025-06-30까지 데드크로스 또는 골든크로스가 몇번 발생했어? -> [detect_moving_average_cross]
- [X] 2025-02-10부터 2025-03-12까지 데드크로스가 발생한 종목을 알려줘 -> [detect_moving_average_cross]

## TODO
- [ ] `count_stocks_changes` 구현 필요
- [ ] `get_total_trading_amount` 구현 필요
- [ ] "2025-05-14에 거래량이 전날대비 300% 이상 증가한 종목을 모두
  보여줘"


❯ python -m humanmade.agent                     
주식 정보 AGENT
==================================================
무엇이 궁금하신가요?
> 2025-05-14에 거래량이 전날대비 300% 이상 증가한 종목을 모두
  보여줘
[질문] 2025-05-14에 거래량이 전날대비 300% 이상 증가한 종목을 모두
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