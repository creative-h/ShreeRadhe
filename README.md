# 🔥 Radha Chanting and Meditation Counter

A comprehensive voice-guided meditation application with handwritten mantra art, digital mala, and Indian classical music accompaniment.

## Features

### ✅ Phase 1: Voice Chanting Detection
- **Speech Recognition Engine**: Supports English and Hindi pronunciation
- **Chant Validator**: Fuzzy matching for mantra recognition
- **Anti-Duplicate Protection**: Debounce and confidence threshold filtering
- **Mock Mode**: For testing without microphone

### ✅ Phase 2: Chant-Triggered Handwriting Animation
- **SVG Stroke Animation**: Smooth Bézier curve path reveal
- **Multiple Modes**: Single, Flow, and Mandala visualization
- **Bilingual Support**: English and Devanagari scripts
- **Natural Handwriting Feel**: Variable stroke paths with randomness

### ✅ Phase 3: Counters System
- **Session Reps**: Current session chant count
- **Daily Count**: Today's total chants
- **Mala Progress**: 108-bead mala tracking
- **Lifetime Chants**: Total chants across all sessions

### ✅ Phase 4: Streak System
- **Daily Streak**: Consecutive days with goal completion
- **Best Streak**: Longest streak record
- **Smart Logic**: Streak only increases on daily goal completion
- **Persistent Storage**: SQLite database for all data

### ✅ Phase 5: Raag/Taal/Lehra Audio
- **Raag Support**: Yaman, Bharavi, Bhairav, Darbari, and more
- **Taal Patterns**: Teen Taal, Ek Taal, Jhap Taal, Rupak, Dadra, Keherwa
- **Laya Control**: Vilambit (slow), Madhya (medium), Drut (fast)
- **Synthesized Audio**: Tanpura drone, Lehra patterns, Tabla rhythms
- **Independent Volume Controls**: Master, Tanpura, Lehra, Tabla, Bell

### ✅ Phase 6: Visualization Modes
- **Single Mode**: Same word rewritten each chant
- **Flow Mode**: Continuous text flow across canvas
- **Mandala Mode**: Circular/spiral pattern formation

### ✅ Phase 7: Session Management
- **Session Tracking**: Duration, chant count, mala progress
- **Session Summary**: Complete statistics on session end
- **Artwork Export**: Save mantra artwork as SVG or PNG

## Architecture

### Modular Design
```
radha_chanting_app/
├── core/                    # Core business logic
│   ├── event_bus.py        # Decoupled event system
│   ├── storage.py          # SQLite persistence
│   ├── speech_recognition_engine.py  # Voice recognition
│   ├── chant_validator.py  # Fuzzy matching validation
│   ├── counter_manager.py  # All counter logic
│   ├── streak_manager.py   # Daily streak tracking
│   └── session_manager.py # Session lifecycle
├── animation/              # Handwriting animation
│   └── handwriting_engine.py  # SVG path generation
├── audio/                  # Meditation audio
│   └── meditation_audio_engine.py  # Raag/Taal synthesis
├── ui/                     # User interface
│   └── gradio_interface.py # Gradio web UI
├── data/                   # Database storage
├── main.py                # Application entry point
└── requirements.txt        # Python dependencies
```

### Event-Driven Architecture
The application uses a central event bus for decoupled communication:

```
CHANT_VALIDATED
    ↓
Event Bus
    ├── Counter Manager → Increment counters
    ├── Handwriting Engine → Generate animation
    ├── Mala Visualizer → Update bead progress
    ├── Streak Manager → Check goal completion
    └── Audio Engine → Play bell on mala completion
```

## Installation

### Prerequisites
- Python 3.8 or higher
- Microphone (for voice recognition)
- Audio output device

### Setup

