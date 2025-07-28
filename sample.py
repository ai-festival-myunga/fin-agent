#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import json
from urllib.parse import quote

# 서버 설정
BASE_URL = "http://localhost:8000"

def send_query(question: str):
    """
    주식 정보 에이전트에게 질문을 보내고 답변을 받는 함수
    
    Args:
        question (str): 질문 내용
    
    Returns:
        dict: 서버 응답
    """
    # URL 인코딩된 질문으로 GET 요청
    encoded_question = quote(question)
    url = f"{BASE_URL}/?question={encoded_question}"
    
    # 선택적 헤더 (필요시 추가)
    headers = {
        "Authorization": "Bearer your-token-here",  # 필요시 설정
        "X-NCP-CLOVASTUDIO-REQUEST-ID": "sample-request-id",  # 필요시 설정
        "Content-Type": "application/json"
    }
    
    try:
        print(f"📤 질문: {question}")
        print(f"🔗 요청 URL: {url}")
        
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        print(f"📥 응답: {result}")
        return result
        
    except requests.exceptions.RequestException as e:
        print(f"❌ 요청 실패: {e}")
        return {"error": str(e)}
    except json.JSONDecodeError as e:
        print(f"❌ JSON 파싱 실패: {e}")
        return {"error": f"JSON 파싱 오류: {e}"}

def main():
    """테스트 실행"""
    print("=" * 60)
    print("🤖 주식 정보 에이전트 테스트")
    print("=" * 60)
    
    # 다양한 질문 예시들
    test_questions = [
        "삼성전자 오늘 주가 알려줘",
        "어제 상승한 종목들 알려줘", 
        "KOSPI 지수는?",
        "거래량 상위 5개 종목",
        "등락률 5% 이상 상승한 종목 개수",
        "골든크로스 발생한 종목들",
        "RSI 과매수 상태인 종목들",
        "볼린저밴드 상단 터치한 종목들"
    ]
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n[테스트 {i}]")
        result = send_query(question)
        
        if "answer" in result:
            print(f"✅ 답변: {result['answer']}")
        elif "error" in result:
            print(f"❌ 오류: {result['error']}")
        
        print("-" * 40)

if __name__ == "__main__":
    main()