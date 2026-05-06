# Whisper Offline Installation

This document covers the local installation of `faster-whisper`, which is based on Open AI Whisper.

The default installation interfaces with HuggingFace servers when performing transcription or translations functions.

To optimize performance, the required packages and language models will be installed locally on our own servers, so that no API calls are made to HuggingFace.

The intention is to utilize Whisper models with only the CPU, not GPU.

## Summary

1. Create a Python virtualenv and install faster-whisper and its conversion tools on an internet-connected machine. [PyPI+1](https://pypi.org/project/faster-whisper/?utm_source=chatgpt.com)
    
2. Convert Hugging Face whisper models to CTranslate2/ct2 format with `ct2-transformers-converter`, or download pre-converted files if available. Copy the converted model directory to the offline server. [GitHub](https://github.com/SYSTRAN/faster-whisper?utm_source=chatgpt.com)

3. Verify the ct2 formatted models.

4. On the server set the Hugging Face / Transformers offline environment variables so code does not try to reach the network, and place the model directory somewhere accessible. [Hugging Face+1](https://huggingface.co/docs/huggingface_hub/v0.23.0/en/package_reference/environment_variables?utm_source=chatgpt.com)

5. Load the model from that local path with faster-whisper on CPU and run `transcribe` with `task="transcribe"` or `task="translate"`. Example code shown below.

## Packages

Install `git` and `gitlfs`. `gitlfs` allows download of the model binaries from Gitgub.

```bash
sudo apt install git git-lfs
```

In the project folder, install Torch as CPU only, without CUDA packages. This must be done before installing Whisper packages. Remove Torch if installed already. Verify that the correct pairs of `torch` and `torchaudio` packages are installed.

[Torch and TorchAudio - Installing pre-built binaries](https://docs.pytorch.org/audio/stable/installation.html)

```bash
pip uninstall -y torch torchaudio torchcodec
pip install --pre torch torchaudio torchcodec --index-url https://download.pytorch.org/whl/cpu
```

Install faster-whisper and relevant packages. Use the `~/pollydub/requirements.txt` file. Check with the developer for the correct project requirements file.

```bash
pip install -r requirements.txt
```

## Whisper Models

Create the models directory. Make sure the service user has read permissions.

```bash
mkdir -p ~/models/whisper
```

Navigate to the models directory above. Clone the Open AI Whisper Git repositories that are relevant to the project use cases. For example: Tiny, Base, and Small are suitable for CPU uses. Medium, Large, Turbo are for GPUs. Try Medium to see how it performs with your CPU hardware. The processing time may be acceptable with the additional accuracy.

```bash
cd ~/models

git clone https://huggingface.co/openai/whisper-base
git clone https://huggingface.co/openai/whisper-base.en

git clone https://huggingface.co/openai/whisper-small
git clone https://huggingface.co/openai/whisper-small.en
```

## Model Conversions

Convert each model to the CTranslate2 format.

Run these commands inside the virtual environment!!!

```bash
ct2-transformers-converter --model ~/models/whisper/whisper-base --output_dir ~/models/whisper/whisper-base-ct2 --copy_files tokenizer.json preprocessor_config.json --quantization int8

ct2-transformers-converter --model ~/models/whisper/whisper-base.en --output_dir ~/models/whisper/whisper-base.en-ct2 --copy_files tokenizer.json preprocessor_config.json --quantization int8

ct2-transformers-converter --model ~/models/whisper/whisper-small --output_dir ~/models/whisper/whisper-small-ct2 --copy_files tokenizer.json preprocessor_config.json --quantization int8

ct2-transformers-converter --model ~/models/whisper/whisper-small.en --output_dir ~/models/whisper/whisper-small.en-ct2 --copy_files tokenizer.json preprocessor_config.json --quantization int8
```

For int8_float32 example:

```bash
ct2-transformers-converter --model ~/models/whisper/whisper-base --output_dir ~/models/whisper/whisper-base-ct2-int8f32 --copy_files tokenizer.json preprocessor_config.json --quantization int8_float32
```


- `--copy_files tokenizer.json preprocessor_config.json` ensures tokenization info is available.
- `--quantization` options: `float16` for smaller size, `int8` or other quantized formats may be supported by conversion tools and can reduce memory/CPU cost. Test to see what gives acceptable speed/accuracy for your server. [GitHub](https://github.com/SYSTRAN/faster-whisper?utm_source=chatgpt.com)    

**Notes on CPU:** CTranslate2 is optimized for CPUs and supports quantized inference modes for lower RAM and faster CPU performance. You can pick `compute_type="int8"` or `compute_type="float16"` depending on conversion and CPU support. Test to find the best tradeoff. [PyPI+1](https://pypi.org/project/faster-whisper/?utm_source=chatgpt.com)

## Verify Model Conversions

Verify the converted directories exist, run `ls -lh`. Output:

```bash
drwxrwxr-x 3 ubuntu ubuntu 4.0K Dec 16 20:13 whisper-base
drwxrwxr-x 2 ubuntu ubuntu 4.0K Dec 16 20:27 whisper-base-ct2
drwxrwxr-x 3 ubuntu ubuntu 4.0K Dec 16 20:15 whisper-base.en
drwxrwxr-x 2 ubuntu ubuntu 4.0K Dec 16 20:16 whisper-base.en-ct2
drwxrwxr-x 3 ubuntu ubuntu 4.0K Dec 16 20:22 whisper-small
drwxrwxr-x 2 ubuntu ubuntu 4.0K Dec 16 20:22 whisper-small-ct2
drwxrwxr-x 3 ubuntu ubuntu 4.0K Dec 16 20:21 whisper-small.en
drwxrwxr-x 2 ubuntu ubuntu 4.0K Dec 16 20:22 whisper-small.en-ct2
drwxrwxr-x 3 ubuntu ubuntu 4.0K Dec 16 21:38 whisper-tiny
drwxrwxr-x 2 ubuntu ubuntu 4.0K Dec 16 21:38 whisper-tiny-ct2
drwxrwxr-x 3 ubuntu ubuntu 4.0K Dec 16 21:38 whisper-tiny.en
drwxrwxr-x 2 ubuntu ubuntu 4.0K Dec 16 21:39 whisper-tiny.en-ct2
```

Check the contents of the directories: `ls -lh whisper-base-ct2`. Output:

```bash
-rw-rw-r-- 1 ubuntu ubuntu 2.3K Dec 16 20:14 config.json
-rw-rw-r-- 1 ubuntu ubuntu  73M Dec 16 20:14 model.bin
-rw-rw-r-- 1 ubuntu ubuntu 181K Dec 16 20:14 preprocessor_config.json
-rw-rw-r-- 1 ubuntu ubuntu 2.4M Dec 16 20:14 tokenizer.json
-rw-rw-r-- 1 ubuntu ubuntu 1.1M Dec 16 20:14 vocabulary.json
```

## Translation Models

Create the models directory. Make sure the service user has read permissions.

```bash
mkdir -p ~/models/argos
```

Based on the translation pairs that will be used, copy all the Argos Translate model files into this folder.

For example:

```bash
-rw-r--r-- 1 ubuntu ubuntu  83M Apr  8 06:14 translate-de_en-1_0.argosmodel
-rw-r--r-- 1 ubuntu ubuntu  84M Apr  8 06:14 translate-en_de-1_0.argosmodel
-rw-r--r-- 1 ubuntu ubuntu  84M Apr  8 06:14 translate-en_es-1_0.argosmodel
-rw-r--r-- 1 ubuntu ubuntu  63M Apr  8 06:14 translate-en_fr-1_9.argosmodel
-rw-r--r-- 1 ubuntu ubuntu  84M Apr  8 06:14 translate-en_it-1_0.argosmodel
-rw-r--r-- 1 ubuntu ubuntu 115M Apr  8 06:14 translate-en_ja-1_1.argosmodel
-rw-r--r-- 1 ubuntu ubuntu 272M Apr  8 06:14 translate-es_en-1_9.argosmodel
-rw-r--r-- 1 ubuntu ubuntu  64M Apr  8 06:14 translate-fr_en-1_9.argosmodel
...
```

## Whisper Environment Variables

Set environment variables to force transformers & huggingface hub into offline mode. This prevents any hidden network calls. Also disable telemetry.

```bash
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_HOME=/home/ubuntu/.cache/huggingface
export HF_TOKEN_PATH=/home/ubuntu/.cache/huggingface/token
export HF_HUB_DISABLE_TELEMETRY=1
export DO_NOT_TRACK=1

export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export NUMEXPR_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
```

- `HF_HUB_OFFLINE=1` tells the Hugging Face Hub to not make HTTP calls.    

- `TRANSFORMERS_OFFLINE=1` instructs Transformers to avoid remote downloads.  

These exist so your server will not attempt to reach the Hub once model references are local. However, some code paths may still raise an error if files are missing locally, so ensure all needed files are present in the model directory. [Hugging Face+1](https://huggingface.co/docs/huggingface_hub/v0.23.0/en/package_reference/environment_variables?utm_source=chatgpt.com)

## Testing

Test locally on the internet-connected machine if desired. Can be confirmed with a Wireshark capture.

```bash
sudo tcpdump -nvvA -s0 -i {eth} host {server-ip} -w whisper.pcap
```

Open the `whisper.pcap` file in Wireshark, then enter the following filter.

```ini
ip.dst_host==huggingface.co
```

There should be no packets shown.

## Additional Info

### Sample Transcription Code

Here is a minimal example using faster-whisper loading the local ct2 model directory, running on CPU only.

```python
from faster_whisper import WhisperModel

# point this to the converted ct2 model dir you copied to the server
MODEL_PATH = "/path/to/models/whisper/whisper-small-ct2-int8f32"

# device "cpu" and compute_type tuned for CPU. Try "int8" or "float32" or "float16"
# compute_type must match what the converted model supports
model = WhisperModel(MODEL_PATH, device="cpu", compute_type="int8_float32")

audio_path = "/path/to/audio.wav"

# task="transcribe" or task="translate"
segments, info = model.transcribe(audio_path, beam_size=5, language="en", task="transcribe")

print("Detected language:", info.language)
for segment in segments:
    # each segment has start, end, text
    print(f"[{segment.start:.2f} - {segment.end:.2f}] {segment.text}")
```

To run transcription directly:

```python
segments, info = model.transcribe(audio_path, task="translate", language="en")
```

**Important**: Always pass the `MODEL_PATH` to WhisperModel. Do not pass a Hugging Face model name because that triggers hub resolution which makes network calls unless offline mode environment variables are set.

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
