import os
import traceback
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Union

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.conversions import common_types
from qdrant_client.http import models
from qdrant_client.http.models import Distance
from qdrant_client.http.models import SparseVector
from qdrant_client.http.models import SparseVectorParams
from qdrant_client.http.models import VectorParams
from typing import Generator

distance_metric_map = {
    "cosine": models.Distance.COSINE,
    "euclid": models.Distance.EUCLID,
    "dot": models.Distance.DOT,
}

class QdrantManager:

    def __init__(self):
        """
        Initialize Qdrant client connection.
        """
        qdrant_api_key = os.environ.get("QDRANT_API_KEY", None)
        url = os.environ.get("QDRANT_URL", None)
        host = os.environ.get("QDRANT_HOST", None)
        if not ((qdrant_api_key and url) or host):
            raise ValueError("Qdrant API key and URL or host must be provided")

        self.client = QdrantClient(
            url=url, api_key=qdrant_api_key, host=host, port=6333
        )

    def get_collection(self, collection_name: str) -> common_types.CollectionInfo:
        return self.client.get_collection(collection_name)

    def collection_exists(self, collection_name: str) -> bool:
        return self.client.collection_exists(collection_name)

    def get_or_create_collection(
        self,
        collection_name: str,
        vector_size: int,
        distance_metric: str = "Cosine",
        indexed_fields: List[str] = None,
    ) -> bool:
        """
        Get an existing collection or create a new one if it doesn't exist.
        Args:
            collection_name: Name of the collection
            vector_size: Size of vector embeddings
            distance_metric: Distance function (Cosine, Dot, Euclid)
            indexed_fields: List of payload fields to be indexed for filtering

        Returns:
            bool: True if collection exists or was created successfully
        """

        try:
            # Check if collection exists
            collections = self.client.get_collections()
            if collection_name in [c.name for c in collections.collections]:
                return True

            # If not, create new collection
            return self.create_collection(
                collection_name=collection_name,
                vector_size=vector_size,
                distance_metric=distance_metric,
                indexed_fields=indexed_fields,
            )

        except Exception:
            err = traceback.format_exc()
            print(f"Error in get_or_create_collection: {str(err)}")
            return False

    def create_collection(
        self,
        collection_name: str,
        vector_size: int,
        distance_metric: str = "Cosine",
        indexed_fields: List[str] = None,
    ) -> bool:
        """
        Create a new collection with specified parameters.

        Args:
            collection_name: Name of the collection
            vector_size: Size of vector embeddings
            distance_metric: Distance function (Cosine, Dot, Euclid)
            indexed_fields: List of payload fields to be indexed for filtering

        Returns:
            bool: True if collection was created successfully
        """

        try:
            # Define vector configuration
            vector_config = models.VectorParams(
                size=vector_size,
                distance=distance_metric_map.get(
                    distance_metric, models.Distance.COSINE
                ),
            )

            # Create collection
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=vector_config,
            )
            return True

        except Exception as e:
            print(f"Error creating collection: {str(e)}")
            return False

    def delete_collection(self, collection_name: str) -> bool:
        """
        Delete an existing collection.

        Args:
            collection_name: Name of the collection to delete

        Returns:
            bool: True if collection was deleted successfully
        """

        try:
            self.get_collection_info(collection_name)
            self.client.delete_collection(collection_name=collection_name)
            return True
        except Exception as e:
            print(f"Error deleting collection: {str(e)}")
            return False

    def add_vectors(
        self,
        collection_name: str,
        vectors: Union[List[List[float]], np.ndarray],
        metadata_list: List[Dict[str, Any]],
        ids: Optional[List[Union[str, int]]] = None,
    ) -> bool:
        """
        Add vectors with payload to the collection.

        Args:
            collection_name: Name of the collection
            vectors: List of vectors to add
            metadata_list: List of payload dictionaries corresponding to vectors
            ids: Optional list of IDs for the points

        Returns:
            bool: True if points were added successfully
        """

        try:
            # Generate sequential IDs if none provided
            if ids is None:
                ids = list(range(len(vectors)))

            # Create points
            points = [
                models.PointStruct(
                    id=id_,
                    vector=(
                        vector.tolist() if isinstance(vector, np.ndarray) else vector
                    ),
                    payload=metadata_,
                )
                for id_, vector, metadata_ in zip(ids, vectors, metadata_list)
            ]

            # Upsert points to collection
            self.client.upsert(collection_name=collection_name, points=points)
            return True

        except Exception as e:
            print(f"Error adding points: {str(e)}")
            return False

    def search_vectors(
        self,
        collection_name: str,
        query_vector: List[float],
        filter_conditions: Optional[Dict] = None,
        limit: int = 10,
        score_threshold: Optional[float] = None,
        include_payload_fields: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Search for similar vectors with optional filtering.

        Args:
            collection_name: Name of the collection to search in
            query_vector: Vector to search for
            filter_conditions: Optional dictionary of filter conditions
            limit: Maximum number of results to return
            score_threshold: Minimum similarity threshold
            include_payload_fields: Optional list of payload fields to exclude from results
        Returns:
            List of dictionaries containing search results
        """

        try:
            # Ensure filter_conditions includes integrator_id
            if filter_conditions is None:
                filter_conditions = {}

            # Convert filter conditions to Qdrant filter format
            search_filter = models.Filter(
                must=[
                    models.FieldCondition(key=key, match=models.MatchValue(value=value))
                    for key, value in filter_conditions.items()
                ]
            )

            # Perform search
            search_results = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                query_filter=search_filter,
                limit=limit,
                score_threshold=score_threshold,
                with_payload=include_payload_fields,
            )

            # Format results
            formatted_results = []
            for result in search_results:
                formatted_results.append(
                    {"id": result.id, "score": result.score, "payload": result.payload}
                )

            return formatted_results

        except Exception as e:

            print(f"Error performing search: {str(e)}")
            print(traceback.format_exc(limit=4))
            return []

    def get_collection_info(self, collection_name: str) -> Dict:
        """
        Get information about a collection.

        Args:
            collection_name: Name of the collection

        Returns:
            Dictionary containing collection information
        """

        try:
            collection_info = self.client.get_collection(collection_name)
            if not collection_info:
                return {
                    "name": None,
                    "vector_size": None,
                    "distance": None,
                    "points_count": None,
                    "indexed_fields": [],
                }
            print(collection_info)
            return {
                "name": collection_info.name,
                "vector_size": collection_info.config.params.vectors.size,
                "distance": collection_info.config.params.vectors.distance,
                "points_count": collection_info.points_count,
                "indexed_fields": (
                    list(collection_info.config.params.payloads.keys())
                    if collection_info.config.params.payloads
                    else []
                ),
            }
        except Exception as e:
            print(f"Error getting collection info: {str(e)}")
            return {}

    def list_all_collections(self):
        """
        Get all collections
        """
        return self.client.get_collections()

    def get_points_by_filter(
        self, collection_name: str, filter_conditions: Dict[str, Any]
    ) -> List[str]:
        """
        Get point IDs matching the filter conditions.

        Args:
            collection_name: Name of the collection
            filter_conditions: Filter conditions to select points

        Returns:
            List of point IDs matching the filter
        """
        try:
            filter_must = [
                models.FieldCondition(key=key, match=models.MatchValue(value=value))
                for key, value in filter_conditions.items()
            ]

            # Search with filter to get matching points
            response = self.client.scroll(
                collection_name=collection_name,
                scroll_filter=models.Filter(must=filter_must),
                limit=100,  # Adjust based on your needs
            )

            # Extract point IDs from response
            return [point.id for point in response[0]]
        except Exception as e:
            print(f"Error getting points: {str(e)}")
            return []

    def update_payload(
        self,
        collection_name: str,
        points_selector: Dict[str, Any],
        payload: Dict[str, Any],
    ) -> bool:
        """
        Update payload for points matching the selector.

        Args:
            collection_name: Name of the collection
            points_selector: Filter conditions to select points to update
            payload: New payload data to set

        Returns:
            bool: True if update was successful
        """
        try:
            # First get the point IDs matching the filter
            point_ids = self.get_points_by_filter(collection_name, points_selector)

            if not point_ids:
                print("No points found matching the filter")
                return False

            # Update payload for the found points
            self.client.set_payload(
                collection_name=collection_name, payload=payload, points=point_ids
            )
            return True
        except Exception as e:
            print(f"Error updating payload: {str(e)}")
            return False

    def delete_by_filter(
        self, collection_name: str, filter_conditions: Dict[str, Any]
    ) -> bool:
        """
        Delete points from collection based on filter conditions.

        Args:
            collection_name: Name of the collection
            filter_conditions: Filter conditions to select points to delete

        Returns:
            bool: True if deletion was successful
        """
        try:
            # First get the point IDs matching the filter
            point_ids = self.get_points_by_filter(collection_name, filter_conditions)

            if not point_ids:
                print("No points found matching the filter")
                return False

            # Delete the found points
            self.client.delete(
                collection_name=collection_name,
                points_selector=models.PointIdsList(points=point_ids),
            )
            return True
        except Exception as e:
            print(f"Error deleting points: {str(e)}")
            return False

    def create_hybrid_collection(
        self,
        collection_name: str,
        dense_vector_size: int,
        distance_metric: str = "Cosine",
    ) -> bool:
        """Create a hybrid collection with both dense and sparse vector support"""
        try:
            # Define vector configurations
            vectors_config = {
                "text-dense": VectorParams(
                    size=dense_vector_size,
                    distance=distance_metric_map.get(distance_metric, Distance.COSINE),
                )
            }

            # Add sparse vector config
            sparse_vectors_config = {"text-sparse": SparseVectorParams()}

            # Create collection
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=vectors_config,
                sparse_vectors_config=sparse_vectors_config,
            )
            return True

        except Exception as e:
            print(f"Error creating hybrid collection: {str(e)}")
            return False

    def get_or_create_hybrid_collection(
        self,
        collection_name: str,
        dense_vector_size: int,
        distance_metric: str = "Cosine",
    ) -> bool:
        try:
            # Check if collection exists
            if self.collection_exists(collection_name):
                print(f"Collection {collection_name} already exists")
                return True

            print(f"Creating hybrid collection {collection_name}")

            # If not, create new collection
            return self.create_hybrid_collection(
                collection_name=collection_name,
                dense_vector_size=dense_vector_size,
                distance_metric=distance_metric,
            )
        except Exception as e:
            print(f"Error getting or creating hybrid collection: {str(e)}")
            return False

    def hybrid_search(
        self,
        collection_name: str,
        dense_vector: List[float],
        sparse_vector: SparseVector,
        filter_conditions: Optional[Dict] = None,
        limit: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[Dict]:
        """
        Search using both dense and sparse vectors
        """
        try:
            search_filter = None
            if filter_conditions:
                search_filter = models.Filter(
                    must=[
                        models.FieldCondition(
                            key=key, match=models.MatchValue(value=value)
                        )
                        for key, value in filter_conditions.items()
                    ]
                )

            search_results = self.client.query_points(
                collection_name=collection_name,
                prefetch=[
                    models.Prefetch(
                        query=models.SparseVector(
                            indices=sparse_vector.indices, values=sparse_vector.values
                        ),
                        using="text-sparse",
                        limit=limit,
                    ),
                    models.Prefetch(
                        query=dense_vector,
                        using="text-dense",
                        limit=limit,
                    ),
                ],
                query=models.FusionQuery(fusion=models.Fusion.RRF),
                score_threshold=score_threshold,
                query_filter=search_filter,
                limit=limit,
            )

            return search_results.points[:limit]

        except Exception as e:
            print(f"Error performing hybrid search: {str(e)}")
            return []

    def add_points_to_hybrid_collection(
        self,
        collection_name: str,
        dense_vectors: List[float],
        sparse_vectors: Dict[str, List[int]],
        payloads: Dict[str, Any],
        ids: Optional[List[Union[str, int]]] = None,
    ) -> bool:
        """Add points to a hybrid collection"""
        try:
            if isinstance(sparse_vectors, Generator):
                sparse_vectors = list(sparse_vectors)

            assert len(dense_vectors) == len(sparse_vectors) == len(payloads)
            print(len(dense_vectors), len(sparse_vectors), len(payloads))
            # print(dense_vectors[0])
            # print(sparse_vectors)

            # Generate sequential IDs if none provided
            if ids is None:
                ids = list(range(len(dense_vectors)))

            # Create points
            points = []
            for idx, dense, sparse, payload in zip(
                ids, dense_vectors, sparse_vectors, payloads
            ):
                if isinstance(sparse, list):
                    sparse = sparse[0]
                print(len(sparse.indices), len(sparse.values), len(dense))
                point = models.PointStruct(
                    id=idx,
                    vector={
                        "text-dense": dense,
                        "text-sparse": {
                            "indices": sparse.indices,
                            "values": sparse.values,
                        },
                    },
                    payload=payload,
                )
                points.append(point)

            # Upsert points to collection
            self.client.upsert(collection_name=collection_name, points=points)
            return True
        except Exception as e:
            import traceback
            print(f"Error adding points to hybrid collection: {str(e)}")
            print(traceback.format_exc(limit=4))
            return False