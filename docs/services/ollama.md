# Ollama AI Setup

Ollama provides CLI and API interfaces to AI models. For this project, it is being used to generate summaries and keywords from transcriptions.

[Ollama website](https://www.ollama.com)

## Memory Hardware Requirements

The model names usually indicate how much memory hardware is needed. For example: `dolphin-llama3:8b` refers to 8 GB of memory. The model will use this much memory when loaded.

## Installation

1. Run the install command for Linux.

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

The installation will create an `ollama` user and also create a SystemD service called `ollama.service`.

References:

[Installation Instructions for Linux](https://www.ollama.com/download/linux)

[Ollama FAQ](https://docs.ollama.com/faq#how-do-i-disable-ollama-cloud)

2. Copy the environment file for Ollama, from `deploy/pro/ollama/environment.conf` to `/etc/systemsd/system/ollama.service.d/environment.conf`.

```bash
sudo mkdir -p /etc/systemd/system/ollama.service.d
sudo cp ~/pollydub/deploy/pro/ollama/environment.conf /etc/systemd/system/ollama.service.d/
```

- environment.conf

```ini
[Service]
Environment="OLLAMA_NO_CLOUD=1"
Environment="OLLAMA_MAX_LOADED_MODELS=1"
Environment="OLLAMA_NUM_PARALLEL=2"
Environment="OLLAMA_MAX_QUEUE=50"
Environment="OLLAMA_DEBUG=0"
Environment="OLLAMA_LOG_LEVEL=info"
Environment="OLLAMA_LLM_LIBRARY=cpu"
Environment="CUDA_VISIBLE_DEVICES=-1"
```

3. Reload and restart the Ollama service.

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

4. Verify that Ollama is running.

```bash
sudo systemctl status ollama
```

The output should look similar to this:

```bash
● ollama.service - Ollama Service
     Loaded: loaded (/etc/systemd/system/ollama.service; enabled; vendor preset: enabled)
    Drop-In: /etc/systemd/system/ollama.service.d
             └─environment.conf
     Active: active (running) since Sun 2026-06-14 23:00:48 UTC; 2s ago
   Main PID: 159649 (ollama)
      Tasks: 11 (limit: 19043)
     Memory: 11.4M
        CPU: 44ms
     CGroup: /system.slice/ollama.service
             └─159649 /usr/local/bin/ollama serve

Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.909Z level=INFO source=images.go:864 msg="total blobs: 18"
Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.910Z level=INFO source=images.go:871 msg="total unused blobs removed: 0"
Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.910Z level=INFO source=routes.go:1981 msg="Listening on 127.0.0.1:11434 (version 0.30.8)"
Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.911Z level=INFO source=model_recommendations.go:177 msg="model recommendations cache sleep scheduled" wait=4h19m10.787503851s consecutive_failures=0
Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.911Z level=INFO source=runner.go:60 msg="discovering available GPUs..."
Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.911Z level=WARN source=runner.go:713 msg="user overrode visible devices" CUDA_VISIBLE_DEVICES=-1
Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.911Z level=WARN source=runner.go:717 msg="if GPUs are not correctly discovered, unset and try again"
Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.911Z level=INFO source=types.go:50 msg="inference compute" id=cpu library=cpu compute="" name=cpu description=cpu libdirs=ollama driver="" pci_id="" type="" total="15.6 GiB" available="12.5 GiB"
Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.911Z level=INFO source=routes.go:2031 msg="vram-based default context" total_vram="0 B" default_num_ctx=4096
Jun 14 23:00:48 pollydubdev ollama[159649]: time=2026-06-14T23:00:48.913Z level=INFO source=model_list_cache.go:111 msg="model list cache hydration complete" models=4 failures=0 elapsed=2.652436ms
lines 1-22/22 (END)
```

4. Enable the Ollama service if all is ok.

```bash
sudo systemctl enable ollama
```

5. Inside the PollyDub project environment, install the Ollama Python package.

```bash
pip install ollama
```

## Configure

Set the following parameters in the project `~/pollydub/.env` environment file.

Local:

```ini
# Ollama
OLLAMA_MODEL=dolphin-llama3:8b
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_API_KEY=
OLLAMA_API_TIMEOUT=900
OLLAMA_NUM_THREADS=4
```

Separate Ollama server:

Note: An API key is only needed if running a public Ollama instance outside the Django environment, or the account-based public Ollama API.

```ini
# Ollama
OLLAMA_MODEL=dolphin-llama3:8b
OLLAMA_HOST=http://{ollama-server-ip-domain}:11434
OLLAMA_API_KEY={API_KEY}
OLLAMA_API_TIMEOUT=900
OLLAMA_NUM_THREADS=16
```

### Logging

[Ollama Logging Configuration: Advanced Debugging Tutorial](https://markaicode.com/ollama-logging-configuration-advanced-debugging/)

TBD

## Model Installation

In CLI, run Ollama with the preferred AI model. Ollama will download the model for you and run it. The list of available models that Ollama supports are on the Ollama [models page](https://www.ollama.com/search).

```bash
ollama pull dolphin-llama3:8b
```

## Verify via CLI

```bash
ollama run dolphin-llama3:8b
```

```text
>>> how are you today?
As an AI, I don't experience emotions like humans do, so I can't really express how 'I am' today. However, I'm here and ready to assist you with any questions or concerns you may have!
```

## Prompt via API Examples

PollyDub's API calls to Ollama are made to the `/api/generate` endpoint.

[Ollama API Reference](https://docs.ollama.com/api/introduction)

### Examples:

#### Curl with dolphin-llama3:8b

```bash
curl -X POST -H "Content-Type: application/json" -d '{"model":"dolphin-llama3:8b", "stream": false, "prompt":"hello?"}' http://127.0.0.1:11434/api/generate

{"model":"dolphin-llama3:8b","created_at":"2026-06-12T17:03:46.971310681Z","response":"Hello! I'm Dolphin, your helpful AI assistant. How can I assist you today?","done":true,"done_reason":"stop","context":[128257,9125,198,2675,527,96096,11,264,11190,15592,18328,627,128256,198,128257,882,198,15339,30,128256,198,128257,78191,198,9906,0,358,2846,96096,11,701,11190,15592,18328,13,2650,649,358,7945,499,3432,30],"total_duration":3267765200,"load_duration":380448666,"prompt_eval_count":25,"prompt_eval_duration":471291000,"eval_count":19,"eval_duration":2366342000}
```

#### Curl with qwen3:1.7b without think output

```bash
curl -X POST -H "Content-Type: application/json" -d '{"model":"qwen3:1.7b", "think":false, "stream":false, "prompt":"hello?"}' http://127.0.0.1:11434/api/generate

{"model":"qwen3:1.7b","created_at":"2026-06-12T17:55:09.264647015Z","response":"Hello! I'm doing well. How can I assist you today? 😊","done":true,"done_reason":"stop","context":[151644,872,198,14990,30,608,2152,5854,766,151645,198,151644,77091,198,151667,271,151668,271,9707,0,358,2776,3730,1632,13,2585,646,358,7789,498,3351,30,26525,232],"total_duration":4446596043,"load_duration":3027133422,"prompt_eval_count":18,"prompt_eval_duration":564298000,"eval_count":17,"eval_duration":851868000}
```

## Recommended Models for Summarizing Text

Possible models (more testing is needed)

- dolphin-llama3:8b (2M downloads, ~4-6 min to summary)
- dolphin3:8b (4M downloads, slower than dolphin-llama3:8b, ~9 min to summary)

All these need GPUs

- qwen2.5:4b
- qwen3:4b
- qwen3:8b
- gemma3:4b
