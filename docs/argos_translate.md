# Argos Translate Model Installation

[Argos Translate on Github](https://github.com/argosopentech/argos-translate)

Argos Translate enables the translation of English to Foreign languages. It also supports the translation of some Foreign languages to English.

## Argos Translate Installation

Argos Translate can be installed via Pip.

```bash
pip install argostranslate
```

## Model Package Installation

Individual models can be installed easily through the CLI.

```bash
argospm update
argospm install translate-en_de
argospm install translate-en_it
argospm install translate-en_fr
argospm install translate-en_es
...
```

All Argos Translation models can be installed with one command.

```bash
argospm install translate
```

## Model Files Location

The model files are stored in `~/.local/share/argos-translate/`

## Argos Device

Set the `ARGOS_DEVICE_TYPE` for the environment at `/etc/environment`.

```bash
export ARGOS_DEVICE_TYPE=cpu
```

## Verify Install

Verify any of the installed model packages with a short translation.

```bash
argos-translate --from en --to fr "Hello friend!"
```

The output should be:

```bash
Bonjour ami!
```

