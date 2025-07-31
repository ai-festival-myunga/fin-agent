# 뉴스 기능 키워드 전달 문제 분석 및 해결방안

## 1. 문제 상황

**최신 디버깅 로그 분석:**
```
🤖 LLM 에게 날짜 계산 요청: '삼성전자 관련 기사 알려줘'
🔍 LLM 응답 원본: {
    "intent": "stock_news",
    "entities": {
        "company_name": "삼성전자",
        "ticker": "005930"
    }
}
DEBUG: search_keyword_news_node 실행 중...
DEBUG: search_keyword_news_node: 'keyword' 파라미터가 없습니다. 뉴스 검색을 건너뜀.
DEBUG: search_keyword_news_node 완료. 찾은 뉴스 0개.
```

**API 응답:**
```json
{"answer":"관련 뉴스를 찾지 못했습니다."}
```

## 2. 원인 분석

### 2.1 핵심 문제
**키워드 데이터 전달 실패**: `analyze_intent_node`에서 LLM이 회사명을 `company_name`으로 정상 추출했지만, `search_keyword_news_node`가 다른 경로(`params.keyword`)에서 키워드를 찾고 있어 데이터 전달이 실패하는 문제입니다.

### 2.2 상세 분석

1. **의도 분석 성공 확인**
   ```
   🔍 LLM 응답: "intent": "stock_news", "company_name": "삼성전자"  ✅ 분석 성공
   ```

2. **워크플로우 라우팅 성공 확인**
   ```python
   # main.py:67 - intent to node 매핑 정상
   conditional_map["stock_news"] = "search_keyword_news"  ✅ 라우팅 성공
   ```

3. **키워드 전달 실패 확인**
   ```
   DEBUG: search_keyword_news_node: 'keyword' 파라미터가 없습니다.  ❌ 키워드 없음
   ```

### 2.3 근본 원인: 데이터 저장/조회 경로 불일치

**저장 경로**: `utils/intent_parser.py:637-639`
```python
state.update({
    "company_name": company_name,  # ← state["company_name"]에 저장
    # ...
})
```

**조회 경로**: `utils/nodes.py:902-903`
```python
params = state.get("params", {})
search_keyword = params.get("keyword")  # ← state["params"]["keyword"]에서 조회
```

**문제점**: 저장 위치(`state["company_name"]`)와 조회 위치(`state["params"]["keyword"]`)가 다름

### 2.4 영향 범위 확인

**정상 작동하는 뉴스 기능:**
- `today_news` intent → `get_daily_news_node` ✅ 정상 (외부 키워드 불필요)

**문제가 있는 뉴스 기능:**
- `stock_news` intent → `search_keyword_news_node` ❌ 실패 (키워드 전달 실패)

## 3. 해결방안

### 3.1 권장 해결방안: search_keyword_news_node 수정

**utils/nodes.py 수정 - search_keyword_news_node:**

```python
def search_keyword_news_node(state: AgentState) -> AgentState:
    """
    특정 키워드에 대한 뉴스 기사를 검색하는 노드.
    company_name을 우선 사용하고, 없으면 params.keyword를 fallback으로 사용.
    """
    print("DEBUG: search_keyword_news_node 실행 중...")
    
    # 1. company_name을 우선 키워드로 사용
    search_keyword = state.get("company_name")
    if search_keyword and search_keyword != "없음":
        print(f"DEBUG: company_name을 키워드로 사용: {search_keyword}")
    else:
        # 2. company_name이 없으면 params.keyword를 fallback으로 사용
        params = state.get("params", {})
        search_keyword = params.get("keyword")
        if search_keyword:
            print(f"DEBUG: params.keyword를 키워드로 사용: {search_keyword}")
        else:
            print("DEBUG: 사용 가능한 키워드가 없습니다. 뉴스 검색을 건너뜀.")
    
    limit = state.get("params", {}).get("limit", 5)  # 기본 5개 기사

    news_list = []
    if search_keyword:
        # tools.search_naver_news_api 함수 호출
        news_list = tools.search_naver_news_api(
            keyword=search_keyword, 
            display_count=limit, 
            sort_type="date"  # 최신순으로 정렬
        )
        print(f"DEBUG: 네이버 뉴스 API로 '{search_keyword}' 검색 완료: {len(news_list)}개 기사 발견")
    
    # AgentState에 정의된 필드 사용 (뉴스 제목만 추출)
    news_titles = []
    for news in news_list:
        if isinstance(news, dict) and "title" in news:
            news_titles.append(news["title"])
        elif isinstance(news, str):
            news_titles.append(news)
    
    state["filtered_stocks"] = news_titles
    print(f"DEBUG: search_keyword_news_node 완료. 찾은 뉴스 {len(news_titles)}개.")
    return state
```