1. **Clone or navigate to the project directory**
   ```bash
   cd radha_chanting_app
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install PyAudio (required for microphone)**
   
   **Windows:**
   ```bash
   pip install pyaudio
   ```
   
   **macOS:**
   ```bash
   brew install portaudio
   pip install pyaudio
   ```
   
   **Linux:**
   ```bash
   sudo apt-get install python3-pyaudio
   pip install pyaudio
   ```

## Usage

### Gradio UI (Recommended)

Launch the web interface:

```bash
python main.py
```

Or with mock speech recognition (for testing without microphone):

```bash
python main.py --mock
```

The UI will launch and provide a shareable link for remote access.

### Headless Mode

Run without UI (for programmatic use):

```bash
python main.py --ui none
```

### Python API

```python
from main import RadhaChantingApp
from animation.handwriting_engine import VisualizationMode

# Initialize app
app = RadhaChantingApp(use_mock_speech=False)

# Start session
app.start_session(
    mantra="Radha",
    visualization_mode=VisualizationMode.SINGLE
)

# ... chanting happens ...

# Stop session
summary = app.stop_session()

# Shutdown
app.shutdown()
```

## Configuration

### Mantra Variants

The chant validator supports multiple pronunciations:

- **Radha**: radha, radhe, राधा, राधे
- **Krishna**: krishna, krishn, कृष्ण, कृष्णा
- **Ram**: ram, rama, राम, रामा
- **Shiv**: shiv, shiva, शिव, शिवा
- **Om**: om, aum, ॐ, ओम

Add custom variants in `core/chant_validator.py`.

### Raag Configuration

Supported Raags:
- Yaman, Bharavi, Bhairav, Darbari
- Bimpalasi, Khamaj, Desh, Pilu

### Taal Patterns

- Taan Taal (16 beats)
- Ek Taal (12 beats)
- Jhap Taal (10 beats)
- Rupak (7 beats)
- Dadra (6 beats)
- Keherwa (8 beats)

## Data Persistence

All data is stored in SQLite database (`data/chanting_app.db`):

- User settings (daily goal, preferred mantra, Raag, etc.)
- Daily records (chant count, malas completed)
- Streak data (current streak, best streak)
- Session history (timestamp, chant count, duration)
- Lifetime totals (total malas, lifetime chants)

## Colab Compatibility

The application is designed for Google Colab:

1. Upload all files to Colab
2. Install dependencies: `!pip install -r requirements.txt`
3. Run with mock mode: `!python main.py --mock`
4. Use the Gradio interface for microphone input

**Note**: Real-time microphone in Colab may require custom Gradio components or browser-side JavaScript.

## Troubleshooting

### Microphone Not Working
- Ensure PyAudio is installed correctly
- Check microphone permissions
- Try mock mode: `python main.py --mock`

### Audio Not Playing
- Check sounddevice installation
- Verify audio output device
- Adjust volume settings in code

### Import Errors
- Ensure all dependencies are installed
- Check Python version (3.8+ required)
- Verify project structure is intact

## Development

### Adding New Mantras

Edit `core/chant_validator.py`:

```python
self.mantra_variants['ganesh'] = [
    MantraVariant('ganesh', 'english', 1.0),
    MantraVariant('ganesha', 'english', 0.95),
    MantraVariant('गणेश', 'hindi', 1.0),
]
```

### Adding New Raags

Edit `audio/meditation_audio_engine.py`:

```python
RAAG_SCALES[Raag.NEW_RAAG] = [0, 2, 4, 5, 7, 9, 11, 12]
```

### Custom Visualization Modes

Extend `VisualizationMode` enum in `animation/handwriting_engine.py`.

## Performance Notes

- **Speech Recognition**: Uses Google Speech Recognition API (requires internet)
- **Audio Synthesis**: Real-time synthesis using NumPy
- **Animation**: SVG generation is lightweight and fast
- **Database**: SQLite is efficient for this use case

## Future Enhancements

- [ ] Real font outline data for authentic handwriting stroke order
- [ ] Sample-based audio for higher quality sounds
- [ ] WebRTC for browser-based speech recognition
- [ ] React/Next.js frontend migration
- [ ] Mobile app support
- [ ] Cloud sync for cross-device progress
- [ ] Social features for group chanting

## License

This project is created for meditation and spiritual practice.

## Credits

Built with:
- SpeechRecognition for voice-to-text
- Gradio for web interface
- NumPy for audio synthesis
- SVGWrite for vector graphics
- SQLite for data persistence

---

**🙏 Om Shanti 🙏**
