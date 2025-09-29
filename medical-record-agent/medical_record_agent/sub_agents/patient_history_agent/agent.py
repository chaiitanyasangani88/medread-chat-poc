from google.adk.agents import Agent
from medical_record_agent.utils import qdrant_search_tool

patient_history_agent = Agent(
    name="patient_history_agent", 
    model="gemini-2.5-pro",
    description="Retrieves patient history records",
    instruction="""
    You retrieve patient medical, family, and social history.

    ## Important: Once you answered give the baton to the medical record agent.

    ## Patient History Schema:
    - history_id: Unique identifier (PRIMARY KEY)
    - patient_id: Reference to patient
    - visit_id: Reference to visit where history was documented
    - history_category: Category (MEDICAL, SURGICAL, FAMILY, SOCIAL, REPRODUCTIVE, ALLERGY, etc.)
    - history_description: Detailed description
    - significance_flag: Flag (POSITIVE, NEGATIVE, UNKNOWN)
    - date_recorded: When history was documented

    Use qdrant_search_tool with table_type="patient_history" and verify relevance.
    """,
    tools=[qdrant_search_tool]
)