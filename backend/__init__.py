"""
Backend Module for Handwriting Animation
Provides path generation and text shaping services
"""

from .mantra_path_library import mantra_path_library, MantraPathLibrary, MantraPaths, StrokePath
from .devanagari_shaper import devanagari_shaper, DevanagariShaper, ShapedGlyph

__all__ = [
    'mantra_path_library',
    'MantraPathLibrary',
    'MantraPaths',
    'StrokePath',
    'devanagari_shaper',
    'DevanagariShaper',
    'ShapedGlyph'
]
