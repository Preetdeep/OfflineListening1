# Offline Meeting Transcription: Comparison Matrix

Below is a comparison of the 4 fully offline workflows tested on the Mac M4.

| Feature / Pipeline | `mlx-whisper` + Pyannote | `faster-whisper` | `whisper.cpp` (Metal) | `whisperX` |
|---------------------|---------------------------|-------------------|-----------------------|-------------|
| **Compute Device** | Apple Neural Engine / GPU | CPU (Accelerate) | GPU (Metal) | CPU (Fallback) |
| **Transcription Speed** | Extremely Fast (~5s) | Fast (~16s) | Very Fast | Slow (~35s) |
| **Diarization** | Yes (via Pyannote, ~16s) | No | No | Broken on Mac M4 |
| **Hindi Code-Switching**| Excellent | Very Good | Good | N/A (Failed) |
| **Setup Complexity**| Medium (HF Token req.) | Low (pip install) | Medium (Build step) | High (Dep. Hell) |
| **Offline Reliability**| 100% after download | 100% after download| 100% after download | 100% if working |
| **Apple Silicon Opt.** | **Native MLX (Best)** | Uses Accelerate | Native Metal | None / CPU |

### Notes:
- **`mlx-whisper`**: By far the best use of the Mac M4 hardware. It leverages the Apple Neural Engine natively, resulting in lighting fast transcription. Diarization with `pyannote` adds time but provides speaker labels.
- **`faster-whisper`**: Very easy to set up (`pip install faster-whisper`). However, its core engine `CTranslate2` lacks native Apple Neural Engine support, forcing it to run on CPU with Accelerate. Still surprisingly fast and highly accurate.
- **`whisper.cpp`**: Great for pure transcription and highly optimized for Metal. However, lacking an out-of-the-box diarization pipeline makes it less suited for generating complex Minutes of Meeting where speaker identity matters.
- **`whisperX`**: Extremely brittle on macOS. It suffers from unpickling errors with PyTorch 2.6, lack of MPS support in `CTranslate2`, and missing ffmpeg environment variables. Not recommended for local Mac deployments.
