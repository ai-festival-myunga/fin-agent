import json
import traceback

def simple_handler(event, context):
    """디버깅용 간단한 핸들러"""
    try:
        print("📝 Event received:", event)
        
        # 입력 파싱
        if isinstance(event, str):
            body = json.loads(event)
        else:
            body = event
            
        user_query = body.get('query') or body.get('question')
        
        if not user_query:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'query 또는 question이 필요합니다.'})
            }
        
        # 패키지 import 테스트
        try:
            import pandas as pd
            print("✅ pandas import 성공")
        except Exception as e:
            print(f"❌ pandas import 실패: {e}")
            
        try:
            import yfinance as yf  
            print("✅ yfinance import 성공")
        except Exception as e:
            print(f"❌ yfinance import 실패: {e}")
            
        try:
            from langchain_naver import ChatClovaX
            print("✅ langchain-naver import 성공")
        except Exception as e:
            print(f"❌ langchain-naver import 실패: {e}")
        
        # 간단한 응답
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': f'질문을 받았습니다: {user_query}',
                'debug': '패키지 import 상태를 로그에서 확인하세요'
            }, ensure_ascii=False)
        }
        
    except Exception as e:
        error_trace = traceback.format_exc()
        print(f"❌ 에러 발생: {error_trace}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': f'서버 에러: {str(e)}'})
        }