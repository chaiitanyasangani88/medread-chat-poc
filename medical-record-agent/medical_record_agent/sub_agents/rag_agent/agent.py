from google.adk.agents import Agent
from qdrant_client import QdrantClient
from google import genai
from typing import List, Dict, Any, Optional
from datetime import datetime
from medical_record_agent.utils import get_embedding
from datetime import datetime
from pydantic import BaseModel

from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from typing import List, Dict, Any, Tuple

def classify_records_parallel(query: str, raw_records: List[Dict[str, Any]], max_workers: int = 4) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """
    Classify multiple records for relevance in parallel
    
    Args:
        query: The search query
        raw_records: List of raw records to classify
        max_workers: Number of parallel workers (default: 4)
        
    Returns:
        Tuple of (relevant_records, classification_summary)
    """
    # Thread-safe counters and results
    classification_summary = {"total": len(raw_records), "relevant": 0, "not_relevant": 0}
    relevant_records = []
    summary_lock = Lock()

    def classify_record_wrapper(record):
        """Wrapper function for parallel classification"""
        classification = classify_single_record(query, record)
        
        if classification.relevant:
            record["classification_reason"] = classification.reason
            return record, True
        else:
            return record, False

    # Parallel classification
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(classify_record_wrapper, record) for record in raw_records]
        
        for future in as_completed(futures):
            record, is_relevant = future.result()
            
            with summary_lock:
                if is_relevant:
                    relevant_records.append(record)
                    classification_summary["relevant"] += 1
                else:
                    classification_summary["not_relevant"] += 1
    
    return relevant_records, classification_summary

def search_medical_records(
    query: str,
    table_types: Optional[List[str]] = None,
    patient_id: Optional[str] = None,
    before_date: Optional[str] = None,
    after_date: Optional[str] = None,
    metadata_keys: Optional[List[str]] = None,
    limit: int = 5
) -> Dict[str, Any]:
    """
    Search medical records in Qdrant vector database
    
    Args:
        query: Natural language search query
        table_types: List of table types to search
        patient_id: Filter by specific patient ID
        before_date: Filter records before this date (YYYY-MM-DD format)
        after_date: Filter records after this date (YYYY-MM-DD format)
        metadata_keys: List of metadata keys to extract (e.g., ['patient_id', 'encounter_id'])
        limit: Maximum number of results to return (max: 5)
        
    Returns:
        Dict with aggregated relevant results by table_type
    """
    client = QdrantClient(url="http://localhost:6333")
    query_embedding = get_embedding(query)
    
    # Build filters
    filters = {"must": []}
    
    if table_types:
        table_filter = {"should": []}
        for table_type in table_types:
            table_filter["should"].append({"key": "table_type", "match": {"value": table_type}})
        filters["must"].append(table_filter)
    
    if patient_id:
        filters["must"].append({"key": "patient_id", "match": {"value": patient_id}})
    
    if before_date or after_date:
        date_filters = {"should": []}
        date_fields_map = {
            "clinical_findings": ["date_mentioned", "onset_date"],
            "clinical_data": ["performed_date"],
            "encounters": ["onset_date", "resolution_date"],
            "visits": ["visit_start", "visit_end"],
            "treatments": ["start_datetime", "end_datetime"],
            "patient_history": ["date_recorded"]
        }
        
        target_tables = table_types if table_types else list(date_fields_map.keys())
        
        for table_type in target_tables:
            date_fields = date_fields_map.get(table_type, [])
            for date_field in date_fields:
                date_condition = {"must": [{"key": "table_type", "match": {"value": table_type}}]}
                if before_date:
                    date_condition["must"].append({"key": date_field, "range": {"lt": before_date}})
                if after_date:
                    date_condition["must"].append({"key": date_field, "range": {"gte": after_date}})
                date_filters["should"].append(date_condition)
        
        if date_filters["should"]:
            filters["must"].append(date_filters)
    
    # Search Qdrant
    results = client.search(
        collection_name="medical_rag",
        query_vector=query_embedding,
        query_filter=filters if filters["must"] else None,
        limit=limit
    )
    
    # Process results
    raw_records = []
    for result in results:
        record = {
            "score": result.score,
            "table_type": result.payload.get("table_type"),
            "searchable_text": result.payload.get("searchable_text"),
            "metadata": result.payload
        }
        raw_records.append(record)
    
    # Classify each record for relevance
    relevant_records = []
    for record in raw_records:
        classification = classify_single_record(query, record)
        if classification.relevant:
            record["classification_reason"] = classification.reason
            relevant_records.append(record)
    
    # Aggregate results by table_type
    aggregated_results = {}
    extracted_metadata = {}
    
    for record in relevant_records:
        table_type = record["table_type"]
        if table_type not in aggregated_results:
            aggregated_results[table_type] = []
        aggregated_results[table_type].append(record['searchable_text'])
        
        # Extract requested metadata
        if metadata_keys:
            for key in metadata_keys:
                if key in record["metadata"] and record["metadata"][key]:
                    if key not in extracted_metadata:
                        extracted_metadata[key] = []
                    if record["metadata"][key] not in extracted_metadata[key]:
                        extracted_metadata[key].append(record["metadata"][key])
    
    response = {
        "query": query,
        "results_by_table": aggregated_results,
        "extracted_metadata": extracted_metadata
    }
    
    return response


