# ╔══════════════════════════════════════════════╗
# ║         J.A.R.V.I.S  —  Just A Rather Very Intelligent System ║
# ║              Voice-Activated Personal AI Assistant           ║
# ╚══════════════════════════════════════════════╝

J.A.R.V.I.S is a futuristic, voice-controlled personal AI assistant for Windows, powered by the Google Gemini API. It features a cinematic, web-based 3D HUD interface, offline console keyboard fallback, automated room/microphone calibration, and native system integration to control apps, folders, volume, brightness, screenshots, and power states and hand gestures control also.

---

## 🚀 Key Features

*   🎤 **Voice & Clap Activation**: Wake-word-free voice triggering (always listening for commands), double-clap detection to activate, or classic voice activation ("Hey Jarvis"). A ~0.3s pre-roll buffer keeps the first syllable, recognition is accent-aware (`JARVIS_LANGUAGE`, default `en-IN`), and replies use a cached Windows SAPI voice for fast TTS.
*   🧠 **Gemini AI Brain**: Dynamic conversation powered by Google Gemini (`gemini-2.5-flash` with automatic fallback models). Remembers recent context for seamless follow-up interactions.
*   🌐 **Cinematic 3D HUD**: Web-based interface built with **React, Vite, Framer Motion, and Three.js / React Three Fiber** on `http://localhost:5050`. Displays real-time Jarvis states (idle, listening, thinking, speaking), command logging, and hardware usage metrics.
*   💻 **Windows System Operations**:
    *   **App Launcher & Terminate**: Start or close processes (Chrome, VS Code, Notepad, Calculator, Task Manager, etc.).
    *   **Folder Navigator**: Quick access to default folders (Desktop, Downloads, Documents, Projects), plus fuzzy-finding named files/folders — *"open the ERP folder on the desktop"* works even with a slightly-off name.
    *   **Volume & Brightness Controls**: Precise master volume adjustment (via `pycaw`) and screen brightness tuning (via `screen-brightness-control`).
    *   **Screenshots**: Captures your screen and saves it straight to the Desktop.
    *   **Live System Diagnostics**: Audio reports of current CPU, RAM, GPU utilization, and Battery status.
    *   **PC Power Management**: Locked screen, sleep mode, and confirmation-guarded system shutdowns or restarts (which can be cancelled mid-countdown).
*   🖐️ **AI Hand Gesture Control System**: webcam-based input module using OpenCV and MediaPipe for virtual mouse control, scrolling, muting, and Spotify controls.
*   📧 **Google Integration**: *"Do I have any emails?"* reads your unread Gmail aloud (read-only IMAP). *"Open Google Sheets"*, *"open my resume in Drive"*, *"open maps"* jump straight to Gmail, Docs, Sheets, Slides, Drive, Calendar, Meet, Maps, Photos, Keep, Classroom, Forms or Contacts.
*   🎵 **Spotify Controller**: *"Play Believer by Imagine Dragons"* finds the song and auto-plays the top result in the desktop app. Also handles media keys (play/pause/next) and themed playlists (chill, focus, workout, sleep).
*   ⌨️ **Console Fallback**: No mic? No problem. Simply press `ENTER` in the terminal and type commands directly.

---

## 🖥️ Screenshots

Below is an overview of the cinematic HUD dashboard:

```
+-------------------------------------------------------------+
| J.A.R.V.I.S               TIME: 19:45  DATE: FRI, 12 JUN    |
+-------------------------+-----------------------------------+
|  [Vitals Gauge]         |                                   |
|   CPU: 23%  [=======]   |            [Reactor 3D Core]      |
|   RAM: 56%  [====   ]   |                                   |
|   GPU: 41%  [=====  ]   |                 / \               |
|                         |                | * |              |
|  [Theme Selector]       |                 \ /               |
|   Cyan Stark Stealth    |                                   |
|                         |                                   |
|  [Console Output Logs]  |  [Terminal Commands Input]        |
|   CMD: open notepad     |   > Ask me anything...            |
|   RSP: Opening Notepad. |                                   |
+-------------------------+-----------------------------------+
| J.A.R.V.I.S v3.5 — POWERED BY REACT & THREE.JS              |
+-------------------------------------------------------------+
```

