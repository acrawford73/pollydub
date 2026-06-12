# Ollama AI Setup

Ollama provides a CLI and API interfaces to AI models.

[Ollama website](https://www.ollama.com)

## Memory Hardware Requirements

The model names usually indicate how much memory hardware is needed. For example: `dolphin-llama3:8b` refers to 8 GB of memory. The model will use this much memory when loaded.

## Installation

Run the install command for Linux.

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

[Installation Instructions for Linux](https://www.ollama.com/download/linux)

Install the Ollama Python package.

```bash
pip install ollama
```

## Configure

Set the following parameters in the `~/pollydub/.env` environment file.

```ini
# Ollama
OLLAMA_MODEL=dolphin-llama3:8b
OLLAMA_API_URL=http://127.0.0.1:11434/api/generate
OLLAMA_API_KEY={api-key}
```

## Model Installation

In CLI, run Ollama with the preferred AI model. Ollama will download the model for you and run it. The list of available models that Ollama supports are on the Ollama [models page](https://www.ollama.com/search).

```bash
ollama run dolphin-llama3:8b
```

## Prompt via CLI

```bash
>>> how are you today?
As an AI, I don't experience emotions like humans do, so I can't really express how 'I am' today. However, I'm here and ready to assist you with any
questions or concerns you may have!
```

## Prompt via API

API calls made to Ollama are at the `/api/generate` endpoint. This is where individual prompts are sent.

[Ollama API Reference](https://docs.ollama.com/api/introduction)

### Examples:

#### Curl with dolphin-llama3:8b

```bash
curl -X POST -H "Content-Type: application/json" -d '{"model":"dolphin-llama3:8b", "stream": false, "prompt":"hello?"}' http://127.0.0.1:11434/api/generate

{"model":"dolphin-llama3:8b","created_at":"2026-06-12T17:03:46.971310681Z","response":"Hello! I'm Dolphin, your helpful AI assistant. How can I assist you today?","done":true,"done_reason":"stop","context":[128257,9125,198,2675,527,96096,11,264,11190,15592,18328,627,128256,198,128257,882,198,15339,30,128256,198,128257,78191,198,9906,0,358,2846,96096,11,701,11190,15592,18328,13,2650,649,358,7945,499,3432,30],"total_duration":3267765200,"load_duration":380448666,"prompt_eval_count":25,"prompt_eval_duration":471291000,"eval_count":19,"eval_duration":2366342000}
```

#### Curl with qwen3:8b

```bash
curl -X POST -H "Content-Type: application/json" -d '{"model":"qwen3:8b", "stream": false, "prompt":"hello?"}' http://127.0.0.1:11434/api/generate

{"model":"qwen3:8b","created_at":"2026-06-12T17:07:33.795544997Z","response":"Hello! 😊 How can I assist you today?","thinking":"Okay, the user said \"hello?\" and I need to respond. Let me think about how to approach this. First, I should acknowledge their greeting. Maybe start with a friendly \"Hello!\" to be welcoming. Then, offer assistance since they might have a question or need help. I should keep the tone positive and open-ended. Let me check if there's anything else I need to consider. Oh, maybe add an emoji to make it more approachable. Yeah, that should work. Let me put it all together.\n","done":true,"done_reason":"stop","context":[151644,872,198,14990,30,608,26865,151645,198,151644,77091,198,151667,198,32313,11,279,1196,1053,330,14990,7521,323,358,1184,311,5889,13,6771,752,1744,911,1246,311,5486,419,13,5512,11,358,1265,24645,862,42113,13,10696,1191,448,264,11657,330,9707,8958,311,387,35287,13,5005,11,3010,12994,2474,807,2578,614,264,3405,476,1184,1492,13,358,1265,2506,279,16232,6785,323,1787,83075,13,6771,752,1779,421,1052,594,4113,770,358,1184,311,2908,13,8670,11,7196,912,458,42365,311,1281,432,803,5486,480,13,21607,11,429,1265,975,13,6771,752,2182,432,678,3786,624,151668,271,9707,0,26525,232,2585,646,358,7789,498,3351,30],"total_duration":33833960571,"load_duration":6229408725,"prompt_eval_count":12,"prompt_eval_duration":1756517000,"eval_count":122,"eval_duration":25844863000}
```

#### Curl with qwen3:1.7b without think output

```bash
curl -X POST -H "Content-Type: application/json" -d '{"model":"qwen3:1.7b", "think":false, "stream":false, "prompt":"hello?"}' http://127.0.0.1:11434/api/generate

{"model":"qwen3:1.7b","created_at":"2026-06-12T17:55:09.264647015Z","response":"Hello! I'm doing well. How can I assist you today? 😊","done":true,"done_reason":"stop","context":[151644,872,198,14990,30,608,2152,5854,766,151645,198,151644,77091,198,151667,271,151668,271,9707,0,358,2776,3730,1632,13,2585,646,358,7789,498,3351,30,26525,232],"total_duration":4446596043,"load_duration":3027133422,"prompt_eval_count":18,"prompt_eval_duration":564298000,"eval_count":17,"eval_duration":851868000}
```

## Recommended Models for Summarizing Text

Possible models (testing is needed)

- qwen3:4b
- qwen3:8b
- gemma3:4b
- dolphin-llama3:8b
