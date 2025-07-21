import os
from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph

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