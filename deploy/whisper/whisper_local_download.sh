#!/bin/bash
# Author: Your Name
# Date: 2024-12-23
# Version: 1.2
# Source: https://github.com/custom-build-robots/Installation-Scripts-for-Generative-AI-Tools/blob/main/install_whisper.sh
# Description: This script installs OpenAI's Whisper project for offline usage on an Ubuntu machine.

# Exit immediately if a command exits with a non-zero status
set -e

# Update and upgrade system packages
# sudo apt update && sudo apt upgrade -y

# Install Python3, pip, and venv (if not already installed)
# if ! command -v python3 &> /dev/null; then
#     echo "Python3 not found. Installing Python3..."
#     sudo apt install -y python3
# else
#     echo "Python3 is already installed."
# fi

# if ! command -v pip3 &> /dev/null; then
#     echo "pip3 not found. Installing pip3..."
#     sudo apt install -y python3-pip
# else
#     echo "pip3 is already installed."
# fi

if ! dpkg -s python3-venv &> /dev/null; then
    echo "Python3 venv not found. Installing python3-venv..."
    sudo apt install -y python3-venv
else
    echo "Python3 venv is already installed."
fi

# Create a directory for Whisper
WHISPER_DIR="$HOME/whisper_offline"
if [ -d "$WHISPER_DIR" ]; then
    echo "Whisper directory already exists at $WHISPER_DIR"
else
    echo "Creating directory for Whisper at $WHISPER_DIR..."
    mkdir -p "$WHISPER_DIR"
fi

# Clone the Whisper repository
echo "Cloning the Whisper repository..."
git clone https://github.com/openai/whisper.git "$WHISPER_DIR"

# Change to the Whisper directory
cd "$WHISPER_DIR"

# Create and activate a virtual environment
echo "Setting up Python virtual environment..."
python3 -m venv venv_whisper || { echo "Failed to create virtual environment. Ensure python3-venv is installed."; exit 1; }
source venv_whisper/bin/activate

# Install Whisper dependencies
echo "Installing Whisper dependencies..."
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

# Download the Whisper model files (base model by default)
MODELS_DIR="$WHISPER_DIR/models"
echo "Creating models directory at $MODELS_DIR..."
mkdir -p "$MODELS_DIR"


# NOTE: For the latest model URLs, refer to the official Whisper repository:
# https://github.com/openai/whisper/blob/main/whisper/__init__.py
# _MODELS = {
#     "tiny.en": "https://openaipublic.azureedge.net/main/whisper/models/d3dd57d32accea0b295c96e26691aa14d8822fac7d9d27d5dc00b4ca2826dd03/tiny.en.pt",
#     "tiny": "https://openaipublic.azureedge.net/main/whisper/models/65147644a518d12f04e32d6f3b26facc3f8dd46e5390956a9424a650c0ce22b9/tiny.pt",
#     "base.en": "https://openaipublic.azureedge.net/main/whisper/models/25a8566e1d0c1e2231d1c762132cd20e0f96a85d16145c3a00adf5d1ac670ead/base.en.pt",
#     "base": "https://openaipublic.azureedge.net/main/whisper/models/ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205f891f668f8b0e6c6326e34e/base.pt",
#     "small.en": "https://openaipublic.azureedge.net/main/whisper/models/f953ad0fd29cacd07d5a9eda5624af0f6bcf2258be67c92b79389873d91e0872/small.en.pt",
#     "small": "https://openaipublic.azureedge.net/main/whisper/models/9ecf779972d90ba49c06d968637d720dd632c55bbf19d441fb42bf17a411e794/small.pt",
#     "medium.en": "https://openaipublic.azureedge.net/main/whisper/models/d7440d1dc186f76616474e0ff0b3b6b879abc9d1a4926b7adfa41db2d497ab4f/medium.en.pt",
#     "medium": "https://openaipublic.azureedge.net/main/whisper/models/345ae4da62f9b3d59415adc60127b97c714f32e89e936602e85993674d08dcb1/medium.pt",
#     "large-v1": "https://openaipublic.azureedge.net/main/whisper/models/e4b87e7e0bf463eb8e6956e646f1e277e901512310def2c24bf0e11bd3c28e9a/large-v1.pt",
#     "large-v2": "https://openaipublic.azureedge.net/main/whisper/models/81f7c96c852ee8fc832187b0132e569d6c3065a3252ed18e56effd0b6a73e524/large-v2.pt",
#     "large-v3": "https://openaipublic.azureedge.net/main/whisper/models/e5b1a55b89c1367dacf97e3e19bfd829a01529dbfdeefa8caeb59b3f1b81dadb/large-v3.pt",
#     "large": "https://openaipublic.azureedge.net/main/whisper/models/e5b1a55b89c1367dacf97e3e19bfd829a01529dbfdeefa8caeb59b3f1b81dadb/large-v3.pt",
#     "large-v3-turbo": "https://openaipublic.azureedge.net/main/whisper/models/aff26ae408abcba5fbf8813c21e62b0941638c5f6eebfb145be0c9839262a19a/large-v3-turbo.pt",
#     "turbo": "https://openaipublic.azureedge.net/main/whisper/models/aff26ae408abcba5fbf8813c21e62b0941638c5f6eebfb145be0c9839262a19a/large-v3-turbo.pt",
# }

# Define the model URL and download it with authentication
# https://huggingface.co/models?search=openai/whisper
MODEL_URL="https://huggingface.co/openai/whisper-base/resolve/main/pytorch_model.bin"
# MODEL_URL="https://huggingface.co/openai/whisper-large/resolve/main/pytorch_model.bin"
# MODEL_URL="https://huggingface.co/openai/whisper-large-v3/resolve/main/pytorch_model.bin"


echo "Downloading the Whisper base model with authentication..."
wget -O "$MODELS_DIR/pytorch_model.bin" "$MODEL_URL"
mv "$MODELS_DIR/pytorch_model.bin" "$MODELS_DIR/pytorch_model_base.bin"

# Test Whisper installation
echo "Testing Whisper installation..."
python -c "import whisper; model = whisper.load_model('base'); print('Whisper is installed and ready to use.')"

# Deactivate the virtual environment
deactivate

# Display completion message
echo "Whisper has been installed successfully for offline usage."