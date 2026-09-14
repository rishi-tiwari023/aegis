"""
RAG Query Preprocessing & Claim Extraction Module
Phase 2 Task 1 deliverable by Member 4 (Akhil Pandey)

Handles input normalization, query expansion, and claim decomposition
prior to vector database retrieval.
"""

import re
from typing import List, Dict, Any


class QueryProcessor:
    """
    Processes and expands user/analyst queries for ChromaDB evidence retrieval.
    """

    def __init__(self):
        self.common_synonyms = {
            "fake": ["disinformation", "misleading", "synthetic", "fabricated"],
            "bot": ["automated account", "sybil", "agent"],
            "hack": ["breach", "unauthorized access", "compromise"],
            "virus": ["malware", "threat", "payload"],
            "election": ["vote", "ballot", "campaign"]
        }

    def clean_query(self, query: str) -> str:
        """Normalizes whitespace and removes unwanted control characters."""
        if not query:
            return ""
        # Remove unusual control chars but keep normal punctuation
        cleaned = re.sub(r'[\r\n\t]+', ' ', query)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        return cleaned

    def expand_query(self, query: str) -> List[str]:
        """
        Generates alternate phrasings for a query using synonym substitution.
        Returns list of expanded query variations.
        """
        cleaned = self.clean_query(query)
        if not cleaned:
            return []

        expanded = [cleaned]
        words = cleaned.lower().split()

        for word in words:
            if word in self.common_synonyms:
                for syn in self.common_synonyms[word]:
                    # Replace word with synonym
                    alt = re.sub(rf'\b{re.escape(word)}\b', syn, cleaned, flags=re.IGNORECASE)
                    if alt not in expanded:
                        expanded.append(alt)

        return expanded[:5]  # Limit to top 5 query variations

    def extract_claims(self, text: str) -> List[str]:
        """
        Splits a complex multi-sentence narrative into individual factual claims.
        """
        cleaned = self.clean_query(text)
        if not cleaned:
            return []

        # Split on sentence boundaries
        raw_sentences = re.split(r'(?<=[.!?])\s+', cleaned)
        claims = []

        for stmt in raw_sentences:
            stmt = stmt.strip()
            # Filter out non-verifiable trivial phrases
            if len(stmt.split()) >= 4:
                claims.append(stmt)

        return claims if claims else [cleaned]
