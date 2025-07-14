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

### utils/state.py
- 에이전트가 작업하는 동안의 정보를 모아두는 코드

### utils/tools/py
- 에이전트가 사용할 수 있는 tool 들을 모아둔 코드

### utils/nodes.py
- 에이전트가 "다음에 무엇을 할지" 결정하고, "어떻게 행동할지"를 정의하는 코드