*(Place your screenshots and UI demonstration recordings here)*

---

## 🛠️ System Architecture

The project is structured around a decoupled local communication model. The React client polls the Python API server for state updates and triggers OS commands dynamically.

```mermaid
graph TD
    subgraph Frontend ["Frontend (React / WebGL)"]
        HUD["React UI / HTML HUD"] --> Context["HudContext - State Store"]
        Context --> APIClient["api.js - Service Client"]
    end

    subgraph Backend ["Backend (Python Package)"]
        Wrapper["jarvis.py - Startup Wrapper"] --> Main["backend/main.py - Orchestrator"]
        Main --> AudioEngine["backend/voice/audio_engine.py - VAD/TTS"]
        Main --> UIServer["backend/api/ui_server.py - HTTPServer"]
        
        AudioEngine --> Commands["backend/assistant/commands.py - Handler"]
        UIServer --> Commands
        
        Commands --> SystemOps["backend/system/system_ops.py - OS Control"]
        Commands --> Brain["backend/assistant/brain.py - Gemini Client"]
        Main --> Gesture["backend/system/gesture_engine.py - MediaPipe"]
    end

    %% Communication Connections
    APIClient -- "Polling /state & /stats" --> UIServer
    APIClient -- "Submit /command?text=" --> UIServer
    Brain --> Gemini["Google Gemini API"]
    SystemOps --> OS["Windows Desktop / Shell"]
    Gesture --> OS
```

For a detailed breakdown of modules, threading logic, and network flows, see [architecture.md](docs/architecture.md).

---
good
## 🧩 Recent Architecture Enhancements

Recent work hardened the vision stack and laid the groundwork for a plugin-based command system. All changes are backward compatible — existing gesture, voice, and command behaviour is preserved.

### 🎞️ Modular Frame Processing Pipeline (VisionManager)
Every captured camera frame now flows through a composable, two-tier pipeline before it reaches any consumer (`backend/vision/frame_pipeline.py`):

*   **Global stage** — runs **once per frame**: frame validation → timestamping → metadata generation, with optional noise reduction. Pixel-preserving by default, so gesture tracking receives byte-for-byte identical frames.
*   **Per-subscriber stage** — assembled from each subscriber's config: FPS limiting → resolution scaling → color conversion → horizontal flip. The FPS gate runs **first**, so frames that get dropped cost zero transform work.
*   **Extensible by design** — new stages are added as `FrameProcessor` subclasses; no existing code is modified (Open/Closed principle). Frame metadata (id, timestamps, resolution) is exposed via `get_latest_metadata()`.

### 🔌 Plugin Architecture Foundation
A generic, class-based plugin framework now lives in `backend/plugins/` (framework only — no commands migrated yet, so the live dispatcher is untouched):

*   **`Plugin` interface** — declares metadata, supported commands, lifecycle hooks (`on_load`/`on_enable`/`on_disable`/`on_unload`), and an independent `execute()`.
*   **`PluginRegistry`** — enforces exclusive plugin-name and intent ownership.
*   **`PluginManager`** — handles discovery → load → enable/disable/unload plus priority-ordered dispatch.
*   **Auto-discovery** — plugins are found by scanning subpackages; a misbehaving plugin is quarantined in an `ERROR` state instead of crashing the app.

### 🛡️ Command Routing Hardening
Several intent-matching bugs were fixed in `backend/assistant/`:

*   **Whole-word matching** for `ip` / `date` / `time` — "swipe the chrome" no longer triggers an IP lookup, and "update…" no longer reads as a date query.
*   **Folder commands require an open-intent verb** — "minimise the desktop" no longer wrongly opens the Desktop folder.
*   **Cleaner search-query extraction** — leftover connectives ("and", "about") and stray whitespace are stripped, so *"google and search about chat gpt"* searches for `chat gpt`.
*   Fixed a *"Closing the tab tab"* grammar glitch when closing browser tabs.

---

## 📁 Project Folder Structure

The project code is organized as follows:

