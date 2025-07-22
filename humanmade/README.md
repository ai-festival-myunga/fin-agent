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
- [X] 2025-06-23에 상승한 종목은 몇 개인가? -> [count_stocks_changes]
- [X] 2025-01-20에서 KOSPI에서 상승률 높은 종목 5개는? -> [top_n_by_change_rate] (코스피로 묶어야함)
- [ ] 2024-07-15 KOSPI 지수는?
- [X] 2024-07-30 KOSPI 시장에서 상승한 종목 수는? -> [count_stocks_changes]
- [X] 2024-12-04 전체 시장 거래대금은? -> [get_total_trading_amount]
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


## 실행 방법

### 기본 실행
```bash
python -m humanmade.agent
```

### 모듈로 실행
```bash
cd /path/to/project
python -m humanmade.agent
```

## 주요 기능

- **주식 가격 조회**: 특정 종목의 시가, 고가, 저가, 종가, 거래량 정보 조회
- **거래량 상위 종목**: 특정 날짜의 거래량 상위 종목 조회
- **RSI 지표 분석**: 과매수/과매도 조건에 맞는 종목 검색
- **자연어 질의 처리**: 한국어 자연어로 주식 정보 질의 가능

## 사용 예시

```
무엇이 궁금하신가요?
> 삼성전자 오늘 주가 알려줘

무엇이 궁금하신가요?
> 어제 거래량 많은 종목 5개만 보여줘

무엇이 궁금하신가요?
> RSI 30 이하 과매도 종목 찾아줘
```

## 폴더 구조

```
humanmade/
├── __init__.py
├── agent.py              # 메인 에이전트 워크플로우 및 실행 코드
├── utils/
│   ├── __init__.py
│   ├── intent_parser.py  # 자연어 의도 분석 및 엔티티 추출
│   ├── tools.py          # 주식 데이터 조회 도구들
│   ├── nodes.py          # 워크플로우 노드 함수들
│   └── state.py          # 에이전트 상태 정의
└── README.md
```

## 코드 구조 설명

### agent.py
- **역할**: 메인 에이전트 워크플로우 생성 및 실행
- **주요 함수**:
  - `create_stock_agent_workflow()`: LangGraph 워크플로우 생성
  - `run_stock_agent()`: 사용자 질의 처리 및 답변 반환
- **워크플로우**: 의도 분석 → 데이터 조회 → 응답 생성

### utils/intent_parser.py
- **역할**: 자연어 질의를 분석하여 의도와 엔티티 추출
- **주요 함수**:
  - `analyze_intent_node()`: 사용자 질의 의도 분석 노드
  - `parse_intent_with_llm()`: CLOVA X를 사용한 의도 분석
  - `calculate_date_with_llm()`: 자연어 날짜 추출 및 계산
- **지원 의도**: `get_stock_price`, `get_top_volume_stocks`, `get_rsi_stocks`, `general_question`

### utils/tools.py
- **역할**: 주식 데이터 조회 및 분석 도구
- **주요 함수**:
  - `get_stock_ohlcv_at_date()`: 특정 날짜의 주식 OHLCV 데이터 조회
  - `get_top_volume_stocks()`: 거래량 상위 종목 조회
  - `get_rsi_stocks_all()`: RSI 조건에 맞는 종목 검색
- **데이터 소스**: yfinance, FinanceDataReader 사용

### utils/nodes.py
- **역할**: 워크플로우 노드 함수들 정의
- **주요 노드**:
  - `get_stock_price_node()`: 주식 가격 조회 노드
  - `get_top_volume_stocks_node()`: 거래량 상위 종목 조회 노드
  - `get_rsi_stocks_node()`: RSI 조건 종목 조회 노드
  - `generate_response_node()`: 최종 응답 생성 노드

### utils/state.py
- **역할**: 에이전트 상태 정의 (TypedDict)
- **주요 필드**:
  - 입력: `user_query`
  - 의도 분석: `intent`, `company_name`, `ticker`, `date`
  - 조회 결과: `stock_price`, `volume_top_stocks`, `filtered_stocks`
  - 응답: `final_answer`, `success`, `error_message`

## 환경 설정

`.env` 파일에 다음 설정 필요:
```
CLOVA_API_KEY=your_clova_api_key_here
```

## 의존성

- `langgraph`: 워크플로우 관리
- `langchain-naver`: CLOVA X API 연동
- `yfinance`: 주식 데이터 조회
- `FinanceDataReader`: 한국 주식 데이터
- `pandas-ta`: 기술적 분석 지표

