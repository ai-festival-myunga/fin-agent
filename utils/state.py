import os
import traceback
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from pydantic import BaseModel
from typing import TypedDict, List, Dict, Optional
from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse

# utils.intent_parser에서 parse_intent 대신,
# 이제는 nodes.py에서 analyze_intent_node를 사용하고
# intent_parser 모듈 전체를 임포트하여 analyze_intent_node를 활용해야 합니다.
# from utils.intent_parser import parse_intent # 이 라인은 더 이상 필요 없을 수 있습니다.

app = FastAPI()

from utils.state import AgentState

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    애플리케이션 시작 시 무거운 모듈 로딩과 에이전트 컴파일을 수행합니다.
    """
    print("INFO:     애플리케이션 시작 시퀀스를 개시합니다...")
    try:
        
        print("INFO:     무거운 애플리케이션 모듈을 임포트합니다...")
        # nodes와 intent_parser를 올바르게 임포트
        from utils import nodes, intent_parser # intent_parser 모듈 전체 임포트
        from langgraph.graph import StateGraph, START, END
        from langgraph.graph.state import CompiledStateGraph
        print("INFO:     모듈 임포트에 성공했습니다.")

        def create_stock_agent_workflow() -> CompiledStateGraph:
            """ 주식 정보 조회 및 뉴스 검색 에이전트 워크플로우를 생성하고 컴파일합니다. """
            workflow = StateGraph(AgentState)
            
            # --- 모든 노드 추가 ---
            # 기존 노드들
            workflow.add_node("analyze_intent", intent_parser.analyze_intent_node) # intent_parser 모듈의 analyze_intent_node
            workflow.add_node("get_stock_price", nodes.get_stock_price_node)
            workflow.add_node("get_top_volume_stocks", nodes.get_top_volume_stocks_node)
            workflow.add_node("get_rsi_stocks", nodes.get_rsi_stocks_node)
            workflow.add_node("get_moving_average_break", nodes.get_moving_average_break_node)
            workflow.add_node("get_bollinger_band_touch", nodes.get_bollinger_band_touch_node)
            workflow.add_node("get_volume_change_stocks", nodes.get_volume_change_stocks_node)
            workflow.add_node("detect_moving_average_cross", nodes.detect_moving_average_cross_node)
            workflow.add_node("get_stocks_by_criteria", nodes.get_stocks_by_criteria_node)
            workflow.add_node("get_stock_count", nodes.get_stock_count_node)
            workflow.add_node("get_market_index", nodes.get_market_index_node)
            workflow.add_node("get_market_trading_amount", nodes.get_market_trading_amount_node)
            workflow.add_node("get_extreme_stock", nodes.get_extreme_stock_node)
            workflow.add_node("get_stocks_by_multiple_criteria", nodes.get_stocks_by_multiple_criteria_node)
            workflow.add_node("generate_response", nodes.generate_response_node)

            # --- 새로운 뉴스 관련 노드 추가 ---
            workflow.add_node("get_daily_news", nodes.get_daily_news_node) # nodes.py의 get_daily_news_node
            workflow.add_node("search_keyword_news", nodes.search_keyword_news_node) # nodes.py의 search_keyword_news_node

            # --- 모든 엣지 연결 ---
            # 기존 도구 노드 리스트
            tool_nodes = [
                "get_stock_price", "get_top_volume_stocks", "get_rsi_stocks",
                "get_moving_average_break", "get_bollinger_band_touch",
                "get_volume_change_stocks", "detect_moving_average_cross",
                "get_stocks_by_criteria", "get_stock_count", "get_market_index",
                "get_market_trading_amount", "get_extreme_stock", "get_stocks_by_multiple_criteria"
            ]
            
            # 뉴스 관련 노드를 tool_nodes에 추가
            tool_nodes.append("get_daily_news")
            tool_nodes.append("search_keyword_news")

            workflow.add_edge(START, "analyze_intent")
            
            # 조건부 맵 업데이트: 새로운 의도('daily_news', 'keyword_news_search')에 대한 노드 추가
            conditional_map = {name: name for name in tool_nodes}
            conditional_map["generate_response"] = "generate_response" # 기본 응답 생성
            
            # analyze_intent 노드에서 분기 (람다 함수가 state.get("intent") 값을 반환)
            workflow.add_conditional_edges(
                "analyze_intent",
                lambda state: state.get("intent", "generate_response"), # intent가 없으면 기본으로 generate_response
                conditional_map
            )
            
            # 모든 도구 노드(주식 관련 및 뉴스 관련)에서 generate_response 노드로 엣지 연결
            for node_name in tool_nodes:
                workflow.add_edge(node_name, "generate_response")
            
            # 최종 응답 생성 후 워크플로우 종료
            workflow.add_edge("generate_response", END)
            
            return workflow.compile()

        print("INFO:     LangGraph 에이전트를 초기화하고 컴파일합니다...")
        stock_agent_app = create_stock_agent_workflow()
        app.state.stock_agent_app = stock_agent_app
        print("INFO:     에이전트 컴파일 성공. 애플리케이션이 준비되었습니다.")
        yield

    except Exception:
        error_details = traceback.format_exc()
        print(f"FATAL:    애플리케이션 초기화 실패.\n{error_details}")
        app.state.startup_error = error_details
        yield
    finally:
        print("INFO:     애플리케이션 종료 시퀀스 완료.")


app = FastAPI(lifespan=lifespan)

class QuestionRequest(BaseModel):
    question: str

@app.post("/")
async def handle_request(request: Request, body: QuestionRequest):
    if hasattr(request.app.state, 'startup_error'):
        content = {"error": "애플리케이션이 시작 오류로 인해 불안정한 상태입니다.", "details": request.app.state.startup_error}
        return JSONResponse(status_code=500, content=content)

    if not os.getenv("CLOVA_API_KEY"): # CLOVA_API_KEY는 LLM 관련 환경 변수로 보입니다.
        content = {"error": "서버 설정 오류: API 키를 찾을 수 없습니다."}
        return JSONResponse(status_code=500, content=content)

    try:
        agent = request.app.state.stock_agent_app
        initial_state = AgentState(user_query=body.question)
        final_state = agent.invoke(initial_state)
        final_answer = final_state.get("final_answer", "오류: 최종 답변을 생성할 수 없습니다.")
        return {"response": final_answer}
    except Exception:
        error_details = traceback.format_exc()
        print(f"ERROR:    에이전트 실행 중 오류 발생:\n{error_details}")
        
        content = {"error": "요청을 처리하는 중 내부 오류가 발생했습니다."}
        return JSONResponse(status_code=500, content=content)