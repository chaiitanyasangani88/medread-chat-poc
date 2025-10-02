from google import genai
from google.genai import types
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel

class MatchResult(BaseModel):
    is_match: bool
    confidence: Literal["high", "medium", "low"]
    reason: str

genai_client = genai.Client()

def get_embedding(text: str) -> List[float]:
    """
    Get embedding from Gemini API for given text
    
    Args:
        text: Input text to embed
        
    Returns:
        List of floats representing the embedding
    """
    result = genai_client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY")
    )
    return result.embeddings[0].values

def verify_match(query: str, record: Dict[str, Any], table_type: str) -> MatchResult:
    """Verify if a record matches the query using LLM"""
    prompt = f"""
    Query: "{query}"
    Table: {table_type}
    Record: {record.get('searchable_text', 'No content')}
    
    Does this record match what the user is looking for? Consider:
    1. Is this the correct entity (person/encounter/visit) the user mentioned?
    2. Does the content align with the query context?
    3. How confident are you in this match?
    
    Be strict - only mark as match if you're confident this is what the user wants.
    """
    
    client = genai.Client()
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[prompt],
        config={
            "response_mime_type": "application/json",
            "response_schema": MatchResult,
        }
    )
    return response.parsed


def qdrant_search_tool(
    query: str,
    table_type: str,
    metadata_keys: Optional[List[str]] = None,
    patient_id: Optional[str] = None,
    limit: int = 5
) -> Dict[str, Any]:
    """
    Search Qdrant for specific table type and return verified matches with metadata
    
    Args:
        query: Search query
        table_type: Specific table to search (patients, encounters, visits, etc.)
        metadata_keys: List of metadata fields to extract
        patient_id: Filter by patient ID if provided
        limit: Max results
        
    Returns:
        Dict with matched records and extracted metadata
    """
    client = QdrantClient(url="http://localhost:6333")
    query_embedding = get_embedding(query)
    
    # Build filters
    filters = {"must": [{"key": "table_type", "match": {"value": table_type}}]}
    if patient_id:
        filters["must"].append({"key": "patient_id", "match": {"value": patient_id}})
    
    # Search
    results = client.search(
        collection_name="medical_rag_2",
        query_vector=query_embedding,
        query_filter=filters,
        limit=limit
    )
    
    # Verify matches and extract metadata
    verified_matches = []
    
    for result in results:
        record = {
            "score": result.score,
            "searchable_text": result.payload.get("searchable_text"),
            "metadata": result.payload
        }
        
        # Verify match with LLM
        match_result = verify_match(query, record, table_type)
        
        if match_result.is_match and match_result.confidence in ["high", "medium"]:
            # Extract requested metadata
            extracted_metadata = []
            if metadata_keys:
                for key in metadata_keys:
                    if key in record["metadata"] and record["metadata"][key]:
                        extracted_metadata.append({key: record["metadata"][key]})
            
            verified_matches.append({
                "content": record["searchable_text"],
                "metadata": extracted_metadata
            })
    
    return {
        "query": query,
        "table_type": table_type,
        "matches_found": len(verified_matches),
        "verified_matches": verified_matches,
    }