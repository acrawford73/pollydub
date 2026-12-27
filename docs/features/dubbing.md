# Dubbing

PollyDub supports the creation of speech audio from text, known as text-to-speech (TTS). The selected language and voice depends on the user's preference or intended audience.

Only translations can be dubbed.

Audio dubbing is for people who speak a different native language. Media content is transcribed so it can be translated. That translation text is then turned into spoken audio with a selected voice.

There are limited voices for each language that supports TTS.

The following languages have voices for dubbing:

- American English
- British English
- French
- Spanish
- Italian
- Hindi
- Japanese
- Simplified Chinese

When creating audio dubs, multiple languages may be selected to create multiple dubs simultaneously. The dubs are queued and processed as system resources become available.

## Performance Expectations

Due to the high CPU resources needed for performing speech-to-text, the processing time to create a dubbed audio may be the same duration as the original media file, but usually less.

## Process

Here is the basic flow of creating an audio dub.

- User triggers Dub creation, having selected language and voice.
- View triggers `create_dub_task()`.
- Task grabs the translation text from `TranslationSegment` table.
- Task uses `translate_local` to convert segments to sentences.
- Task creates a list of dictionaries containing a `idx, start_time, text`.
- Kokoro begins using this list to create dubbed audio WAV files in `/var/tmp/dubs/`. While Kokoro generates the dubbed audio files, there may be sentences that are too long. Kokoro splits those longer sentences into multiple audio dub files. Kokoro creates a new playlist called `dub_playlist`, and returns it back to the task, where this playlist data is saved in `DubPlaylist`.
- Database adds the `Dub` record and the `DubPlaylist` records. `DubPlaylist` info is used later when stitching dubbed audio into the original video.
- WAV files are copied to user’s media folder at `media_files/media/userid/dubs/dubid/`.
- Preview MP3 audio file is created (for the UI) by FFmpeg. 
- Tasks saves preview file to `media_files/media/userid/dubs/dubid/`.
- Temporary WAV files in `/var/tmp/dubs/` are deleted.

## Diagram

[![Create Dub Process](../img/PollyDub-Create-Dub.png)](../img/PollyDub-Create-Dub.png)