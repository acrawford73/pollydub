# Translation

Translation is performed by an open source project called [Argos Translate](https://www.argosopentech.com/).

Argos can translate the transcribed text from English to Foreign, and from Foreign to English.

The majority of language pairs use Argos for translation.

At this time, the only Foreign to Foreign language pairs that Argos can translate are Spanish to Portuguese, and Portuguese to Spanish.

## Known Translation Issues

- Spanish to English is currently broken. As a workaround, the Whisper 'Base' model is used to translate from Spanish to English.
- Download the Spanish to English Argos model from [Google Drive](https://drive.google.com/drive/folders/11wxM3Ze7NCgOk_tdtRjwet10DmtvFu3i). Download the `es_en.argosmodel` file. Rename the file to `es_en.argosmodel.zip`. Extract the file. Copy the `es_en` folder to `~/.local/share/argos_translate/packages`. The ES to EN translations will work but the translation quality is still suspect. The Whisper translation appears to still work better.

## Processing Expectations

The processing time to perform a translation is around 1 minute per hour of content.