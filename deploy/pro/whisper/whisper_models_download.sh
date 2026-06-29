#!/bin/bash
# This script downloads the Whisper models from the OpenAI Azure Edge Network and Hugging Face then moves them to the respective folders.
# Run this at the user's path (~/models/whisper/)

wget -L https://openaipublic.azureedge.net/main/whisper/models/d3dd57d32accea0b295c96e26691aa14d8822fac7d9d27d5dc00b4ca2826dd03/tiny.en.pt
wget -L https://openaipublic.azureedge.net/main/whisper/models/65147644a518d12f04e32d6f3b26facc3f8dd46e5390956a9424a650c0ce22b9/tiny.pt
wget -L https://openaipublic.azureedge.net/main/whisper/models/25a8566e1d0c1e2231d1c762132cd20e0f96a85d16145c3a00adf5d1ac670ead/base.en.pt
wget -L https://openaipublic.azureedge.net/main/whisper/models/ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205f891f668f8b0e6c6326e34e/base.pt
wget -L https://openaipublic.azureedge.net/main/whisper/models/f953ad0fd29cacd07d5a9eda5624af0f6bcf2258be67c92b79389873d91e0872/small.en.pt
wget -L https://openaipublic.azureedge.net/main/whisper/models/9ecf779972d90ba49c06d968637d720dd632c55bbf19d441fb42bf17a411e794/small.pt
# wget -L https://openaipublic.azureedge.net/main/whisper/models/d7440d1dc186f76616474e0ff0b3b6b879abc9d1a4926b7adfa41db2d497ab4f/medium.en.pt
# wget -L https://openaipublic.azureedge.net/main/whisper/models/345ae4da62f9b3d59415adc60127b97c714f32e89e936602e85993674d08dcb1/medium.pt
# wget -L -O large.pt https://openaipublic.azureedge.net/main/whisper/models/e5b1a55b89c1367dacf97e3e19bfd829a01529dbfdeefa8caeb59b3f1b81dadb/large-v3.pt
# wget -L -O turbo.pt https://openaipublic.azureedge.net/main/whisper/models/aff26ae408abcba5fbf8813c21e62b0941638c5f6eebfb145be0c9839262a19a/large-v3-turbo.pt

wget -O pytorch_model_tiny.bin https://huggingface.co/openai/whisper-tiny/resolve/main/pytorch_model.bin
wget -O pytorch_model_tiny_en.bin https://huggingface.co/openai/whisper-tiny.en/resolve/main/pytorch_model.bin
wget -O pytorch_model_base.bin https://huggingface.co/openai/whisper-base/resolve/main/pytorch_model.bin
wget -O pytorch_model_base_en.bin https://huggingface.co/openai/whisper-base.en/resolve/main/pytorch_model.bin
wget -O pytorch_model_small.bin https://huggingface.co/openai/whisper-small/resolve/main/pytorch_model.bin
wget -O pytorch_model_small_en.bin https://huggingface.co/openai/whisper-small.en/resolve/main/pytorch_model.bin
# wget -O pytorch_model_medium.bin https://huggingface.co/openai/whisper-medium/resolve/main/pytorch_model.bin
# wget -O pytorch_model_medium_en.bin https://huggingface.co/openai/whisper-medium.en/resolve/main/pytorch_model.bin
# wget -O pytorch_model_large.bin https://huggingface.co/openai/whisper-large-v3/resolve/main/pytorch_model.bin
# large-v3-turbo pytorch file is not available on Hugging Face
# wget -O pytorch_model_turbo.bin https://huggingface.co/openai/whisper-large-v3-turbo/resolve/main/pytorch_model.bin

mkdir -p /home/django/whisper_models/tiny
mv tiny.pt /home/django/whisper_models/tiny/
mv pytorch_model_tiny.bin /home/django/whisper_models/tiny/

mkdir -p /home/django/whisper_models/tiny_en
mv tiny.en.pt /home/django/whisper_models/tiny_en/
mv pytorch_model_tiny_en.bin /home/django/whisper_models/tiny_en/

mkdir -p /home/django/whisper_models/base
mv base.pt /home/django/whisper_models/base/
mv pytorch_model_base.bin /home/django/whisper_models/base/

mkdir -p /home/django/whisper_models/base_en
mv base.en.pt /home/django/whisper_models/base_en/
mv pytorch_model_base_en.bin /home/django/whisper_models/base_en/

mkdir -p /home/django/whisper_models/small
mv small.pt /home/django/whisper_models/small/
mv pytorch_model_small.bin /home/django/whisper_models/small/

mkdir -p /home/django/whisper_models/small_en
mv small.en.pt /home/django/whisper_models/small_en/
mv pytorch_model_small_en.bin /home/django/whisper_models/small_en/

# mkdir -p /home/django/whisper_models/medium
# mv medium.pt /home/django/whisper_models/medium/
# mv pytorch_model_medium.bin /home/django/whisper_models/medium/

# mkdir -p /home/django/whisper_models/medium_en
# mv medium.en.pt /home/django/whisper_models/medium_en/
# mv pytorch_model_medium_en.bin /home/django/whisper_models/medium_en/

# mkdir -p /home/django/whisper_models/large
# mv large.pt /home/django/whisper_models/large/
# mv pytorch_model_large.bin /home/django/whisper_models/large/

# mkdir -p /home/django/whisper_models/turbo
# mv turbo.pt /home/django/whisper_models/turbo/