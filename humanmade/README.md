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