# agents/agent_setup.py
import os
from langchain import LLMChain, PromptTemplate
from langchain.tools import BaseTool
# NOTE: exact LangGraph/agent APIs may differ; adapt as per your installed LangGraph version.
# We'll make wrapper tools for calendar/email/validation and register them for the agent to call.
from dotenv import load_dotenv
load_dotenv()

from tools import calendar, email, validation

class CalendarTool(BaseTool):
    name = "calendar_tool"
    description = "get available slots, book slots, export appointments"
    def _run(self, query:str):
        # query is a dict-like string; simple API: "action:param1:param2..."
        parts = query.split(":")
        action = parts[0]
        if action == "get_available":
            doc_id, date = parts[1], parts[2]
            slots = calendar_tool.get_available_slots(doc_id, date)
            return {"slots": slots}
        if action == "book":
            doc_id, slot, patient_id, duration = parts[1], parts[2], parts[3], int(parts[4])
            ok = calendar_tool.book_slot(doc_id, slot, patient_id, duration)
            return {"ok": ok}
        if action == "export":
            path = calendar_tool.export_admin_review()
            return {"path": path}
        return {"error":"unknown action"}

class EmailTool(BaseTool):
    name = "email_tool"
    description = "send confirmation or reminder emails"
    def _run(self, query:str):
        parts = query.split(":")
        action = parts[0]
        if action=="confirm":
            to, name, slot, intake_pdf = parts[1], parts[2], parts[3], (parts[4] if len(parts)>4 else None)
            email_tool.send_confirmation_email(to, name, slot, intake_pdf)
            return {"sent": True}
        if action=="reminder":
            to, name, slot, stage = parts[1], parts[2], parts[3], int(parts[4])
            email_tool.send_reminder_email(to, name, slot, stage)
            return {"sent": True}
        return {"error":"unknown action"}

# Setup Gemini LLM via LangChain (example — adapt to your installed connector)
from langchain.chat_models import ChatGoogleGemini  # if supported by your LangChain build
def get_gemini_llm():
    # expects env var GOOGLE_API_KEY or GOOGLE_API_CREDENTIALS
    #return ChatGoogleGemini(model="gemini-pro", temperature=0.0)
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found. Please set it in your .env file.")
    return ChatGoogleGenerativeAI(model="gemini-pro", temperature=0.0, google_api_key=api_key)

# load prompts
def load_prompt(path):
    with open(path,'r') as f:
        return f.read()

def create_agent():
    llm = get_gemini_llm()
    greeting_prompt = load_prompt("../prompts/greeting_prompt.txt")
    # Example: create an LLMChain for greeting
    greeting_chain = LLMChain(llm=llm, prompt=PromptTemplate(template=greeting_prompt, input_variables=[]))
    # Register tools
    tools = [CalendarTool(), EmailTool()]
    # LangGraph orchestration: create a workflow graph (pseudocode — adapt to your LangGraph API)
    # For brevity here: we return chains and tool list for main.py to call in sequence
    return {"llm": llm, "greeting_chain": greeting_chain, "tools": tools}

if __name__ == "__main__":
    agent = create_agent()
    print("Agent ready (chains + tools registered).")
