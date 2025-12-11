# Whisper Offline Installation

This document covers the installation of Open AI Whisper software and models locally on the server.

The default installation interfaces with HuggingFace servers when performing transcription or translations functions.

To optimize performance, the required packages and language models will be installed on our own servers.

## Summary

- Create a Python virtualenv and install faster-whisper and its conversion tools on an internet-connected machine. [PyPI+1](https://pypi.org/project/faster-whisper/?utm_source=chatgpt.com)
    
- Convert Hugging Face whisper models to CTranslate2/ct2 format with `ct2-transformers-converter`, or download pre-converted files if available. Copy the converted model directory to the offline server. [GitHub](https://github.com/SYSTRAN/faster-whisper?utm_source=chatgpt.com)
    
- On the server set the Hugging Face / Transformers offline environment variables so code does not try to reach the network, and place the model directory somewhere accessible. [Hugging Face+1](https://huggingface.co/docs/huggingface_hub/v0.23.0/en/package_reference/environment_variables?utm_source=chatgpt.com)
    
- Load the model from that local path with faster-whisper on CPU and run `transcribe` with `task="transcribe"` or `task="translate"`. Example code below.

## Packages

Install faster-whisper and partner packages.

```bash
pip install faster-whisper transformers[torch]>=4.23
pip install ctranslate2   # contains the ct2-transformers-converter CLI
```

Download the language models and pyTorch binaries. Remove any models from the script that you aren't going to use. For CPU-only, keep `tiny`, `small`, and `base` models. The other models generally require GPU hardware.

```bash
./deploy/prod/whisper_models_download.sh
```

Convert a Hugging Face model to the CTranslate2 format (this produces a local model directory you can ship to the offline server). Example converting `openai/whisper-small` into a CT2 model folder:

```bash
# example: convert to a CTranslate2 directory
ct2-transformers-converter \
  --model openai/whisper-small \
  --output_dir whisper-small-ct2 \
  --copy_files tokenizer.json preprocessor_config.json \
  --quantization float16
```

- `--copy_files tokenizer.json preprocessor_config.json` ensures tokenization info is available.
- `--quantization` options: `float16` for smaller size, `int8` or other quantized formats may be supported by conversion tools and can reduce memory/CPU cost. Test to see what gives acceptable speed/accuracy for your server. [GitHub](https://github.com/SYSTRAN/faster-whisper?utm_source=chatgpt.com)    

Verify the converted directory exists, and test transcription locally on the internet-connected machine if desired.

Transfer models to offline server.

```bash
tar -czf whisper-small-ct2.tgz whisper-small-ct2
scp whisper-small-ct2.tgz user@server:/opt/models/
# on server
cd /opt/models
tar -xzf whisper-small-ct2.tgz
```

On the offline server pick a stable path such as `/opt/models/whisper-small-ct2` or `/var/lib/models/whisper-small-ct2`. Make sure the service user has read permissions.

Configure the offline server so nothing tries to call the Hub. Set environment variables to force transformers / huggingface hub into offline mode, and prevent any hidden network calls from happening.

```bash
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1
export DO_NOT_TRACK=1
# optional, prevents transformers/huggingface from checking for telemetry or new files
export HF_HOME=/opt/huggingface_cache
```

- `HF_HUB_OFFLINE=1` tells the Hugging Face Hub to not make HTTP calls.    
- `TRANSFORMERS_OFFLINE=1` instructs Transformers to avoid remote downloads.  
    These exist so your server will not attempt to reach the Hub once models are local. However, some code paths may still raise an error if files are missing locally, so ensure all needed files are present in the model directory. [Hugging Face+1](https://huggingface.co/docs/huggingface_hub/v0.23.0/en/package_reference/environment_variables?utm_source=chatgpt.com)


Install runtime on the offline server.

```bash
pip install faster-whisper ctranslate2 sentencepiece
```

**Notes on CPU:** CTranslate2 is optimized for CPUs and supports quantized inference modes for lower RAM and faster CPU performance. You can pick `compute_type="int8"` or `compute_type="float16"` depending on conversion and CPU support. Test to find the best tradeoff. [PyPI+1](https://pypi.org/project/faster-whisper/?utm_source=chatgpt.com)


Below is a minimal example using faster-whisper loading the local ct2 model directory, running on CPU only. Save as `transcribe_local.py`.

```python
from faster_whisper import WhisperModel

# point this to the converted ct2 model dir you copied to the server
MODEL_PATH = "/opt/models/whisper-small-ct2"

# device "cpu" and compute_type tuned for CPU. Try "int8" or "float32" or "float16"
# compute_type must match what the converted model supports
model = WhisperModel(MODEL_PATH, device="cpu", compute_type="int8")

audio_path = "/path/to/audio.wav"

# task="transcribe" or task="translate"
segments, info = model.transcribe(audio_path, beam_size=5, language="en", task="transcribe")

print("Detected language:", info.language)
for segment in segments:
    # each segment has start, end, text
    print(f"[{segment.start:.2f} - {segment.end:.2f}] {segment.text}")
```

To run translation directly:

```python
segments, info = model.transcribe(audio_path, task="translate", language="en")
```

**Important**: Always pass the `MODEL_PATH` to WhisperModel. Do not pass a Hugging Face model name because that triggers hub resolution which might make network calls unless offline mode env vars are set.

### Keep it fully offline

- Use only local model paths when loading models, as above.
    
- Export `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` in the environment for the user/process. That prevents huggingface libs from checking the Hub. [Hugging Face+1](https://huggingface.co/docs/huggingface_hub/v0.23.0/en/package_reference/environment_variables?utm_source=chatgpt.com)
    
- If you use any code that calls `from_pretrained(...)` from Transformers, pass `local_files_only=True` and a local path. If using Hugging Face snapshot utilities, prefer `snapshot_download` beforehand on a machine with internet, then copy the snapshot to the offline machine. [Stack Overflow+1](https://stackoverflow.com/questions/75221387/python-how-to-run-a-huggingface-pipeline-offline-for-the-first-time?utm_source=chatgpt.com)

### Performance and model-size recommendations

- For CPU-only real world use pick `small` or `base`, not `large`. Large models on CPU are extremely slow and may not fit RAM.
    
- Use quantized conversions (`int8`, `float16`) to reduce memory and increase speed, but test accuracy vs speed. The ct2 converter supports quantization flags. [GitHub](https://github.com/SYSTRAN/faster-whisper?utm_source=chatgpt.com)
    
- For the fastest pure-CPU transcription, also consider `whisper.cpp` / ggml models, which are highly optimized for CPU and can be faster and much lighter. That is a different project and model format, but it is entirely offline and often best for CPU-only servers. If you want, I can show a whisper.cpp setup. [GitHub+1](https://github.com/ggml-org/whisper.cpp?utm_source=chatgpt.com)

### Troubleshooting checklist

- If loading the model triggers an HTTP request or error, ensure `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` are set for the process. Also verify the model folder contains `tokenizer.json`, `preprocessor_config.json`, and the ct2 model files. [Hugging Face+1](https://huggingface.co/docs/huggingface_hub/v0.23.0/en/package_reference/environment_variables?utm_source=chatgpt.com)
    
- If inference is too slow, try a smaller model, or re-run the converter with more aggressive quantization, or switch to whisper.cpp ggml models for CPU. [Codesphere+1](https://codesphere.com/articles/deploying-faster-whisper-on-cpu?utm_source=chatgpt.com)

### Security & Privacy

If you follow the above (local model paths, offline env vars), faster-whisper will not call out to OpenAI or Hugging Face during inference, so audio and transcriptions remain on your server. Still, double check any other libraries or telemetry you have in your stack, and set the HF offline env variables across the environment that runs your process. [Hugging Face](https://huggingface.co/docs/huggingface_hub/v0.23.0/en/package_reference/environment_variables?utm_source=chatgpt.com)

### Useful Reference Links

- faster-whisper project and usage notes. [GitHub](https://github.com/SYSTRAN/faster-whisper?utm_source=chatgpt.com)    
- faster-whisper / PyPI summary. [PyPI](https://pypi.org/project/faster-whisper/?utm_source=chatgpt.com)    
- ct2-transformers-converter usage example (conversion command above). [GitHub](https://github.com/SYSTRAN/faster-whisper?utm_source=chatgpt.com)    
- whisper.cpp / ggml projects for a faster pure CPU alternative. [GitHub+1](https://github.com/ggml-org/whisper.cpp?utm_source=chatgpt.com)    
- Hugging Face docs about offline environment variables and offline model use. [Hugging Face+1](https://huggingface.co/docs/huggingface_hub/v0.23.0/en/package_reference/environment_variables?utm_source=chatgpt.com)


