"""
Handwriting Animation Engine with SVG Stroke Paths
Generates smooth handwritten-style animations for mantras.
"""

import svgwrite
import math
import random
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import json
import os


class VisualizationMode(Enum):
    """Visualization modes for mantra display"""
    SINGLE = "single"
    FLOW = "flow"
    MANDALA = "mandala"


@dataclass
class HandwritingStyle:
    """Style parameters for handwriting animation"""
    stroke_width: float = 3.0
    stroke_color: str = "#2C3E50"  # Dark blue-gray for visibility
    background_color: str = "#F8F9FA"  # Light gray background
    animation_duration: float = 0.8
    easing: str = "ease-out"
    cursive: bool = True
    randomness: float = 0.1


class HandwritingEngine:
    """
    Generates SVG-based handwriting animations for mantras.
    Uses Bézier curves and stroke-dasharray techniques for smooth path reveal.
    """
    
    def __init__(self, canvas_width: int = 800, canvas_height: int = 600):
        """
        Initialize handwriting engine.
        
        Args:
            canvas_width: Width of the canvas in pixels
            canvas_height: Height of the canvas in pixels
        """
        self.canvas_width = canvas_width
        self.canvas_height = canvas_height
        self.style = HandwritingStyle()
        
        # Position tracking for flow mode
        self._current_x = 50
        self._current_y = canvas_height // 2
        self._line_height = 80
        
        # Position tracking for mandala mode
        self._mandala_angle = 0
        self._mandala_radius = 150
        self._mandala_center = (canvas_width // 2, canvas_height // 2)
    
    def generate_handwriting_svg(self, text: str, 
                                 mode: VisualizationMode = VisualizationMode.SINGLE,
                                 language: str = 'english') -> str:
        """
        Generate SVG with handwriting animation for given text.
        
        Args:
            text: Text to animate
            mode: Visualization mode (single, flow, mandala)
            language: Language of text (english, hindi)
        
        Returns:
            SVG string with animation
        """
        if mode == VisualizationMode.SINGLE:
            return self._generate_single_mode(text, language)
        elif mode == VisualizationMode.FLOW:
            return self._generate_flow_mode(text, language)
        elif mode == VisualizationMode.MANDALA:
            return self._generate_mandala_mode(text, language)
        else:
            return self._generate_single_mode(text, language)
    
    def _generate_single_mode(self, text: str, language: str) -> str:
        """Generate single word centered on canvas"""
        dwg = svgwrite.Drawing(size=(self.canvas_width, self.canvas_height))
        
        # Add background rectangle
        dwg.add(dwg.rect(
            insert=(0, 0),
            size=(self.canvas_width, self.canvas_height),
            fill=self.style.background_color
        ))
        
        # Calculate text position (centered)
        text_width = len(text) * 40  # Approximate
        start_x = (self.canvas_width - text_width) // 2
        start_y = self.canvas_height // 2
        
        # Generate handwriting paths for each character
        paths = self._generate_text_paths(text, start_x, start_y, language)
        
        for i, (path_data, char) in enumerate(paths):
            path = dwg.add(dwg.path(
                d=path_data,
                stroke=self.style.stroke_color,
                stroke_width=self.style.stroke_width,
                fill='none',
                stroke_linecap='round',
                stroke_linejoin='round'
            ))
            
            # Add animation
            path['stroke-dasharray'] = '1000'
            path['stroke-dashoffset'] = '1000'
            path['style'] = f'animation: drawPath {self.style.animation_duration}s {self.style.easing} forwards;'
            path['style'] += f' animation-delay: {i * 0.15}s;'
        
        # Add CSS for animation
        style = dwg.style(f"""
            @keyframes drawPath {{
                to {{
                    stroke-dashoffset: 0;
                }}
            }}
        """)
        dwg.defs.add(style)
        
        return dwg.tostring()
    
    def _generate_flow_mode(self, text: str, language: str) -> str:
        """Generate flow mode with text wrapping across canvas"""
        dwg = svgwrite.Drawing(size=(self.canvas_width, self.canvas_height))
        
        # Add background rectangle
        dwg.add(dwg.rect(
            insert=(0, 0),
            size=(self.canvas_width, self.canvas_height),
            fill=self.style.background_color
        ))
        
        # Generate paths at current position
        paths = self._generate_text_paths(text, self._current_x, self._current_y, language)
        
        text_width = len(text) * 40
        
        for i, (path_data, char) in enumerate(paths):
            path = dwg.add(dwg.path(
                d=path_data,
                stroke=self.style.stroke_color,
                stroke_width=self.style.stroke_width,
                fill='none',
                stroke_linecap='round',
                stroke_linejoin='round'
            ))
            
            path['stroke-dasharray'] = '1000'
            path['stroke-dashoffset'] = '1000'
            path['style'] = f'animation: drawPath {self.style.animation_duration}s {self.style.easing} forwards;'
            path['style'] += f' animation-delay: {i * 0.15}s;'
        
        # Update position for next text
        self._current_x += text_width + 30
        
        # Wrap to next line if needed
        if self._current_x > self.canvas_width - 100:
            self._current_x = 50
            self._current_y += self._line_height
            
            if self._current_y > self.canvas_height - 50:
                self._current_y = 50  # Reset to top
        
        # Add CSS
        style = dwg.style(f"""
            @keyframes drawPath {{
                to {{
                    stroke-dashoffset: 0;
                }}
            }}
        """)
        dwg.defs.add(style)
        
        return dwg.tostring()
    
    def _generate_mandala_mode(self, text: str, language: str) -> str:
        """Generate mandala mode with text arranged in circular pattern"""
        dwg = svgwrite.Drawing(size=(self.canvas_width, self.canvas_height))
        
        # Add background rectangle
        dwg.add(dwg.rect(
            insert=(0, 0),
            size=(self.canvas_width, self.canvas_height),
            fill=self.style.background_color
        ))
        
        # Calculate position on circle
        angle_rad = math.radians(self._mandala_angle)
        x = self._mandala_center[0] + self._mandala_radius * math.cos(angle_rad)
        y = self._mandala_center[1] + self._mandala_radius * math.sin(angle_rad)
        
        # Generate paths at calculated position
        paths = self._generate_text_paths(text, x, y, language)
        
        for i, (path_data, char) in enumerate(paths):
            path = dwg.add(dwg.path(
                d=path_data,
                stroke=self.style.stroke_color,
                stroke_width=self.style.stroke_width,
                fill='none',
                stroke_linecap='round',
                stroke_linejoin='round'
            ))
            
            path['stroke-dasharray'] = '1000'
            path['stroke-dashoffset'] = '1000'
            path['style'] = f'animation: drawPath {self.style.animation_duration}s {self.style.easing} forwards;'
            path['style'] += f' animation-delay: {i * 0.15}s;'
        
        # Update angle for next text
        self._mandala_angle += 30  # 30 degrees increment
        
        # Gradually increase radius for spiral effect
        if self._mandala_angle % 360 == 0:
            self._mandala_radius += 20
        
        # Reset if too large
        if self._mandala_radius > min(self.canvas_width, self.canvas_height) // 2 - 50:
            self._mandala_radius = 150
        
        # Add CSS
        style = dwg.style(f"""
            @keyframes drawPath {{
                to {{
                    stroke-dashoffset: 0;
                }}
            }}
        """)
        dwg.defs.add(style)
        
        return dwg.tostring()
    
    def _generate_text_paths(self, text: str, start_x: float, start_y: float, 
                            language: str) -> List[Tuple[str, str]]:
        """
        Generate SVG path data for each character in text.
        Uses simulated handwriting paths with Bézier curves.
        
        Args:
            text: Text to generate paths for
            start_x: Starting X position
            start_y: Starting Y position
            language: Language of text
        
        Returns:
            List of (path_data, character) tuples
        """
        paths = []
        current_x = start_x
        
        for char in text:
            path_data = self._generate_character_path(char, current_x, start_y, language)
            paths.append((path_data, char))
            
            # Move to next character position
            char_width = self._get_character_width(char, language)
            current_x += char_width
        
        return paths
    
    def _generate_character_path(self, char: str, x: float, y: float, 
                                language: str) -> str:
        """
        Generate SVG path data for a single character.
        Uses simulated handwriting with Bézier curves.
        
        Args:
            char: Character to generate path for
            x: X position
            y: Y position
            language: Language of character
        
        Returns:
            SVG path data string
        """
        char_width = self._get_character_width(char, language)
        char_height = 40
        
        # Add randomness for natural handwriting feel
        randomness = self.style.randomness
        offset_x = random.uniform(-randomness * 5, randomness * 5)
        offset_y = random.uniform(-randomness * 3, randomness * 3)
        
        # Generate different path styles based on character type
        if language == 'hindi' or ord(char) > 127:
            # Hindi/Devanagari characters - more complex paths
            return self._generate_hindi_path(char, x + offset_x, y + offset_y, char_width, char_height)
        else:
            # English/Latin characters
            return self._generate_english_path(char, x + offset_x, y + offset_y, char_width, char_height)
    
    def _generate_english_path(self, char: str, x: float, y: float, 
                               width: float, height: float) -> str:
        """Generate path for English/Latin characters"""
        char_lower = char.lower()
        
        # Simplified handwriting paths for common characters
        # In a production system, this would use actual font outline data
        
        if char_lower == 'a':
            return f"M {x+5} {y+height} Q {x} {y+height/2} {x+width/2} {y} Q {x+width} {y+height/2} {x+width-5} {y+height}"
        elif char_lower == 'b':
            return f"M {x+5} {y} L {x+5} {y+height} Q {x+5} {y+height/2} {x+width/2} {y+height/2} Q {x+width} {y+height/2} {x+width-5} {y+height/2}"
        elif char_lower == 'c':
            return f"M {x+width-5} {y+height/4} Q {x} {y+height/2} {x+width-5} {y+height*0.75}"
        elif char_lower == 'd':
            return f"M {x+width-5} {y} L {x+width-5} {y+height} Q {x+width-5} {y+height/2} {x+width/2} {y+height/2} Q {x} {y+height/2} {x+5} {y+height/2}"
        elif char_lower == 'e':
            return f"M {x+width-5} {y+height/4} Q {x} {y+height/2} {x+width-5} {y+height*0.75} L {x+width-5} {y+height/2} L {x+5} {y+height/2}"
        elif char_lower in ['f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z']:
            # Generic curved path for other letters
            return f"M {x+5} {y+height} Q {x} {y+height/2} {x+width/2} {y} Q {x+width} {y+height/2} {x+width-5} {y+height}"
        else:
            # Default path for unknown characters
            return f"M {x} {y+height} L {x+width} {y+height} L {x+width} {y} L {x} {y} Z"
    
    def _generate_hindi_path(self, char: str, x: float, y: float, 
                            width: float, height: float) -> str:
        """Generate path for Hindi/Devanagari characters"""
        # Simplified paths for Hindi characters
        # In production, would use actual Devanagari font stroke data
        
        # Generic complex path for Hindi characters
        # Devanagari typically has more complex stroke patterns
        
        # Main body
        path = f"M {x+5} {y+height} Q {x} {y+height/2} {x+width/2} {y+height/3} Q {x+width} {y+height/2} {x+width-5} {y+height}"
        
        # Add top line (shirorekha) characteristic of Devanagari
        path += f" M {x} {y+height*0.3} L {x+width} {y+height*0.3}"
        
        # Add vertical strokes for conjuncts
        if random.random() > 0.5:
            path += f" M {x+width*0.3} {y+height*0.3} L {x+width*0.3} {y+height*0.8}"
        
        return path
    
    def _get_character_width(self, char: str, language: str) -> float:
        """Get approximate width for a character"""
        if language == 'hindi' or ord(char) > 127:
            return 50  # Hindi characters are typically wider
        else:
            return 40  # English characters
    
    def reset_flow_position(self):
        """Reset flow mode position to start of canvas"""
        self._current_x = 50
        self._current_y = self.canvas_height // 2
    
    def reset_mandala_position(self):
        """Reset mandala mode position"""
        self._mandala_angle = 0
        self._mandala_radius = 150
    
    def set_style(self, style: HandwritingStyle):
        """Set handwriting style"""
        self.style = style
    
    def export_as_png(self, svg_string: str, output_path: str):
        """Export SVG as PNG (requires cairosvg or similar library)"""
        try:
            import cairosvg
            cairosvg.svg2png(bytestring=svg_string.encode('utf-8'), write_to=output_path)
            return True
        except ImportError:
            print("cairosvg not installed. PNG export not available.")
            return False
        except Exception as e:
            print(f"Error exporting PNG: {e}")
            return False
    
    def export_as_svg(self, svg_string: str, output_path: str):
        """Export SVG string to file"""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(svg_string)
            return True
        except Exception as e:
            print(f"Error exporting SVG: {e}")
            return False


class MantraCanvas:
    """
    Manages the canvas for continuous handwriting visualization.
    Handles single, flow, and mandala modes.
    """
    
    def __init__(self, width: int = 800, height: int = 600):
        """
        Initialize mantra canvas.
        
        Args:
            width: Canvas width
            height: Canvas height
        """
        self.width = width
        self.height = height
        self.engine = HandwritingEngine(width, height)
        self.mode = VisualizationMode.SINGLE
        self.svg_history = []
        self.current_svg = ""
    
    def set_mode(self, mode: VisualizationMode):
        """Set visualization mode"""
        self.mode = mode
        if mode == VisualizationMode.FLOW:
            self.engine.reset_flow_position()
        elif mode == VisualizationMode.MANDALA:
            self.engine.reset_mandala_position()
    
    def add_mantra(self, text: str, language: str = 'english') -> str:
        """
        Add mantra to canvas and generate animation.
        
        Args:
            text: Mantra text
            language: Language of text
        
        Returns:
            SVG string with animation
        """
        svg = self.engine.generate_handwriting_svg(text, self.mode, language)
        self.current_svg = svg
        self.svg_history.append(svg)
        
        return svg
    
    def get_current_svg(self) -> str:
        """Get current SVG"""
        return self.current_svg
    
    def get_combined_svg(self) -> str:
        """Get combined SVG of all mantras in history"""
        # For flow and mandala modes, we want cumulative effect
        if self.mode == VisualizationMode.SINGLE:
            return self.current_svg
        
        # Combine all SVGs (simplified approach)
        # In production, would use proper SVG composition
        return self.current_svg
    
    def clear(self):
        """Clear canvas history"""
        self.svg_history = []
        self.current_svg = ""
        self.engine.reset_flow_position()
        self.engine.reset_mandala_position()
    
    def export_artwork(self, output_path: str, format: str = 'svg') -> bool:
        """
        Export current artwork.
        
        Args:
            output_path: Path to save file
            format: Export format ('svg' or 'png')
        
        Returns:
            True if successful, False otherwise
        """
        svg = self.get_combined_svg()
        
        if format == 'svg':
            return self.engine.export_as_svg(svg, output_path)
        elif format == 'png':
            return self.engine.export_as_png(svg, output_path)
        else:
            return False
