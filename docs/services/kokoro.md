# Kokoro TTS

Kokoro is a Text-to-Speech (TTS) engine. Kokoro uses [Misaki](https://github.com/hexgrad/misaki) and [eSpeak-NG](https://github.com/espeak-ng/espeak-ng/).

Github: Kokoro is an open-weight TTS model with 82 million parameters. Despite its lightweight architecture, it delivers comparable quality to larger models while being significantly faster and more cost-efficient. With Apache-licensed weights, Kokoro can be deployed anywhere from production environments to personal projects.

[Kokoro on Github](https://github.com/hexgrad/kokoro)

[Kokoro TTS: Complete Guide](https://offlinetts.com/blog/kokoro-tts-complete-guide/)

Kokoro’s 88 voices are organized by language and quality grade. Each voice is labeled A through D:

- Grade A: Premium quality, suitable for long-form narration and content creation
- Grade B: Good quality, suitable for most use cases
- Grade C: Acceptable quality, functional for short-form content
- Grade D: Basic quality, suitable for notifications and short prompts

## Model Files

Kokoro trained voice models can be pre-downloaded from HuggingFace. [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M/tree/main)

- kokoro-v1_0.pth
- config.json
- voices/\*.pt

## Installation

### All languages

Install the Python3-dev and `espeak-ng` packages.

```bash
sudo apt update
sudo apt install build-essential cmake python3-dev python3.11-dev
sudo apt install espeak-ng
```

Inside the Django environment, install Kokoro and Misaki. Torch (CPU only) must already be installed. Kokoro will be compiled during installation.

```bash
pip -m install --upgrade pip setuptools wheel cython
pip -m install kokoro soundfile
pip -m install misaki[en]
pip -m install misaki[zh]
```

### Japanese requires additional packages and dictionary

Install this package for Japanese dubs.

```bash
pip -m install misaki[ja]
```

Download UniDic-Lite or UniDic dictionary for Fugashi. UniDic-List is ~90MB, and UniDic is ~500MB.

- Development

```bash
pip -m install fugashi[unidic-lite]
```

- Production

```bash
pip -m install fugashi[unidic]
python -m unidic download
```

[Fugashi on Github](https://github.com/polm/fugashi)

[An Overview of Japanese Tokenizer Dictionaries](https://www.dampfkraft.com/nlp/japanese-tokenizer-dictionaries.html)

## Configuration

Kokoro parameters are provided in the `.env` environment file. The speed of the generated audio is configurable.

KOKORO_REPO_ID=hexgrad/Kokoro-82M
KOKORO_MODELS_PATH=/home/django/models/kokoro
KOKORO_CONFIG_FILE=config.json
KOKORO_WEIGHTS_FILE=kokoro-v1_0.pth
KOKORO_SPEED=0.75

## Downloads

### Trained Model and Config

- kokoro-v1_0.pth
- config.json

[Download](https://huggingface.co/hexgrad/Kokoro-82M/tree/main)

### Kokoro Voice Files

Each voice model is a `.pt` file.

[Download](https://huggingface.co/hexgrad/Kokoro-82M/tree/main/voices)
