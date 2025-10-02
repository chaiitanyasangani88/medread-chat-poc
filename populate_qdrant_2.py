from google import genai
from google.genai import types
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from typing import Dict, List, Any
import uuid
from db_manager import DatabaseManager
from dotenv import load_dotenv
import os
import time

load_dotenv()  # Load from .env file

# Initialize clients
genai_client = genai.Client()
qdrant_client = QdrantClient(url="http://localhost:6333")

def get_embedding(text: str, max_retries=3) -> List[float]:
    """Get embedding with retry logic"""
    for attempt in range(max_retries):
        try:
            result = genai_client.models.embed_content(
                model="gemini-embedding-001",
                contents=text,
                config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY")
            )
            return result.embeddings[0].values
        except Exception as e:
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 2  # 2, 4, 6 seconds
                print(f"  API error, retrying in {wait_time}s... ({attempt + 1}/{max_retries})")
                time.sleep(wait_time)
            else:
                raise e

# 1. Create new collection
try:
    qdrant_client.delete_collection("medical_rag_2")
    print("Deleted existing collection")
except:
    pass

qdrant_client.create_collection(
    collection_name="medical_rag_2",
    vectors_config=VectorParams(size=3072, distance=Distance.COSINE)
)
print("Created new collection 'medical_rag_2'")

# Generic population function
def populate_table(table_name: str, searchable_fields: List[str]):
    """
    Populate Qdrant with exact SQLite metadata
    
    Args:
        table_name: SQL table name
        searchable_fields: Fields to combine for embedding
    """
    query = f"SELECT * FROM {table_name}"
    
    with DatabaseManager() as db:
        records = db.execute_query(query)
    
    print(f"\nProcessing {table_name}: {len(records)} records")
    
    points = []
    for record in records:
        # Create searchable text from specified fields
        text_parts = []
        for field in searchable_fields:
            if record.get(field):
                text_parts.append(str(record[field]))
        searchable_text = " | ".join(text_parts)
        
        # Get embedding
        embedding = get_embedding(searchable_text)
        
        # Use ALL fields from SQLite as metadata
        metadata = dict(record)
        metadata['table_type'] = table_name
        metadata['searchable_text'] = searchable_text
        
        # Create point
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=embedding,
            payload=metadata
        )
        points.append(point)
    
    # Batch insert
    batch_size = 50
    for i in range(0, len(points), batch_size):
        batch = points[i:i + batch_size]
        qdrant_client.upsert(collection_name="medical_rag_2", points=batch)
        print(f"  Inserted batch {i//batch_size + 1}/{(len(points) + batch_size - 1)//batch_size}")
    
    print(f"✓ Completed {table_name}")


# 2. Populate all tables
populate_table("patients", ["patient_name", "patient_name_alias", "gender"])

populate_table("encounters", ["encounter_type", "chief_complaint", "encounter_description"])

populate_table("visits", ["visit_type", "care_setting", "chief_complaint", "visit_description"])

populate_table("clinical_findings", ["finding_name", "finding_type", "description"])

populate_table("clinical_data", ["data_category", "data_name", "data_value", "description"])

populate_table("treatments", ["treatment_type", "treatment_name", "treatment_description"])

populate_table("patient_history", ["history_category", "history_description"])

print("\n✅ All tables populated successfully in medical_rag_2!")
print("\nTo switch to the new collection:")
print("1. Test searches on 'medical_rag_2'")
print("2. Update all code to use 'medical_rag_2' instead of 'medical_rag'")
print("3. Delete old 'medical_rag' collection when ready")