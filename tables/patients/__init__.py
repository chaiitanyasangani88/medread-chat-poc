"""
Patient table module for Medical RAG system.
"""

from .schema import PatientSchema
from .operations import PatientDB

__all__ = ["PatientSchema", "PatientDB"]