```
jarvis-ai/
├── jarvis.py                  # Root entry point wrapper (runs backend/main.py)
├── jarvis_hud.html            # Standalone static HUD fallback
├── jarvis_ui.html             # Legacy HUD fallback
├── .env                       # API Configuration variables
│
├── backend/                   # Python Backend Package
│   ├── __init__.py            # Main backend export definition
│   ├── main.py                # Main orchestrator loop
│   ├── core/                  # Core constants & configuration
│   │   ├── __init__.py
│   │   └── config.py          # App paths, playlist URLs, parameters
│   ├── assistant/             # AI Brain & Command Routers
│   │   ├── brain.py           # Gemini API interface and history
│   │   ├── commands.py        # System trigger matching
│   │   ├── intent_classifier.py # Intent routing (+ Google service map)
│   │   └── plugins/           # browser, google, media, spotify, system, vision
│   ├── vision/                # Camera pipeline, hand tracking, virtual mouse/keyboard
│   ├── websocket/             # Live HUD socket events
│   ├── plugins/               # Generic plugin framework (registry, manager)
│   ├── voice/                 # Sound and speech components
│   │   ├── __init__.py
│   │   └── audio_engine.py    # VAD listener and TTS voice engines
│   ├── system/                # OS APIs & CV triggers
│   │   ├── __init__.py
│   │   ├── system_ops.py      # Volume, brightness, battery metrics
│   │   └── gesture_engine.py  # OpenCV & MediaPipe camera tracking
│   ├── api/                   # HTTP Local Web Bridge
│   │   ├── __init__.py
│   │   └── ui_server.py       # API endpoints and static assets hosting
│   └── utils/                 # Utility scripts
│       ├── __init__.py
│       └── dotenv.py          # Environment key loader helper
│
├── frontend/                  # React Frontend Project
│   ├── index.html             # HTML shell
│   ├── vite.config.js         # Bundler settings
│   ├── package.json           # npm manifest
│   └── src/
│       ├── main.jsx           # Mount entry point
│       ├── App.jsx            # Application provider shell
│       ├── pages/             # Layout views (Dashboard.jsx)
│       ├── components/        # Presentational blocks (Reactor3D, GlowCard)
│       ├── widgets/           # Dashboard control cards (Console, Vitals)
│       ├── services/          # Fetch API clients (api.js)
│       ├── hooks/             # Shared hooks (useHud.js)
│       ├── store/             # Global state stores (HudContext.jsx)
│       ├── animations/        # framer-motion parameter configs
│       ├── shaders/           # WebGL GLSL shader configurations
│       └── styles/            # CSS theme variables (index.css)
│
└── docs/                      # Technical Documentation
    ├── architecture.md        # Deep architectural specifications
    ├── roadmap.md             # Development goals and features
    └── changelog.md           # Version histories and changes
```

---

## 📋 Prerequisites & Installation Guide

### 1. Python Environment Setup
Install the necessary system dependencies. For full functionality, the following packages are required:

```bash
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

> [!NOTE]  
> If you experience errors installing `PyAudio` on Windows, download the appropriate precompiled wheel for your Python version from official sources or run:
> ```bash
> pip install pipwin
> pipwin install pyaudio
> ```

### 2. Configure Gemini API Key
Jarvis needs a Gemini API key to power its conversational responses.
1. Get a free API Key from [Google AI Studio](https://aistudio.google.com/).
2. Create a file named `.env` in the root folder of this project:
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   ```

