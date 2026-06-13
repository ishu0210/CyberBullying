import logging
from typing import Optional
from pydantic import BaseModel
from transformers import pipeline
import torch

logger = logging.getLogger(__name__)

# Categories for classification
CATEGORIES = [
    "harassment",
    "hate_speech",
    "threat",
    "toxic",
    "insult",
    "profanity"
]


class ModerationClassification(BaseModel):
    """Result of text classification"""
    toxicity_score: float  # 0-1
    category: str  # One of CATEGORIES
    confidence: float  # 0-1
    is_toxic: bool  # True if score > threshold


class ModerationService:
    """
    Handles text moderation using unitary/toxic-bert with RoBERTa fallback.
    
    Caches pipeline instance to avoid reloading model on every request.
    Uses GPU if available for faster inference.
    """

    def __init__(self):
        self.pipeline = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._load_pipeline()

    def _load_pipeline(self) -> None:
        """Load the toxic-bert model, fallback to RoBERTa if needed"""
        try:
            logger.info("Loading unitary/toxic-bert pipeline...")
            self.pipeline = pipeline(
                "text-classification",
                model="unitary/toxic-bert",
                device=0 if self.device == "cuda" else -1,
                truncation=True,
                max_length=512
            )
            logger.info("✓ Loaded unitary/toxic-bert")
        except Exception as e:
            logger.warning(f"Failed to load toxic-bert: {str(e)}")
            logger.info("Falling back to roberta-base...")
            try:
                self.pipeline = pipeline(
                    "text-classification",
                    model="roberta-base",
                    device=0 if self.device == "cuda" else -1,
                    truncation=True,
                    max_length=512
                )
                logger.info("✓ Loaded roberta-base fallback")
            except Exception as e2:
                logger.error(f"Failed to load fallback model: {str(e2)}")
                raise

    def classify_text(self, text: str) -> ModerationClassification:
        """
        Classify text for toxicity.
        
        Args:
            text: The text to classify (will be truncated to 512 tokens)
        
        Returns:
            ModerationClassification with score, category, confidence
        
        Toxicity categories:
        - harassment: targeted abuse directed at someone
        - hate_speech: dehumanizing language based on identity
        - threat: explicit threats of violence
        - toxic: general negative/hostile language
        - insult: direct insults or name-calling
        - profanity: strong language/swearing
        """
        if not text or len(text.strip()) == 0:
            return ModerationClassification(
                toxicity_score=0.0,
                category="safe",
                confidence=1.0,
                is_toxic=False
            )

        try:
            # Truncate to 512 chars (roughly 128 tokens)
            text_truncated = text[:512]

            # Get model prediction
            result = self.pipeline(text_truncated)[0]

            # Extract score (model outputs LABEL_* format)
            label = result["label"]  # e.g., "LABEL_1" for toxic
            raw_score = result["score"]

            # Map label to toxicity score
            label_lower = label.lower()
            if label_lower in ["toxic", "label_1", "1", "yes", "pos", "positive"]:
                toxicity_score = raw_score
            elif label_lower in ["safe", "label_0", "0", "no", "neg", "negative"]:
                toxicity_score = 1.0 - raw_score
            else:
                toxicity_score = raw_score

            # Determine category (in production, use multi-label classification)
            category = self._categorize_text(text, toxicity_score)

            return ModerationClassification(
                toxicity_score=round(toxicity_score, 3),
                category=category,
                confidence=round(raw_score, 3),
                is_toxic=toxicity_score > 0.5
            )

        except Exception as e:
            logger.error(f"Error classifying text: {str(e)}")
            # Return safe classification on error (fail-safe)
            return ModerationClassification(
                toxicity_score=0.0,
                category="unknown",
                confidence=0.0,
                is_toxic=False
            )

    def _categorize_text(self, text: str, toxicity_score: float) -> str:
        """
        Categorize toxic text into specific violation type.
        
        Uses keyword-based heuristics (in production, use multi-label model).
        """
        text_lower = text.lower()

        # Check for specific keywords
        threat_keywords = ["kill", "shoot", "stab", "hurt", "punch", "attack"]
        hate_keywords = ["deserve", "inferior", "subhuman", "filthy"]
        harassment_keywords = ["loser", "pathetic", "stupid", "idiot"]
        insult_keywords = ["dumb", "ugly", "fat", "liar"]
        profanity_keywords = ["damn", "hell", "crap"]  # Mild examples

        if any(kw in text_lower for kw in threat_keywords):
            return "threat"
        if any(kw in text_lower for kw in hate_keywords):
            return "hate_speech"
        if any(kw in text_lower for kw in harassment_keywords):
            return "harassment"
        if any(kw in text_lower for kw in insult_keywords):
            return "insult"
        if any(kw in text_lower for kw in profanity_keywords):
            return "profanity"

        # Default based on score
        if toxicity_score > 0.7:
            return "toxic"
        elif toxicity_score > 0.5:
            return "harassment"
        else:
            return "profanity"

    def batch_classify(self, texts: list[str]) -> list[ModerationClassification]:
        """Classify multiple texts at once"""
        return [self.classify_text(text) for text in texts]


# Global instance
_moderation_service: Optional[ModerationService] = None


def get_moderation_service() -> ModerationService:
    """Get or create global moderation service instance"""
    global _moderation_service
    if _moderation_service is None:
        _moderation_service = ModerationService()
    return _moderation_service
