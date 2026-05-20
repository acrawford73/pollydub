# Kokoro TTS

Kokoro is a Text-to-Speech (TTS) engine.

Github: Kokoro is an open-weight TTS model with 82 million parameters. Despite its lightweight architecture, it delivers comparable quality to larger models while being significantly faster and more cost-efficient. With Apache-licensed weights, Kokoro can be deployed anywhere from production environments to personal projects.

[Kokoro on Github](https://github.com/hexgrad/kokoro)

## Installation

Install the `espeak-ng` package.

```bash
sudo apt install espeak-ng
```

Inside the Django environment, install Kokoro with Pip.

```bash
pip install kokoro
```

Install these packages for Japanese dubs.
```bash
sudo apt install build-essential cmake python3-dev python3.11-dev
pip install --upgrade pip setuptools wheel cython
pip install misaki[ja]
```

For development, download UniDic-Lite dictionary for Fugashi.

```bash
pip install fugashi[unidic-lite]
python -m unidic download
```

For production, download UniDic dictionary for Fugashi.

```bash
pip install fugashi[unidic]
python -m unidic download
```

[Fugashi on Github](https://github.com/polm/fugashi)

[An Overview of Japanese Tokenizer Dictionaries](https://www.dampfkraft.com/nlp/japanese-tokenizer-dictionaries.html)

Install this package for Chinese (ZH) dubs.
```bash
pip install misaki[zh]
```

Kokoro installs these packages:

```ini
kokoro-onnx==0.3.9
kokoro-tts==2.3.1
```

Including the following dependencies:

```ini
audioread==3.1.0
babel==2.18.0
beautifulsoup4==4.14.3
csvw==4.0.0
decorator==5.2.1
dlinfo==2.0.0
EbookLib==0.20
espeakng-loader==0.2.4
isodate==0.7.2
jsonschema==4.26.0
jsonschema-specifications==2025.9.1
language-tags==1.3.1
lazy-loader==0.5
librosa==0.11.0
mako==3.1.12
msgpack==1.1.2
phonemizer-fork==3.3.1
platformdirs==4.9.6
pooch==1.9.0
PyMuPDF==1.27.2.3
pymupdf-layout==1.27.2.3
pymupdf4llm==1.27.2.3
rdflib==7.6.0
referencing==0.37.0
rfc3986==1.5.0
rpds-py==0.30.0
segments==2.4.0
sounddevice==0.5.5
soundfile==0.13.1
soupsieve==2.8.3
soxr==1.1.0
tabulate==0.10.0
termcolor==3.3.0
```

## Configuration

tbd