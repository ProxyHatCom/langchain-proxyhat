"""Give a LangChain agent a residential-IP fetch tool.

    PROXYHAT_API_KEY=ph_xxx python examples/agent_tool.py

``ProxyHatFetchTool`` is a standard LangChain ``BaseTool``: call it directly, or
hand it to ``create_agent`` alongside your model and other tools.
"""

import os

from langchain_proxyhat import ProxyHatFetchTool

tool = ProxyHatFetchTool(api_key=os.environ["PROXYHAT_API_KEY"], country="us")

# Direct use:
text = tool.invoke({"url": "https://httpbin.org/ip"})
print(text)

# Wire it into an agent (requires `langchain` + a model provider installed):
#
#   from langchain.agents import create_agent
#   from langchain.chat_models import init_chat_model
#
#   agent = create_agent(init_chat_model("openai:gpt-4o-mini"), tools=[tool])
#   agent.invoke({"messages": [("user", "What IP does httpbin.org/ip report for me?")]})