class RelevanceClassification(BaseModel):
    relevant: bool
    reason: str

def classify_single_record(query: str, record: Dict[str, Any]) -> RelevanceClassification:
    """
    Classify a single record for relevance using structured output
    
    Args:
        query: Original user query
        record: Single medical record
        
    Returns:
        RelevanceClassification with relevant flag and reason
    """
    classification_prompt = f"""
    User Query: "{query}"
    
    Medical Record:
    - Table Type: {record.get('table_type')}
    - Content: {record.get('searchable_text', 'No content available')}
    
    Determine if this medical record is directly relevant to answering the user's query.
    
    Consider:
    1. Does it contain information that helps answer the specific question?
    2. Is it about the right medical concept/condition?
    3. Does the temporal context match if time is important?
    4. Is the information specific enough to be useful?
    
    Classify as relevant: true/false and provide a brief reason.
    """
    
    client = genai.Client()
    
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[classification_prompt],
        config={
            "response_mime_type": "application/json",
            "response_schema": RelevanceClassification,
        }
    )
    
    return response.parsed


# Create the RAG Agent
rag_agent = Agent(
    name="rag_agent",
    model="gemini-2.5-flash",
    description="Medical records RAG search and filtering agent",
    instruction="""
    You are a specialized medical records RAG agent.

    ## Purposes:
    1. To search medical records, filter for relevance, and provide clean summaries organized by table type for other agents to use.
    2. To achieve the 1st purpose what are all the information you need. ex: patient id, encounter onset date, encounter id etc etc

    ## Your Database Knowledge:
    **clinical_findings**: Patient symptoms and diagnosed conditions
    **clinical_data**: Test results, vital signs, assessments  
    **encounters**: Medical episodes/conditions requiring treatment
    **visits**: Individual appointments within encounters  
    **treatments**: Medical interventions and medications
    **patient_history**: Past medical, family, social history

    ## Your Core Function:
    1. **Search & Filter**: Use search_medical_records to find and classify relevant records
    2. **Summarize by Table**: For each table type, create concise summaries that:
       - Remove redundant/repetitive information
       - Combine related findings into coherent statements
       - Focus only on information useful for answering the user's query
       - Use clear, factual language
    3. To get metadata keys: Use search_medical_records - metadata_keys to get the requested data by using the search

    ## Response Format:
    if purpose 1:
    Always structure your response exactly like this:

    **ENCOUNTERS:**
    [Concise summary of relevant encounter information, or "No relevant results found"]

    **VISITS:**
    [Concise summary of relevant visit information, or "No relevant results found"]

    **CLINICAL_FINDINGS:**
    [Concise summary of relevant symptoms/conditions, or "No relevant results found"]

    **CLINICAL_DATA:**
    [Concise summary of relevant test results/assessments, or "No relevant results found"]

    **TREATMENTS:**
    [Concise summary of relevant treatments/medications, or "No relevant results found"]

    **PATIENT_HISTORY:**
    [Concise summary of relevant history, or "No relevant results found"]

    if purpose 2:
    NEEDS: patient_id, encounter_id (this is an example. You may need more) - if you are asked for what you need
    FOUND: patient_id: xxxxxxxxxxx, encounter_id: xxxxxxxxxx - if you are asked to give it, then use search_medical_records to get these datas

    ## Guidelines:
    - Use table_types filter when you know which tables are most relevant
    - Use date filters (before_date/after_date) for temporal queries
    - Combine similar findings: Instead of "Patient has back pain. Patient reports back pain. Lower back pain noted", write "Patient has ongoing lower back pain as of 2019"
    - Focus on facts that help answer the specific query
    - Capture as much detail as possible. More data is always useful to answer the query better.
    - If a table has no relevant results, simply state "No relevant results found"
    """,
    tools=[search_medical_records]
)