### 3.2 대안 해결방안: analyze_intent_node에서 params 설정

**utils/intent_parser.py 수정 - analyze_intent_node:**

```python
# state.update 부분에 추가
state.update({
    # ... 기존 필드들 ...
    "company_name": company_name,
    
    # params 필드 추가 (뉴스 검색용)
    "params": {
        "keyword": company_name if company_name != "없음" else None,
        "limit": 5
    }
})
```

### 3.3 임시 해결방안: 디버깅 로그 강화

```python
def search_keyword_news_node(state: AgentState) -> AgentState:
    print("DEBUG: search_keyword_news_node 실행 중...")
    print(f"DEBUG: state keys: {list(state.keys())}")
    print(f"DEBUG: company_name: {state.get('company_name')}")
    print(f"DEBUG: params: {state.get('params')}")
    
    # ... 기존 로직 ...
```

## 4. 검증 방법

### 4.1 키워드 전달 경로 확인

**데이터 저장 위치:**
```bash
# company_name 저장 위치 확인
grep -n "company_name" utils/intent_parser.py
```

**데이터 조회 위치:**
```bash
# keyword 조회 위치 확인
grep -n "keyword" utils/nodes.py
```

### 4.2 단계별 데이터 추적

```python
# analyze_intent_node에서
print(f"DEBUG: 저장된 company_name: {state['company_name']}")

# search_keyword_news_node에서  
print(f"DEBUG: 조회한 keyword: {params.get('keyword')}")
print(f"DEBUG: 조회한 company_name: {state.get('company_name')}")
```

## 5. 권장사항

### 5.1 즉시 적용 (해결방안 3.1 권장)

- **장점**: 
  - 최소 변경으로 문제 해결
  - company_name을 직접 사용하여 직관적
  - 기존 params 구조도 fallback으로 유지
- **단점**: 
  - 한 파일만 수정하면 됨
- **위험도**: 낮음 (기존 기능에 영향 없음)

### 5.2 적용 순서

1. **1단계**: `utils/nodes.py`의 `search_keyword_news_node` 함수 수정
2. **2단계**: 테스트 실행 ("삼성전자 관련 기사 알려줘")
3. **3단계**: 결과 검증

## 6. 예상 결과

해결방안 적용 후:

**성공 로그:**
```
DEBUG: search_keyword_news_node 실행 중...
DEBUG: company_name을 키워드로 사용: 삼성전자
DEBUG: 네이버 뉴스 API로 '삼성전자' 검색 완료: 5개 기사 발견
DEBUG: search_keyword_news_node 완료. 찾은 뉴스 5개.
DEBUG: generate_response_node - intent: stock_news
DEBUG: generate_response_node - filtered_stocks 내용: ['삼성전자 3분기 실적...', '삼성전자 신제품 출시...', ...]
```

**성공 응답:**
```json
{
  "answer": "관련 뉴스:\n• 삼성전자 3분기 실적 호조세 지속\n• 삼성전자 신제품 출시 임박\n• 삼성전자 주가 상승세 지속\n• 삼성전자 해외 진출 확대\n• 삼성전자 기술혁신 성과"
}
```

## 7. 추가 고려사항

### 7.1 다른 뉴스 관련 intent 확인

**정상 작동:**
- `today_news`: 키워드 불필요, 전체 뉴스 스크래핑

**확인 필요:**
- 다른 뉴스 관련 intent가 있다면 동일한 패턴으로 수정 필요

### 7.2 키워드 정제

**현재**: company_name을 그대로 키워드로 사용
**개선 가능**: 
- "삼성전자" → "삼성전자 OR 005930" (티커 포함)
- 회사명 별칭 처리 ("삼전" → "삼성전자")

## 8. 결론

이 문제는 **데이터 저장/조회 경로 불일치**로 인한 것입니다. `analyze_intent_node`에서 추출한 `company_name`이 `state["company_name"]`에 저장되지만, `search_keyword_news_node`는 `state["params"]["keyword"]`에서 키워드를 찾고 있어 발생했습니다. 

해결방안 3.1을 적용하여 `search_keyword_news_node`가 `state["company_name"]`을 우선 키워드로 사용하도록 수정하면 문제가 해결됩니다.