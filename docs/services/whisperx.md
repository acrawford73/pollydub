# WhisperX

WhisperX provides the word timing alignments after Faster-Whisper based transcriptions and translations from audio.

WhisperX also provides diarization (speaker identification), but this is not integrated yet.

## Install

```bash
pip -m install whisperx
```

Unfortunately, WhisperX requires torch==2.8.0, and will uninstall the following CPU-only Torch packages and install the GPU-based versions. At this time, a CPU-only installer for WhisperX is not available (as of July 2026). There is no workaround to keep the CPU-only Torch packages. The system will still work with these additional packages installed but it is just a waste of unecessary resources.

- Uninstalls:

torch==2.12.1+cpu
torchaudio==2.11.0+cpu
torchcodec==0.14.0+cpu

- Installs:

torch==2.8.0
torch-audiomentations==0.12.0
torch_pitch_shift==1.2.5
torchaudio==2.8.0
torchcodec==0.7.0
torchmetrics==1.9.0
torchvision==0.23.0

It will also install Nvidia GPU packages, but they will not be used because the platform only uses CPU devices.

nvidia-cublas-cu12==12.8.4.1
nvidia-cuda-cupti-cu12==12.8.90
nvidia-cuda-nvrtc-cu12==12.8.93
nvidia-cuda-runtime-cu12==12.8.90
nvidia-cudnn-cu12==9.10.2.21
nvidia-cufft-cu12==11.3.3.83
nvidia-cufile-cu12==1.13.1.3
nvidia-curand-cu12==10.3.9.90
nvidia-cusolver-cu12==11.7.3.90
nvidia-cusparse-cu12==12.5.8.93
nvidia-cusparselt-cu12==0.7.1
nvidia-nccl-cu12==2.27.3
nvidia-nvjitlink-cu12==12.8.93
nvidia-nvtx-cu12==12.8.90

## Telemetry

Disable telemetry for WhisperX and pyanote.audio with these environment settings.

```bash
export OTEL_SDK_DISABLED=true
export OTEL_TRACES_EXPORTER=none
export OTEL_METRICS_EXPORTER=none
export OTEL_LOGS_EXPORTER=none
export PYANNOTE_METRICS_ENABLED=0
```

For whisper_local.py and whisperx_local.py files, also disable telemetry.

```python
from pyannote.audio.telemetry import set_telemetry_metrics
set_telemetry_metrics(False, save_choice_as_default=True)
```