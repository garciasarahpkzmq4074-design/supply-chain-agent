"""全局配置"""
import os

# 路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "supply_chain.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "data", "uploads")
KNOWLEDGE_DIR = os.path.join(BASE_DIR, "knowledge")
PROMPTS_DIR = os.path.join(BASE_DIR, "prompts")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

# 确保目录存在
os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Ollama 配置
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

# DeepSeek 云端兜底
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

# Agent 配置
MAX_AGENT_ITERATIONS = 5
AGENT_TIMEOUT_SECONDS = 120
