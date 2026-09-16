"""
Fact-Shield Report Generator
Phase 2 Task 2 deliverable by Member 4 (Akhil Pandey)

Generates structured fact-checking reports based on retrieved evidence chunks,
assigning verdicts (TRUE, FALSE, PARTIALLY_TRUE, UNVERIFIED) and confidence scores.
"""

from typing import List, Dict, Any, Optional


class FactShieldReportGenerator:
    """
    Evaluates factual claims against retrieved evidence and outputs
    standardized Fact-Shield reports.
    """

    def __init__(self, confidence_threshold: float = 0.6):
        self.confidence_threshold = confidence_threshold

    def generate_report(
        self,
        claim: str,
        evidence_list: List[Dict[str, Any]],
        context_notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generates a Fact-Shield report for a single claim.
        
        Input evidence format:
        [
            {
                "text": "...",
                "source": "Snopes",
                "source_url": "https://...",
                "relevance_score": 0.85,
                "stance": "REFUTES" | "SUPPORTS" | "NEUTRAL"
            }
        ]
        """
        if not claim or not claim.strip():
            return self._empty_report("No claim provided.")

        if not evidence_list:
            return {
                "claim": claim,
                "evidence": [],
                "verdict": "UNVERIFIED",
                "confidence": 0.20,
                "reasoning": "Insufficient evidence found in trusted knowledge bases to verify or refute this claim.",
                "sources_consulted": 0
            }

        # Analyze evidence stances & relevance
        supporting = [e for e in evidence_list if e.get("stance") == "SUPPORTS" or e.get("relevance_score", 0) > 0.8]
        refuting = [e for e in evidence_list if e.get("stance") == "REFUTES"]
        
        # Calculate verdict and confidence
        total_sources = len(evidence_list)
        max_relevance = max((e.get("relevance_score", 0.5) for e in evidence_list), default=0.5)

        if refuting and not supporting:
            verdict = "FALSE"
            confidence = min(0.98, max_relevance * 0.95 + (0.05 * len(refuting)))
            reasoning = f"Claim is contradicted by {len(refuting)} independent fact-check source(s)."
        elif supporting and not refuting:
            verdict = "TRUE"
            confidence = min(0.98, max_relevance * 0.95 + (0.05 * len(supporting)))
            reasoning = f"Claim is verified and supported by {len(supporting)} independent source(s)."
        elif supporting and refuting:
            verdict = "PARTIALLY_TRUE"
            confidence = round(max_relevance * 0.75, 2)
            reasoning = f"Conflicting evidence: {len(supporting)} supporting source(s) and {len(refuting)} refuting source(s) found."
        else:
            verdict = "UNVERIFIED"
            confidence = 0.35
            reasoning = "Retrieved documents discuss related topics but do not provide definitive evidence to verify the claim."

        # Format evidence list for clean output
        formatted_evidence = []
        for e in evidence_list[:5]:
            formatted_evidence.append({
                "text": e.get("text", "").strip(),
                "source": e.get("source", "Fact-Check Database"),
                "source_url": e.get("source_url", "https://aegis.defense/sources"),
                "relevance_score": round(e.get("relevance_score", 0.5), 4)
            })

        report = {
            "claim": claim,
            "evidence": formatted_evidence,
            "verdict": verdict,
            "confidence": round(confidence, 4),
            "reasoning": reasoning,
            "sources_consulted": total_sources
        }

        if context_notes:
            report["context_notes"] = context_notes

        return report

    def generate_multi_claim_reports(
        self,
        claims: List[str],
        evidence_map: Dict[str, List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """
        Generates individual Fact-Shield reports for multiple claims.
        """
        reports = []
        for claim in claims:
            evidence = evidence_map.get(claim, [])
            report = self.generate_report(claim, evidence)
            reports.append(report)
        return reports

    def _empty_report(self, reason: str) -> Dict[str, Any]:
        return {
            "claim": "",
            "evidence": [],
            "verdict": "UNVERIFIED",
            "confidence": 0.0,
            "reasoning": reason,
            "sources_consulted": 0
        }
