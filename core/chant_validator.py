"""
Chant Validator with Fuzzy Matching
Validates recognized speech against expected mantras with configurable tolerance.
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from difflib import SequenceMatcher
import re
import unicodedata


@dataclass
class MantraVariant:
    """Represents a variant of a mantra"""
    text: str
    language: str  # 'english', 'hindi', 'romanized'
    weight: float = 1.0  # Weight for matching priority


@dataclass
class ValidationResult:
    """Result of chant validation"""
    is_valid: bool
    matched_text: str
    confidence: float
    expected_mantra: str
    matched_variant: Optional[MantraVariant] = None
    reason: str = ""


class ChantValidator:
    """
    Validates recognized speech against expected mantras using fuzzy matching.
    Supports English, Hindi, and Romanized Hindi variants.
    """
    
    def __init__(self, 
                 similarity_threshold: float = 0.7,
                 confidence_threshold: float = 0.6,
                 enable_fuzzy_matching: bool = True):
        """
        Initialize chant validator.
        
        Args:
            similarity_threshold: Minimum similarity score (0.0-1.0) for fuzzy match
            confidence_threshold: Minimum combined confidence to accept
            enable_fuzzy_matching: Enable fuzzy string matching
        """
        self.similarity_threshold = similarity_threshold
        self.confidence_threshold = confidence_threshold
        self.enable_fuzzy_matching = enable_fuzzy_matching
        
        # Predefined mantra variants
        self.mantra_variants: Dict[str, List[MantraVariant]] = {
            'radha': [
                MantraVariant('radha', 'english', 1.0),
                MantraVariant('radhe', 'english', 0.95),
                MantraVariant('राधा', 'hindi', 1.0),
                MantraVariant('राधे', 'hindi', 0.95),
            ],
            'krishna': [
                MantraVariant('krishna', 'english', 1.0),
                MantraVariant('krishn', 'english', 0.9),
                MantraVariant('कृष्ण', 'hindi', 1.0),
                MantraVariant('कृष्णा', 'hindi', 0.95),
            ],
            'ram': [
                MantraVariant('ram', 'english', 1.0),
                MantraVariant('rama', 'english', 0.95),
                MantraVariant('राम', 'hindi', 1.0),
                MantraVariant('रामा', 'hindi', 0.95),
            ],
            'shiv': [
                MantraVariant('shiv', 'english', 1.0),
                MantraVariant('shiva', 'english', 0.95),
                MantraVariant('शिव', 'hindi', 1.0),
                MantraVariant('शिवा', 'hindi', 0.95),
            ],
            'om': [
                MantraVariant('om', 'english', 1.0),
                MantraVariant('aum', 'english', 0.95),
                MantraVariant('ॐ', 'hindi', 1.0),
                MantraVariant('ओम', 'hindi', 0.9),
            ],
            'hare krishna': [
                MantraVariant('hare krishna', 'english', 1.0),
                MantraVariant('hare krishan', 'english', 0.9),
                MantraVariant('हरे कृष्ण', 'hindi', 1.0),
                MantraVariant('हरे कृष्णा', 'hindi', 0.95),
            ],
            'hare rama': [
                MantraVariant('hare rama', 'english', 1.0),
                MantraVariant('hare ram', 'english', 0.95),
                MantraVariant('हरे राम', 'hindi', 1.0),
                MantraVariant('हरे रामा', 'hindi', 0.95),
            ],
            'namah shivaya': [
                MantraVariant('namah shivaya', 'english', 1.0),
                MantraVariant('om namah shivaya', 'english', 0.95),
                MantraVariant('नमः शिवाय', 'hindi', 1.0),
                MantraVariant('ॐ नमः शिवाय', 'hindi', 0.95),
            ],
            'ganesh': [
                MantraVariant('ganesh', 'english', 1.0),
                MantraVariant('ganesha', 'english', 0.95),
                MantraVariant('गणेश', 'hindi', 1.0),
                MantraVariant('गणेशा', 'hindi', 0.95),
            ],
            'durga': [
                MantraVariant('durga', 'english', 1.0),
                MantraVariant('दुर्गा', 'hindi', 1.0),
            ],
            'sita': [
                MantraVariant('sita', 'english', 1.0),
                MantraVariant('सीता', 'hindi', 1.0),
            ],
            'hanuman': [
                MantraVariant('hanuman', 'english', 1.0),
                MantraVariant('हनुमान', 'hindi', 1.0),
            ],
            'lakshmi': [
                MantraVariant('lakshmi', 'english', 1.0),
                MantraVariant('लक्ष्मी', 'hindi', 1.0),
            ],
            'saraswati': [
                MantraVariant('saraswati', 'english', 1.0),
                MantraVariant('सरस्वती', 'hindi', 1.0),
            ],
        }
    
    def add_mantra_variant(self, mantra_key: str, variant: MantraVariant):
        """Add a new variant for a mantra"""
        if mantra_key not in self.mantra_variants:
            self.mantra_variants[mantra_key] = []
        self.mantra_variants[mantra_key].append(variant)
    
    def set_expected_mantra(self, mantra: str):
        """Set the expected mantra for validation"""
        self.expected_mantra = mantra.lower().strip()
    
    def validate(self, recognized_text: str, recognition_confidence: float = 1.0) -> ValidationResult:
        """
        Validate recognized text against expected mantra.
        
        Args:
            recognized_text: Text from speech recognition
            recognition_confidence: Confidence from speech recognition (0.0-1.0)
        
        Returns:
            ValidationResult with validation outcome
        """
        if not recognized_text:
            return ValidationResult(
                is_valid=False,
                matched_text="",
                confidence=0.0,
                expected_mantra=getattr(self, 'expected_mantra', ''),
                reason="Empty recognized text"
            )
        
        # Normalize text
        normalized_text = self._normalize_text(recognized_text)
        
        # Get expected mantra variants
        expected_key = getattr(self, 'expected_mantra', 'radha')
        variants = self.mantra_variants.get(expected_key, self.mantra_variants.get('radha', []))
        
        if not variants:
            # If no variants defined, do exact match
            return self._exact_match_validation(normalized_text, recognition_confidence)
        
        # Try to match against variants
        best_match = self._find_best_match(normalized_text, variants)
        
        if best_match:
            combined_confidence = (best_match['similarity'] * 0.6) + (recognition_confidence * 0.4)
            
            if combined_confidence >= self.confidence_threshold:
                return ValidationResult(
                    is_valid=True,
                    matched_text=normalized_text,
                    confidence=combined_confidence,
                    expected_mantra=expected_key,
                    matched_variant=best_match['variant'],
                    reason=f"Matched variant '{best_match['variant'].text}' with similarity {best_match['similarity']:.2f}"
                )
        
        return ValidationResult(
            is_valid=False,
            matched_text=normalized_text,
            confidence=0.0,
            expected_mantra=expected_key,
            reason=f"No match found (best similarity: {best_match['similarity'] if best_match else 0:.2f})"
        )
    
    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison"""
        # Convert to lowercase
        text = text.lower().strip()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Normalize unicode characters
        text = unicodedata.normalize('NFKC', text)
        
        # Remove punctuation except for Hindi characters
        text = re.sub(r'[^\w\s\u0900-\u097F]', '', text)
        
        return text
    
    def _find_best_match(self, text: str, variants: List[MantraVariant]) -> Optional[Dict]:
        """Find the best matching variant"""
        best_match = None
        best_score = 0.0
        
        for variant in variants:
            normalized_variant = self._normalize_text(variant.text)
            
            if self.enable_fuzzy_matching:
                similarity = self._calculate_similarity(text, normalized_variant)
            else:
                similarity = 1.0 if text == normalized_variant else 0.0
            
            # Apply variant weight
            weighted_score = similarity * variant.weight
            
            if weighted_score > best_score:
                best_score = weighted_score
                best_match = {
                    'variant': variant,
                    'similarity': similarity,
                    'weighted_score': weighted_score
                }
        
        return best_match
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two strings using multiple methods"""
        # Method 1: Sequence matcher (difflib)
        seq_similarity = SequenceMatcher(None, text1, text2).ratio()
        
        # Method 2: Contains check (if one contains the other)
        contains_score = 0.0
        if text1 in text2 or text2 in text1:
            contains_score = 0.9
        
        # Method 3: Word overlap for multi-word phrases
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if words1 and words2:
            overlap = len(words1 & words2) / max(len(words1), len(words2))
            word_score = overlap
        else:
            word_score = 0.0
        
        # Combine scores with weights
        combined_score = (seq_similarity * 0.5) + (contains_score * 0.3) + (word_score * 0.2)
        
        return combined_score
    
    def _exact_match_validation(self, text: str, recognition_confidence: float) -> ValidationResult:
        """Perform exact match validation when no variants are defined"""
        expected = getattr(self, 'expected_mantra', 'radha')
        
        if text == expected.lower():
            return ValidationResult(
                is_valid=True,
                matched_text=text,
                confidence=recognition_confidence,
                expected_mantra=expected,
                reason="Exact match"
            )
        
        return ValidationResult(
            is_valid=False,
            matched_text=text,
            confidence=0.0,
            expected_mantra=expected,
            reason="No exact match"
        )
    
    def get_available_mantras(self) -> List[str]:
        """Get list of available mantras"""
        return list(self.mantra_variants.keys())
    
    def get_mantra_variants(self, mantra: str) -> List[MantraVariant]:
        """Get all variants for a specific mantra"""
        return self.mantra_variants.get(mantra.lower(), [])
