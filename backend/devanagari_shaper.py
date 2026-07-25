"""
Devanagari Text Shaper
Handles proper text shaping for Hindi/Devanagari script including matras, conjuncts, and combined glyphs
"""

import re
from typing import List, Tuple, Dict
from dataclasses import dataclass


@dataclass
class ShapedGlyph:
    """Represents a shaped glyph with position information"""
    character: str
    x: float
    y: float
    width: float
    is_matra: bool = False
    is_conjunct: bool = False
    base_char: str = None


class DevanagariShaper:
    """
    Shapes Devanagari text for proper rendering.
    Handles matras, conjuncts, and complex glyph combinations.
    """
    
    def __init__(self):
        # Common Devanagari matras (vowel signs)
        self.matras = {
            'ा': 'aa',  # aa matra
            'ि': 'i',   # i matra
            'ी': 'ii',  # ii matra
            'ु': 'u',   # u matra
            'ू': 'uu',  # uu matra
            'े': 'e',   # e matra
            'ै': 'ai',  # ai matra
            'ो': 'o',   # o matra
            'ौ': 'au',  # au matra
            'ं': 'anusvara',  # anusvara
            'ः': 'visarga',   # visarga
            '़': 'nukta',     # nukta
        }
        
        # Common conjuncts (ligatures)
        self.conjuncts = {
            'क्ष': 'ksha',
            'त्र': 'tra',
            'ज्ञ': 'jna',
            'श्र': 'shra',
            'द्व': 'dva',
            'स्त': 'sta',
            'न्त': 'nta',
            'म्प': 'mpa',
        }
        
        # Base character widths (approximate for positioning)
        self.char_widths = {
            # Consonants
            'क': 40, 'ख': 40, 'ग': 40, 'घ': 40, 'ङ': 40,
            'च': 40, 'छ': 40, 'ज': 40, 'झ': 40, 'ञ': 40,
            'ट': 40, 'ठ': 40, 'ड': 40, 'ढ': 40, 'ण': 40,
            'त': 40, 'थ': 40, 'द': 40, 'ध': 40, 'न': 40,
            'प': 40, 'फ': 40, 'ब': 40, 'भ': 40, 'म': 40,
            'य': 40, 'र': 40, 'ल': 40, 'व': 40,
            'श': 40, 'ष': 40, 'स': 40, 'ह': 40,
            # Vowels
            'अ': 40, 'आ': 40, 'इ': 40, 'ई': 40, 'उ': 40, 'ऊ': 40,
            'ऋ': 40, 'ए': 40, 'ऐ': 40, 'ओ': 40, 'औ': 40,
            # Matras (narrower)
            'ा': 15, 'ि': 15, 'ी': 15, 'ु': 15, 'ू': 15,
            'े': 15, 'ै': 15, 'ो': 15, 'ौ': 15,
            # Special
            'ं': 10, 'ः': 10, '़': 5,
            # Symbols
            'ॐ': 50,
        }
        
        # Default width for unknown characters
        self.default_width = 40
    
    def shape_text(self, text: str, font_size: int = 48) -> List[ShapedGlyph]:
        """
        Shape Devanagari text into positioned glyphs.
        
        Args:
            text: The Hindi text to shape
            font_size: Font size for scaling
        
        Returns:
            List of ShapedGlyph objects with position information
        """
        glyphs = []
        x = 0
        y = 0
        scale = font_size / 48.0  # Scale factor based on reference size
        
        # First pass: identify conjuncts
        processed_text = self._process_conjuncts(text)
        
        # Second pass: shape characters with matras
        i = 0
        while i < len(processed_text):
            char = processed_text[i]
            
            # Check if this is a matra
            if char in self.matras:
                # Matra should be attached to previous character
                if glyphs:
                    last_glyph = glyphs[-1]
                    matra_glyph = ShapedGlyph(
                        character=char,
                        x=last_glyph.x + last_glyph.width * 0.8,
                        y=last_glyph.y - 10,
                        width=self.char_widths.get(char, self.default_width) * scale,
                        is_matra=True,
                        base_char=last_glyph.character
                    )
                    glyphs.append(matra_glyph)
            else:
                # Regular character
                width = self.char_widths.get(char, self.default_width) * scale
                glyph = ShapedGlyph(
                    character=char,
                    x=x,
                    y=y,
                    width=width,
                    is_matra=False,
                    is_conjunct=char in self.conjuncts
                )
                glyphs.append(glyph)
                x += width
            
            i += 1
        
        return glyphs
    
    def _process_conjuncts(self, text: str) -> str:
        """
        Process text to identify and mark conjuncts.
        This is a simplified version - real shaping requires complex font engine.
        """
        # For now, just return text as-is
        # In production, this would use Harfbuzz or similar for proper shaping
        return text
    
    def get_text_width(self, text: str, font_size: int = 48) -> float:
        """
        Calculate the total width of shaped text.
        
        Args:
            text: The Hindi text
            font_size: Font size for scaling
        
        Returns:
            Total width in pixels
        """
        glyphs = self.shape_text(text, font_size)
        if not glyphs:
            return 0
        
        # Find the rightmost edge
        max_x = max(g.x + g.width for g in glyphs)
        return max_x
    
    def get_text_height(self, text: str, font_size: int = 48) -> float:
        """
        Calculate the height of shaped text (including matras).
        
        Args:
            text: The Hindi text
            font_size: Font size for scaling
        
        Returns:
            Total height in pixels
        """
        glyphs = self.shape_text(text, font_size)
        if not glyphs:
            return 0
        
        # Find top and bottom edges
        min_y = min(g.y for g in glyphs if g.is_matra) if any(g.is_matra for g in glyphs) else 0
        max_y = font_size
        
        return max_y - min_y
    
    def normalize_text(self, text: str) -> str:
        """
        Normalize Devanagari text (handle Unicode normalization).
        
        Args:
            text: The Hindi text to normalize
        
        Returns:
            Normalized text string
        """
        # Apply Unicode normalization
        import unicodedata
        return unicodedata.normalize('NFC', text)
    
    def contains_matras(self, text: str) -> bool:
        """Check if text contains any matras"""
        return any(char in self.matras for char in text)
    
    def contains_conjuncts(self, text: str) -> bool:
        """Check if text contains any conjuncts (simplified check)"""
        for conjunct in self.conjuncts:
            if conjunct in text:
                return True
        return False
    
    def split_into_syllables(self, text: str) -> List[str]:
        """
        Split text into syllables for animation timing.
        This is a simplified syllable segmentation.
        
        Args:
            text: The Hindi text
        
        Returns:
            List of syllables
        """
        syllables = []
        current = ""
        
        for char in text:
            if char in self.matras:
                # Matra attaches to current syllable
                current += char
            elif char in [' ', '\t', '\n']:
                # Whitespace ends current syllable
                if current:
                    syllables.append(current)
                    current = ""
            else:
                # New consonant/vowel starts new syllable
                if current:
                    syllables.append(current)
                current = char
        
        if current:
            syllables.append(current)
        
        return syllables
    
    def get_glyph_positions_for_animation(self, text: str, font_size: int = 48) -> List[Tuple[str, float, float]]:
        """
        Get character positions for animation.
        
        Args:
            text: The Hindi text
            font_size: Font size for scaling
        
        Returns:
            List of (character, x, y) tuples
        """
        glyphs = self.shape_text(text, font_size)
        return [(g.character, g.x, g.y) for g in glyphs]


# Global instance
devanagari_shaper = DevanagariShaper()
