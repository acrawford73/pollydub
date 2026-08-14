# Argos Translate

Argos Translate enables the translation of English to Foreign languages. It also supports most of the same foreign languages to English.

[Argos Translate on Github](https://github.com/argosopentech/argos-translate)

[Command Line Interface](https://argos-translate.readthedocs.io/en/latest/source/cli.html)

## Argos Translate Installation

Argos Translate is a Python package installed via Pip.

```bash
pip install argostranslate
```

## Model Installation

The Argos Translate `index.json` file is updated through a CLI command within the project environment.

```bash
argospm update
```

The `~/.local/share/argos-translate/index.json` file contains detailed info about each language pair supported by Argos Translate. Example:

```json
{
	"package_version": "1.9",
	"argos_version": "1.9.0",
	"from_code": "en",
	"from_name": "English",
	"to_code": "fr",
	"to_name": "French",
	"links": [
		"https://argos-net.com/v1/translate-en_fr-1_9.argosmodel"
	],
	"code": "translate-en_fr"
},
```

All Argos translation models can be downloaded with one command.

```bash
argospm install translate
```

Individual models language pairs can be installed easily through the CLI. Run similar commands within the project environment.

```bash
argospm install translate-en_de
argospm install translate-en_it
argospm install translate-en_fr
argospm install translate-en_es
...
```

## Model Files Location

The model files are stored in `~/.local/share/argos-translate/`

## Argos Environment Variables

Set the following parameters in the `/etc/environment` file.

Set the `ARGOS_DEVICE_TYPE`. Options are: `cpu`, `cuda`, or `auto`.

```ini
export ARGOS_DEVICE_TYPE=cpu
```

Set CPU threading parameters. These values should be customized based on a standalone vs. dedicated Argos hosts.

- INTER threads: how many translation jobs can run at the same time
- INTRA threads: how many CPU threads are used to process one translation job

```ini
export ARGOS_INTER_THREADS=1
export ARGOS_INTRA_THREADS=2
```

Because of Celery concurrency, it already provides parallelism.

Otherwise, you accidentally create: (assuming `celery worker --concurrency=8`)

- 8 Celery workers
- x8 Argos threads
- = 64 active CPU threads

For a Django/Celery video localization pipeline, a common production setup is:

```ini
export ARGOS_INTER_THREADS=1
export ARGOS_INTRA_THREADS=2-4
```
Then let Celery scale horizontally by running multiple translation jobs. That usually gives better overall throughput than allowing each translation to consume all available CPU cores.

## Verify Install

Verify any of the installed models with a short translation.

```bash
argos-translate --from en --to fr "Hello friend!"
Bonjour ami!
```

# IMPORTANT!

There are newer Italian and Spanish models available, so download these from Google Drive. Then replace the current models with these downloaded files.

[Argos Models on Google Drive](https://drive.google.com/drive/folders/11wxM3Ze7NCgOk_tdtRjwet10DmtvFu3i)

# WARNING

Argos Translate for Spanish to English is completely broken, unless the Spanish model is from Google Drive is used. Faster-Whisper translation method for Spanish (ES) to English (EN) can be configured instead, in the TranslationMap.