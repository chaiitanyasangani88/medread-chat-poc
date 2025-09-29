from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from medical_record_agent.agent import root_agent
from google.genai import types

# Create a new session service to store state
session_service = InMemorySessionService()

initial_state = {}

async def main_async():
    APP_NAME = "Vivek"
    USER_ID = "vivek"

    session = session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state=initial_state,
    )

    SESSION_ID = session.id
    print(f"Created new session: {SESSION_ID}")

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    