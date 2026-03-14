import os

from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEndpoint, ChatHuggingFace

from services.agentic.check_weather.tools import tools

load_dotenv()

hf_token = os.getenv("HF_TOKEN")

llm = HuggingFaceEndpoint(
    repo_id="google/gemma-3-27b-it",
    huggingfacehub_api_token=hf_token,
    task="text-generation",
)

chat = ChatHuggingFace(llm=llm)

model = chat.bind_tools(tools)
