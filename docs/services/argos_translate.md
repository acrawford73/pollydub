# Argos Translate

[Argos Translate on Github](https://github.com/argosopentech/argos-translate)

Argos Translate enables the translation of English to Foreign languages. It also supports the translation of some Foreign languages to English.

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

The `index.json` file contains detailed info about each language pair supported by Argos Translate. Example:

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

## Argos Device

Set the `ARGOS_DEVICE_TYPE` for the environment at `/etc/environment`. Options are: `cpu`, `cuda`, or `auto`.

```bash
export ARGOS_DEVICE_TYPE=cpu
```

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

Argos Translate for Spanish to English is completely broken. Whisper translation has to be used instead.