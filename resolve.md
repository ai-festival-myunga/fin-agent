# Humanmade 주식 에이전트 문제 분석 및 해결 방안

## 개요

`exam2.md`의 테스트 결과를 분석한 결과, 총 19개 질문 중 12개는 정상 작동하지만 7개에서 문제가 발견되었습니다. 문제를 **성능 이슈**, **로직 오류**, **코드 에러**, **정확도 문제**로 분류하여 상세한 해결 방안을 제시합니다.

---

## 🚨 심각한 문제 (수정 필수)

### 1. **Q16: 코드 에러 - TypeError: sequence item 0: expected str instance, dict found**

**위치**: `humanmade/utils/nodes.py:563`
```python
final_answer = ', '.join(top_20)  # ← 여기서 에러 발생
```

**원인**: `get_moving_average_break` 함수가 문자열 리스트 대신 딕셔너리 객체들을 반환하고 있어서 `join()` 함수에서 타입 에러 발생

**해결 방법**:
```python
# nodes.py의 generate_response_node 함수 수정
elif intent == "get_moving_average_break":
    if state.get("ma_break_stocks"):
        results = state['ma_break_stocks']
        if isinstance(results[0], dict):
            # 딕셔너리인 경우 이름만 추출
            top_20 = [r['name'] if isinstance(r, dict) else str(r) for r in results[:20]]
        else:
            top_20 = results[:20]
        final_answer = ', '.join(top_20)
    else:
        final_answer = "조건을 만족하는 종목이 없습니다."
```

### 2. **Q11: 잘못된 조건 적용 - min_val이 전달되지 않음**

**문제**: "2025-06-25에 KOSPI 시장에서 등락률이 +10% 이상인 종목"을 조회했지만 `kwargs={}`로 빈 딕셔너리가 전달되어 조건이 적용되지 않음

**원인**: `get_stock_count_node`에서 `min_val` 파라미터가 올바르게 전달되지 않음

**해결 방법**:
```python
# nodes.py의 get_stock_count_node 함수 수정
def get_stock_count_node(state: AgentState) -> AgentState:
    # ... 기존 코드 ...
    
    # min_val, max_val을 kwargs에 추가
    kwargs = {}
    if min_val is not None:
        kwargs['min_val'] = min_val
    if max_val is not None:
        kwargs['max_val'] = max_val
    
    print(f"🔧 최종 kwargs: {kwargs}")
    
    satisfied_stocks = tools.get_satisfied_stocks(date, criteria_price_type, market, **kwargs)
    # ... 나머지 코드 ...
```

---

## ⚠️ 로직 문제 (수정 필요)

### 3. **Q7: 비현실적인 거래량 증가 분석 결과**

**문제**: 2875개 종목 중 2725개가 300% 이상 거래량 증가로 나타남 (94.8%)

**원인**: `tools.py`의 `get_volume_change_stocks` 함수에서 threshold 값 처리 오류
- 사용자가 "300% 이상"이라고 하면 threshold=300이 되어야 하는데
- 현재 코드에서는 300이 3.0으로 변환되어 실제로는 300% 기준이 아님

**해결 방법**:
```python
# tools.py의 get_volume_change_stocks 함수 수정
def get_volume_change_stocks(date: str, period: int = 20, change_type: str = 'surge', threshold: float = 5.0, market: str = 'KRX', output_format: str = 'simple'):
    if threshold is None:
        threshold = 5.0
    elif threshold > 100:
        # 300% → 3.0배로 올바르게 변환
        threshold = threshold / 100
    else:
        # 이미 배수 형태라면 그대로 사용
        pass
    
    # ... 나머지 로직에서 ...
    # 조건 확인 시 올바른 임계값 사용
    is_surge = change_type in ['surge', 'both'] and change_ratio >= threshold
```

### 4. **Q14, Q19: 크로스 분석 결과 처리 오류**

**문제**: 
- Q14: "81개 결과 수집"이라고 하면서 최종 답변은 "조건을 만족하는 종목이 없습니다"
- Q19: "200개 결과 수집"이라고 하면서 최종 답변은 "조건을 만족하는 종목이 없습니다"

**원인**: `detect_moving_average_cross` 함수에서 결과를 수집했지만 반환 형태가 올바르지 않음

**해결 방법**:
```python
# tools.py의 detect_moving_average_cross 함수 수정
def detect_moving_average_cross(...):
    # ... 기존 코드 ...
    
    # 결과 처리 부분 수정
    if output_format == 'simple':
        if all_results:
            # 종목명만 추출하여 리스트로 반환
            result_names = list(set([r['name'] for r in all_results]))
            return result_names
        else:
            return []
    else:
        return all_results if all_results else []
```

