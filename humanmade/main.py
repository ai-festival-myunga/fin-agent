import os
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph
import json
from .utils.state import AgentState
from .utils import nodes, intent_parser

# ----------------------------LangGraph WorkFlow----------------------------

def create_stock_agent_workflow() -> CompiledStateGraph:
    """ 주식 정보 조회 에이전트 워크플로우를 생성합니다 """
    
    workflow = StateGraph(AgentState)
    
    # ------------------- 노드 추가 -------------------
    workflow.add_node("analyze_intent", intent_parser.analyze_intent_node)
    workflow.add_node("get_stock_price", nodes.get_stock_price_node)
    workflow.add_node("get_top_volume_stocks", nodes.get_top_volume_stocks_node)
    workflow.add_node("get_rsi_stocks", nodes.get_rsi_stocks_node)
    workflow.add_node("get_moving_average_break", nodes.get_moving_average_break_node)
    workflow.add_node("get_bollinger_band_touch", nodes.get_bollinger_band_touch_node)
    workflow.add_node("get_volume_change_stocks", nodes.get_volume_change_stocks_node)
    workflow.add_node("detect_moving_average_cross", nodes.detect_moving_average_cross_node)
    workflow.add_node("get_stocks_by_criteria", nodes.get_stocks_by_criteria_node)
    
    # Phase 1: 새로운 노드들 추가
    workflow.add_node("get_stock_count", nodes.get_stock_count_node)
    workflow.add_node("get_market_index", nodes.get_market_index_node)
    
    # Phase 3: 새로운 노드들 추가
    workflow.add_node("get_market_trading_amount", nodes.get_market_trading_amount_node)
    workflow.add_node("get_extreme_stock", nodes.get_extreme_stock_node)
    workflow.add_node("get_stocks_by_multiple_criteria", nodes.get_stocks_by_multiple_criteria_node)
    
    workflow.add_node("generate_response", nodes.generate_response_node)

    # ------------------- 엣지 추가 -------------------
    workflow.add_edge(START, "analyze_intent")
    
    def route_after_intent(state: AgentState) -> str:
        """ 의도 분석 결과에 따라 다음 노드를 결정 """
        intent = state.get("intent", "general_question")
        
        if intent == "get_stock_price":
            return "get_stock_price"
        elif intent == "get_top_volume_stocks":
            return "get_top_volume_stocks"
        elif intent == "get_rsi_stocks":
            return "get_rsi_stocks"
        elif intent == "get_moving_average_break":
            return "get_moving_average_break"
        elif intent == "get_bollinger_band_touch":
            return "get_bollinger_band_touch"
        elif intent == "get_volume_change_stocks":
            return "get_volume_change_stocks"
        elif intent == "detect_moving_average_cross":
            return "detect_moving_average_cross"
        elif intent == "get_stocks_by_criteria":
            return "get_stocks_by_criteria"
        elif intent == "get_stock_count":
            return "get_stock_count"
        elif intent == "get_market_index":
            return "get_market_index"
        elif intent == "get_market_trading_amount":
            return "get_market_trading_amount"
        elif intent == "get_extreme_stock":
            return "get_extreme_stock"
        elif intent == "get_stocks_by_multiple_criteria":
            return "get_stocks_by_multiple_criteria"
        
        else:
            return "generate_response"
        
    workflow.add_conditional_edges(
        "analyze_intent",
        route_after_intent,
        {
            "get_stock_price": "get_stock_price",
            "get_top_volume_stocks": "get_top_volume_stocks",
            "get_rsi_stocks": "get_rsi_stocks",
            "get_moving_average_break": "get_moving_average_break",
            "get_bollinger_band_touch": "get_bollinger_band_touch",
            "get_volume_change_stocks": "get_volume_change_stocks",
            "detect_moving_average_cross": "detect_moving_average_cross",
            "get_stocks_by_criteria": "get_stocks_by_criteria",
            # Phase 1: 새로운 노드 경로들 추가
            "get_stock_count": "get_stock_count",
            "get_market_index": "get_market_index",
            # Phase 3: 새로운 노드 경로들 추가
            "get_market_trading_amount": "get_market_trading_amount",
            "get_extreme_stock": "get_extreme_stock",
            "get_stocks_by_multiple_criteria": "get_stocks_by_multiple_criteria",
            
            "generate_response": "generate_response"
        }
    )
    
    # 데이터 조회 후 응답 생성으로 이동
    workflow.add_edge("get_stock_price", "generate_response")
    workflow.add_edge("get_top_volume_stocks", "generate_response")
    workflow.add_edge("get_rsi_stocks", "generate_response")
    workflow.add_edge("get_moving_average_break", "generate_response")
    workflow.add_edge("get_bollinger_band_touch", "generate_response")
    workflow.add_edge("get_volume_change_stocks", "generate_response")
    workflow.add_edge("detect_moving_average_cross", "generate_response")
    workflow.add_edge("get_stocks_by_criteria", "generate_response")
    # Phase 1: 새로운 노드들에서 응답 생성으로 이동
    workflow.add_edge("get_stock_count", "generate_response")
    workflow.add_edge("get_market_index", "generate_response")
    # Phase 3: 새로운 노드들에서 응답 생성으로 이동
    workflow.add_edge("get_market_trading_amount", "generate_response")
    workflow.add_edge("get_extreme_stock", "generate_response")
    workflow.add_edge("get_stocks_by_multiple_criteria", "generate_response")
    
    # 응답 생성 끝나면 workflow 종료
    workflow.add_edge("generate_response", END)
    
    return workflow.compile()

# ----------------------------에이전트 실행 함수----------------------------

stock_agent_app = create_stock_agent_workflow()

def run_stock_agent(user_query: str) -> str:
    """ 사용자 질문을 받아 주식 정보 에이전트를 실행하고 답변 반환 """
    
    initial_state = AgentState(user_query=user_query)
    
    final_state = stock_agent_app.invoke(initial_state)
    
    return final_state.get("final_answer", "오류가 발생하여 답변을 생성하지 못했습니다.")

# ----------------------------Cloud Functions 핸들러----------------------------
def handler(event, context):
    """
    API Gateway로부터의 요청을 처리하는 핸들러 함수.
    """
    # Cloud Functions 환경에서는 .env 파일 대신 환경 변수를 직접 사용합니다.
    # load_dotenv() # 이 줄은 더 이상 필요 없습니다.
    
    try:
        # API Gateway를 통해 전달된 body는 JSON 문자열 형태일 수 있습니다.
        if isinstance(event, str):
            body = json.loads(event)
        else:
            body = event

        user_query = body.get('query') or body.get('question')

        if not user_query:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'query가 필요합니다.'})
            }

        # 에이전트 실행
        final_answer = run_stock_agent(user_query)

        # 성공 응답 반환
        return {
            'statusCode': 200,
            'body': json.dumps({'response': final_answer}, ensure_ascii=False)
        }

    except Exception as e:
        # 에러 처리
        import traceback
        error_message = traceback.format_exc()
        print(error_message) # 로그에 에러 기록
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
        

# ----------------------------메인 실행부----------------------------

if __name__ == "__main__":
    load_dotenv()
    
    print("주식 정보 AGENT")
    print("=" * 50)
    
    user_question = input(f"무엇이 궁금하신가요?\n> ")
    
    print(f"\n[질문] {user_question}")
    print("-" * 30)
    
    try:
        final_answer = run_stock_agent(user_question)
        print(f"\n[답변]\n{final_answer}")
    except Exception as e:
        print(f"에이전트 실행 중 오류 발생: {e}")
        import traceback
        traceback.print_exc()