### 2b. Gmail Readout (Optional)
To let Jarvis read unread mail, add a Gmail [app password](https://myaccount.google.com/apppasswords) (needs 2-step verification) to `.env`:
```env
GMAIL_ADDRESS=you@gmail.com
GMAIL_APP_PASSWORD=abcd efgh ijkl mnop
```
Without these, email questions just open your inbox in the browser.

### 3. Build the Frontend HUD (Optional but Recommended)
The project comes with a gorgeous, high-fidelity Three.js HUD dashboard in the `frontend` folder.
To compile it:
1. Make sure you have [Node.js](https://nodejs.org/) installed.
2. Open a terminal in the `frontend` folder and run:
   ```bash
   npm install
   npm run build
   ```
*If not compiled, the server will automatically serve a fallback static HUD page (`jarvis_hud.html`) so the system remains operational.*

---

## 🚀 Running Jarvis

1. Open a terminal in the root directory of the project and run it with the project's venv (Python 3.12):
   ```powershell
   .venv\Scripts\python.exe jarvis.py
   ```
   Or double-click `Start_Jarvis.bat`.
2. The UI server will boot on `http://localhost:5050` and automatically launch the HUD in your default web browser.
3. Jarvis will calibrate your room's ambient noise levels for 1.5 seconds. Once finished, you will hear a confirmation message: *"Jarvis online. Good to see you, Boss."*

### Ways to Interact
*   **Speak Directly**: If `ALWAYS_LISTEN` is active, say commands like *"open YouTube"* or *"what is the time"*.
*   **Double-Clap**: Clap twice within 1.2 seconds to manually wake Jarvis up.
*   **Press Enter**: Press `ENTER` in the command window to pause recording and type commands directly.

---

## 🧪 Tests

```powershell
.venv\Scripts\python.exe -m unittest discover -p "test_*.py"
.venv\Scripts\python.exe -m backend.assistant.plugins.google    # Gmail summary self-check
.venv\Scripts\python.exe -m backend.assistant.plugins.spotify   # song query self-check
```

---

## 🩺 Troubleshooting

### `ImportError: DLL load failed ... An Application Control policy has blocked this file`
On **Windows 11 with Smart App Control enforced**, MediaPipe fails to import because it eagerly pulls in **matplotlib**, whose unsigned native DLLs (`_image`, `ft2font`, `_path`) get blocked at load. Jarvis never uses matplotlib's plotting, so `backend/vision/hand_tracking.py` registers a lightweight matplotlib stub in `sys.modules` **before** importing MediaPipe — letting it load without the blocked DLLs while keeping Smart App Control on. (Numpy and OpenCV are unaffected; only matplotlib is blocked.) The alternative is to disable Smart App Control in *Windows Security → App & browser control*, but that is **irreversible** without a Windows reset.

### Run with the project's virtual environment
Launch Jarvis with the venv interpreter so the intended Python (3.12) and its dependencies are used:
```powershell
.venv\Scripts\python.exe jarvis.py
```

---

## ⚙️ Customization

Most settings are read from `.env` by `backend/config/settings.py`:

| Variable | Default | Purpose |
|---|---|---|
| `JARVIS_YOUR_NAME` | `Boss` | How Jarvis addresses you |
| `JARVIS_YOUR_CITY` | `Hyderabad` | City for weather queries |
| `JARVIS_LANGUAGE` | `en-IN` | Speech recognition language/accent |
| `JARVIS_GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model |
| `JARVIS_ALWAYS_LISTEN` | `True` | Listen without a wake word |
| `JARVIS_WAKE_WORD` | `jarvis` | Wake word when not always listening |
| `JARVIS_GESTURES_ENABLED_ON_BOOT` | `False` | Start gesture control at boot |
| `JARVIS_CAMERA_INDEX` | `0` | Webcam for gestures |
| `JARVIS_OLLAMA_URL` / `JARVIS_OLLAMA_MODEL` | `http://localhost:11434` / `llama3` | Local LLM fallback |

App paths, folders and playlists live in `backend/core/config.py`:

*   `APPS`: Dictionary mapping spoken app names to executable commands.
*   `FOLDERS`: Paths pointing to your localized system directories.
*   `SPOTIFY_PLAYLISTS`: Connect your favorite Spotify playlist links for direct access.

---

## 🗺️ Project Roadmap

Our short-term and medium-term plans include:
- Integrating dynamic React subrouting to support detail panels.
- Incorporating local offline LLMs (via Ollama) as fallbacks when disconnected.
- Transitioning to offline wake-word engines (like Porcupine) to reduce background CPU cycles.
- Enhancing integration with Spotify APIs for in-client track queuing.

Check out the full [roadmap.md](docs/roadmap.md) and [changelog.md](docs/changelog.md) for more details.
