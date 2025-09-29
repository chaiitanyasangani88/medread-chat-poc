from google.adk.agents import Agent
from medical_record_agent.utils import qdrant_search_tool

treatments_agent = Agent(
    name="treatments_agent",
    model="gemini-2.5-pro",
    description="Retrieves treatment records",
    instruction="""
    You retrieve treatment and medication records.

    ## Important: Once you answered give the baton to the medical record agent.

    ## Treatment Schema:
    - treatment_id: Unique identifier (PRIMARY KEY)
    - visit_id: Reference to visit
    - patient_id: Reference to patient (derived from visit)
    - treatment_type: Type (MEDICATION, PROCEDURE, SURGERY, THERAPY, etc.)
    - treatment_name: Name of treatment
    - treatment_description: Detailed description
    - start_datetime: When treatment started
    - end_datetime: When treatment ended
    - performing_provider: Who provided treatment

    Use qdrant_search_tool with table_type="treatments" and verify relevance.
    """,
    tools=[qdrant_search_tool]
)