# Languages

The languages that PollyDub supports is based on the languages that Whisper and Argos Translate each support in their language models.

Some languages supported by the Whisper model had to be disabled due to unacceptable transcription quality. Some languages have limited feature support due to lack of model training or support by the open source project.

Right-to-Left (RTL) languages such as Arabic, Hebrew, Persian, and Urdu are disabled at this time. Special consideration is required when handing punctuations in reverse (Ex: end-of-sentence period on left instead of right).

[Whisper languages](https://whisper-api.com/docs/languages/)

[Argos Translate languages](https://www.argosopentech.com/argospm/index/)

Kokoro TTS only supports a subset of these languages, because only a few TTS voice models have been created so far.

[Kokoro languages](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)