### 5. **Q17, Q18: 크로스 횟수 계산 문제**

**문제**: "몇번 발생했어?"라는 질문에 대해 종목 리스트를 찾으려고 시도함

**해결 방법**:
1. **의도 분석 개선**: 
```python
# intent_parser.py 수정
# "몇번", "횟수" 키워드가 있으면 count_requested = True로 설정
if any(keyword in user_query for keyword in ['몇번', '몇 번', '횟수', '회수']):
    count_requested = True
```

2. **노드 로직 수정**:
```python
# nodes.py의 detect_moving_average_cross_node 수정
def detect_moving_average_cross_node(state: AgentState) -> AgentState:
    # ... 기존 코드 ...
    
    # 단일 종목이고 횟수를 묻는 경우
    if ticker and state.get("count_requested"):
        result = tools.detect_moving_average_cross(
            start_date, end_date, ticker=ticker, 
            output_format='count',  # 횟수만 반환
            # ... 기타 파라미터
        )
        state["cross_count"] = result
    else:
        # 종목 리스트를 원하는 경우
        # ... 기존 로직
```

---

## 🐌 성능 문제 (최적화 필요)

### 6. **Q5, Q7, Q8, Q13: 전체 종목 순차 처리로 인한 느린 속도**

**문제**: 3-4분 소요 (2875개 종목 순차 처리)

**최적화 방안**:

1. **병렬 처리 워커 수 조정**:
```python
# tools.py의 execute_parallel_analysis_with_timeout 호출 시
all_results_list = execute_parallel_analysis_with_timeout(
    analyze_function, 
    tickers, 
    max_workers=20,  # 10에서 20으로 증가
    timeout=180      # 300에서 180으로 단축
)
```

2. **Q8 복합 조건 최적화**:
```python
# 현재: 전체 → 조건1 → 전체 → 조건2 → 교집합
# 개선: 전체 → 조건1 (77개) → 조건1 결과만 조건2 검사

def get_stocks_by_multiple_criteria_node(state: AgentState) -> AgentState:
    # 첫 번째 조건으로 후보 좁히기
    condition1_stocks = apply_first_condition(...)
    
    # 좁혀진 후보에만 두 번째 조건 적용
    final_stocks = apply_second_condition(condition1_stocks, ...)
```

3. **캐싱 도입**:
```python
# 같은 날짜의 종목 리스트는 캐싱하여 재사용
@lru_cache(maxsize=100)
def get_cached_stock_list(market: str, date: str):
    return fdr.StockListing(market, date)
```

---

## 📊 정확도 문제 (검증 필요)

### 7. **Q2: 상승률 기준 정렬 불확실**

**문제**: "상승률 높은 종목 5개"를 요청했지만 실제로 상승률 순으로 정렬되었는지 불분명

**해결 방법**:
```python
# tools.py의 get_satisfied_stocks에서 정렬 추가
def get_satisfied_stocks(date: str, price_type: str, market: str = "KRX", sort_by: str = None, **kwargs):
    # ... 기존 필터링 로직 ...
    
    if sort_by == 'desc' and price_type == 'change_rate':
        # 등락률 내림차순 정렬
        satisfied_stocks = stocks_df.nlargest(kwargs.get('count', 20), 'ChagesRatio')['Name'].tolist()
    
    return satisfied_stocks
```

---

## 🔧 구현 우선순위

### **1단계 (즉시 수정)**: 
- Q16 코드 에러 수정
- Q11 min_val 전달 오류 수정

### **2단계 (로직 개선)**:
- Q7 거래량 증가율 계산 수정
- Q14, Q19 크로스 분석 결과 반환 수정
- Q17, Q18 횟수 계산 로직 추가

### **3단계 (성능 최적화)**:
- 병렬 처리 워커 수 증가
- 복합 조건 검색 최적화
- 캐싱 시스템 도입

### **4단계 (정확도 향상)**:
- 정렬 기능 추가
- 결과 검증 로직 강화

---

## 💡 추가 개선 사항

1. **에러 핸들링 강화**: API 호출 실패 시 재시도 로직
2. **로깅 개선**: 디버그 정보를 구조화된 로그로 변경
3. **테스트 케이스 추가**: 각 기능별 단위 테스트 작성
4. **사용자 피드백**: 진행률 표시를 더 직관적으로 개선

이러한 수정을 통해 에이전트의 안정성, 성능, 정확도를 크게 향상시킬 수 있을 것입니다.