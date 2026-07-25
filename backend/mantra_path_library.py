"""
Mantra Path Library
Contains custom stroke path data for high-quality handwriting animation
"""

import json
from typing import Dict, List, Tuple
from dataclasses import dataclass

@dataclass
class StrokePath:
    """Represents a single stroke in handwriting"""
    points: List[Tuple[float, float]]  # (x, y) coordinates
    pressure: List[float] = None  # Optional pressure values (0-1)
    
    def __post_init__(self):
        if self.pressure is None:
            self.pressure = [1.0] * len(self.points)


@dataclass
class MantraPaths:
    """Complete stroke paths for a mantra"""
    text: str
    language: str
    strokes: List[StrokePath]
    width: float
    height: float


class MantraPathLibrary:
    """
    Library of custom handwriting stroke paths for mantras.
    Provides high-quality animation paths for key mantras.
    """
    
    def __init__(self):
        self.paths: Dict[str, MantraPaths] = {}
        self._load_builtin_paths()
    
    def _load_builtin_paths(self):
        """Load built-in stroke paths for common mantras"""
        
        # English: Radha
        self.paths['radha_english'] = MantraPaths(
            text='Radha',
            language='english',
            strokes=[
                # R
                StrokePath([(0, 0), (0, 40), (15, 40), (25, 30), (25, 20), (15, 10), (0, 10)]),
                StrokePath([(0, 20), (15, 20)]),
                # a
                StrokePath([(35, 20), (35, 40), (50, 40), (55, 35), (50, 30), (35, 30)]),
                # d
                StrokePath([(65, 0), (65, 40), (75, 40), (85, 30), (85, 20), (75, 10), (65, 10)]),
                # h
                StrokePath([(95, 0), (95, 40), (105, 40), (115, 30), (115, 20), (105, 10), (95, 10)]),
                # a
                StrokePath([(125, 20), (125, 40), (140, 40), (145, 35), (140, 30), (125, 30)]),
            ],
            width=150,
            height=40
        )
        
        # Hindi: राधा (Radha)
        self.paths['radha_hindi'] = MantraPaths(
            text='राधा',
            language='hindi',
            strokes=[
                # र (Ra)
                StrokePath([(0, 20), (0, 40), (10, 40), (20, 30), (20, 20), (10, 10), (0, 10)]),
                StrokePath([(0, 10), (25, 10)]),  # Shirorekha (headline)
                # ा (aa matra)
                StrokePath([(25, 5), (35, 0), (45, 5)]),
                # ध (dha)
                StrokePath([(50, 20), (50, 40), (60, 40), (70, 30), (70, 20), (60, 10), (50, 10)]),
                StrokePath([(50, 10), (75, 10)]),  # Shirorekha
                StrokePath([(55, 25), (65, 35)]),  # Da loop
                # ा (aa matra)
                StrokePath([(75, 5), (85, 0), (95, 5)]),
                # ा (aa matra for dha)
                StrokePath([(75, 5), (85, 0), (95, 5)]),
            ],
            width=100,
            height=40
        )
        
        # English: Krishna
        self.paths['krishna_english'] = MantraPaths(
            text='Krishna',
            language='english',
            strokes=[
                # K
                StrokePath([(0, 0), (0, 40), (25, 10), (0, 10)]),
                StrokePath([(0, 25), (25, 40)]),
                # r
                StrokePath([(35, 20), (35, 40), (45, 40), (50, 35), (45, 30), (35, 30)]),
                # i
                StrokePath([(55, 10), (55, 40), (60, 40)]),
                StrokePath([(55, 0), (55, 5)]),
                # s
                StrokePath([(65, 40), (75, 40), (80, 35), (75, 30), (65, 30), (60, 25), (65, 20), (75, 20), (80, 15), (75, 10), (65, 10)]),
                # h
                StrokePath([(85, 0), (85, 40), (95, 40), (105, 30), (105, 20), (95, 10), (85, 10)]),
                # n
                StrokePath([(110, 20), (110, 40), (120, 40), (130, 30), (130, 20), (120, 10), (110, 10)]),
                # a
                StrokePath([(135, 20), (135, 40), (150, 40), (155, 35), (150, 30), (135, 30)]),
            ],
            width=160,
            height=40
        )
        
        # Hindi: कृष्ण (Krishna)
        self.paths['krishna_hindi'] = MantraPaths(
            text='कृष्ण',
            language='hindi',
            strokes=[
                # क (Ka)
                StrokePath([(0, 20), (0, 40), (10, 40), (20, 30), (20, 20), (10, 10), (0, 10)]),
                StrokePath([(0, 10), (25, 10)]),  # Shirorekha
                # ृ (vowel sign r)
                StrokePath([(10, 5), (15, 0), (20, 5)]),
                # ष (Sha)
                StrokePath([(30, 20), (30, 40), (40, 40), (50, 30), (50, 20), (40, 10), (30, 10)]),
                StrokePath([(30, 10), (55, 10)]),  # Shirorekha
                StrokePath([(35, 25), (45, 35), (40, 30), (45, 25)]),  # Sha complex
                # ण (Na retroflex)
                StrokePath([(60, 20), (60, 40), (70, 40), (80, 30), (80, 20), (70, 10), (60, 10)]),
                StrokePath([(60, 10), (85, 10)]),  # Shirorekha
                StrokePath([(65, 25), (75, 35)]),  # Na loop
            ],
            width=90,
            height=40
        )
        
        # English: Ram
        self.paths['ram_english'] = MantraPaths(
            text='Ram',
            language='english',
            strokes=[
                # R
                StrokePath([(0, 0), (0, 40), (15, 40), (25, 30), (25, 20), (15, 10), (0, 10)]),
                StrokePath([(0, 20), (15, 20)]),
                # a
                StrokePath([(30, 20), (30, 40), (45, 40), (50, 35), (45, 30), (30, 30)]),
                # m
                StrokePath([(55, 20), (55, 40), (65, 40), (75, 30), (75, 20), (65, 10), (55, 10)]),
                StrokePath([(65, 10), (75, 10), (85, 20), (85, 40), (95, 40), (105, 30), (105, 20), (95, 10), (85, 10)]),
            ],
            width=110,
            height=40
        )
        
        # Hindi: राम (Ram)
        self.paths['ram_hindi'] = MantraPaths(
            text='राम',
            language='hindi',
            strokes=[
                # र (Ra)
                StrokePath([(0, 20), (0, 40), (10, 40), (20, 30), (20, 20), (10, 10), (0, 10)]),
                StrokePath([(0, 10), (25, 10)]),  # Shirorekha
                # ा (aa matra)
                StrokePath([(25, 5), (35, 0), (45, 5)]),
                # म (Ma)
                StrokePath([(50, 20), (50, 40), (60, 40), (70, 30), (70, 20), (60, 10), (50, 10)]),
                StrokePath([(50, 10), (75, 10)]),  # Shirorekha
                StrokePath([(55, 25), (65, 35)]),  # Ma loop
            ],
            width=80,
            height=40
        )
        
        # English: Om
        self.paths['om_english'] = MantraPaths(
            text='Om',
            language='english',
            strokes=[
                # O
                StrokePath([(0, 20), (0, 40), (10, 40), (20, 35), (20, 25), (10, 20), (0, 20)]),
                StrokePath([(0, 20), (10, 20), (20, 25), (20, 35), (10, 40), (0, 40)]),
                # m
                StrokePath([(25, 20), (25, 40), (35, 40), (45, 30), (45, 20), (35, 10), (25, 10)]),
                StrokePath([(35, 10), (45, 10), (55, 20), (55, 40), (65, 40), (75, 30), (75, 20), (65, 10), (55, 10)]),
            ],
            width=80,
            height=40
        )
        
        # Hindi: ॐ (Om symbol)
        self.paths['om_hindi'] = MantraPaths(
            text='ॐ',
            language='hindi',
            strokes=[
                # Om symbol - simplified path representation
                StrokePath([(20, 10), (10, 20), (10, 35), (20, 40), (35, 40), (45, 35), (45, 20), (35, 10), (20, 10)]),
                StrokePath([(20, 10), (27, 15), (27, 35), (20, 40), (35, 40), (42, 35), (42, 15), (35, 10), (20, 10)]),
                StrokePath([(27, 25), (35, 25)]),
                StrokePath([(27, 25), (27, 15), (35, 15), (35, 25)]),
            ],
            width=55,
            height=50
        )
    
    def get_paths(self, text: str, language: str) -> MantraPaths:
        """
        Get stroke paths for a mantra.
        
        Args:
            text: The mantra text
            language: 'english' or 'hindi'
        
        Returns:
            MantraPaths object with stroke data, or None if not found
        """
        key = f"{text.lower()}_{language}"
        return self.paths.get(key)
    
    def has_paths(self, text: str, language: str) -> bool:
        """Check if custom paths exist for a mantra"""
        key = f"{text.lower()}_{language}"
        return key in self.paths
    
    def add_custom_paths(self, mantra_paths: MantraPaths):
        """Add custom stroke paths for a mantra"""
        key = f"{mantra_paths.text.lower()}_{mantra_paths.language}"
        self.paths[key] = mantra_paths
    
    def to_json(self, text: str, language: str) -> str:
        """Export mantra paths as JSON for frontend use"""
        paths = self.get_paths(text, language)
        if not paths:
            return None
        
        data = {
            'text': paths.text,
            'language': paths.language,
            'width': paths.width,
            'height': paths.height,
            'strokes': [
                {
                    'points': stroke.points,
                    'pressure': stroke.pressure
                }
                for stroke in paths.strokes
            ]
        }
        return json.dumps(data)
    
    def from_json(self, json_str: str) -> MantraPaths:
        """Import mantra paths from JSON"""
        data = json.loads(json_str)
        strokes = [
            StrokePath(
                points=s['points'],
                pressure=s.get('pressure')
            )
            for s in data['strokes']
        ]
        return MantraPaths(
            text=data['text'],
            language=data['language'],
            strokes=strokes,
            width=data['width'],
            height=data['height']
        )


# Global instance
mantra_path_library = MantraPathLibrary()
