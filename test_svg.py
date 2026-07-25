"""
Test SVG handwriting animation generation
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from animation.handwriting_engine import HandwritingEngine, VisualizationMode

print("Testing SVG generation...")

engine = HandwritingEngine(canvas_width=800, canvas_height=400)

# Test single mode
print("\n1. Testing Single Mode (English)...")
svg = engine.generate_handwriting_svg("Radha", VisualizationMode.SINGLE, "english")
print(f"SVG length: {len(svg)} characters")
print(f"Contains background: {'fill' in svg}")
print(f"Contains stroke: {'stroke' in svg}")

# Save to file for inspection
with open("test_single_radha.svg", "w") as f:
    f.write(svg)
print("Saved to test_single_radha.svg")

# Test flow mode
print("\n2. Testing Flow Mode (English)...")
svg = engine.generate_handwriting_svg("Radha", VisualizationMode.FLOW, "english")
with open("test_flow_radha.svg", "w") as f:
    f.write(svg)
print("Saved to test_flow_radha.svg")

# Test mandala mode
print("\n3. Testing Mandala Mode (English)...")
svg = engine.generate_handwriting_svg("Radha", VisualizationMode.MANDALA, "english")
with open("test_mandala_radha.svg", "w") as f:
    f.write(svg)
print("Saved to test_mandala_radha.svg")

print("\n✓ SVG generation tests complete!")
print("Open the .svg files in a browser to verify rendering.")
