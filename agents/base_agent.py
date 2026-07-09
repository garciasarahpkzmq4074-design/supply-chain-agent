"""Agent 工厂 — 统一创建 ReAct Agent，含 Ollama/DeepSeek 双引擎"""
import os
import requests
from langgraph.prebuilt import create_react_agent
from langchain_ollama import ChatOllama
from config import (
    OLLAMA_HOST, OLLAMA_MODEL, DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL,
    PROMPTS_DIR, KNOWLEDGE_DIR, MAX_AGENT_ITERATIONS
)


def load_persona(name: str) -> str:
    path = os.path.join(PROMPTS_DIR, name)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def load_knowledge(filenames: list) -> str:
    texts = []
    for fn in filenames:
        path = os.path.join(KNOWLEDGE_DIR, fn)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                texts.append(f.read())
    return "\n\n---\n\n".join(texts)


def get_ollama_llm():
    return ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_HOST, temperature=0.1)


def get_deepseek_llm():
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=DEEPSEEK_MODEL, api_key=DEEPSEEK_API_KEY,
                      base_url=DEEPSEEK_BASE_URL, temperature=0.1, timeout=120)


def query_llm(prompt: str, prefer_local: bool = True) -> str:
    """AI 调用：本地 Ollama 优先，失败超时切 DeepSeek"""
    if prefer_local:
        try:
            resp = requests.post(
                f"{OLLAMA_HOST}/api/generate",
                json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
                timeout=120
            )
            if resp.status_code == 200:
                return resp.json().get("response", "")
        except Exception:
            pass

    if DEEPSEEK_API_KEY:
        try:
            resp = requests.post(
                f"{DEEPSEEK_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
                json={"model": DEEPSEEK_MODEL, "messages": [{"role": "user", "content": prompt}]},
                timeout=120
            )
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"]
        except Exception:
            pass

    return "⚠️ 无法连接 AI 服务，请检查 Ollama 运行状态或配置 DeepSeek API Key。"


def create_agent(persona_file: str, knowledge_files: list, tools: list):
    """创建 LangGraph ReAct Agent，返回可调用的 agent 对象"""
    system_prompt = load_persona(persona_file)
    kb = load_knowledge(knowledge_files)
    if kb:
        system_prompt += f"\n\n## 领域知识（严格遵循）\n{kb}"

    try:
        llm = get_ollama_llm()
    except Exception:
        llm = None

    if llm is None and DEEPSEEK_API_KEY:
        try:
            llm = get_deepseek_llm()
        except Exception:
            pass

    if llm is None:
        raise RuntimeError("无法连接任何 LLM，请确保 Ollama 运行或配置 DEEPSEEK_API_KEY")

    # LangGraph 预构建 ReAct Agent，自动处理 tool calling
    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=system_prompt
    )
    return agent


def invoke_agent(agent, query: str) -> str:
    """通用 Agent 调用：传入查询文本，返回 AI 最终回复"""
    from langchain_core.messages import HumanMessage
    result = agent.invoke({'messages': [HumanMessage(content=query)]})
    msgs = result['messages']
    last = msgs[-1]
    return last.content if hasattr(last, 'content') else str(last)
