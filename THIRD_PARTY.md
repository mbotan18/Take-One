# Third-party parts

| Part | Licence | How it is used |
|---|---|---|
| [OpenAI Whisper base.en](https://github.com/openai/whisper) weights | MIT | Speech to text. The Windows and Mac downloads contain an int8 CTranslate2 conversion; source installs fetch [Systran's conversion](https://huggingface.co/Systran/faster-whisper-base.en) |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [CTranslate2](https://github.com/OpenNMT/CTranslate2) | MIT | Runs Whisper |
| [Silero VAD](https://github.com/snakers4/silero-vad) (inside faster-whisper) | MIT | Finds speech |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) | MIT | Runs Silero and the optional add-on |
| [tokenizers](https://github.com/huggingface/tokenizers) | Apache-2.0 | Whisper's text tokens |
| [NumPy](https://numpy.org) | BSD-3-Clause and others | Maths |
| [certifi](https://github.com/certifi/python-certifi) | MPL-2.0 | Trusted certificates for model downloads |
| [Starlette](https://starlette.dev), [Uvicorn](https://uvicorn.dev), h11, AnyIO, idna, click, colorama | BSD or MIT | Local web server |
| python-multipart, packaging, flatbuffers | Apache-2.0 | Support |
| protobuf (BSD-3-Clause), PyYAML (MIT), tqdm (MPL-2.0 and MIT), setuptools (MIT), typing_extensions (PSF-2.0) | as shown | Support |
| [Pyodide](https://pyodide.org) (Python and NumPy compiled to WebAssembly) | MPL-2.0, with Python under the PSF licence | Android app only: runs the same analysis code as the desktop, inside the app |
| [Transformers.js](https://github.com/huggingface/transformers.js) | Apache-2.0 | Android app only: runs Whisper |
| [ONNX Runtime Web](https://github.com/microsoft/onnxruntime) | MIT | Android app only: runs Whisper |
| Whisper base.en as int8 ONNX with word timings ([onnx-community/whisper-base.en_timestamped](https://huggingface.co/onnx-community/whisper-base.en_timestamped)) | MIT | Android app only: speech to text |
| [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) | Apache-2.0 | Face and eye tracking in the browser |
| [Instrument Serif](https://github.com/Instrument/instrument-serif), [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) | OFL-1.1 | Fonts |
| [Python](https://www.python.org), [PyInstaller](https://pyinstaller.org) bootloader | PSF, GPL-2.0 with an exception allowing any licence | Windows and Mac downloads only |
| [audEERING w2v2 emotion model](https://zenodo.org/records/6221127) | CC BY-NC-SA 4.0 | Not included. Downloaded from its authors only if you add it. Non-commercial use only |

Pitch tracking follows P. Boersma (1993), "Accurate short-term analysis of the fundamental frequency". No Praat code is used.
