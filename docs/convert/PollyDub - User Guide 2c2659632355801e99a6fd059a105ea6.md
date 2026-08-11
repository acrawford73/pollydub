# PollyDub - User Guide

**Table of Contents**

## ⛅ Overview

**PollyDub** is a transcription (speech to text) and translation tool for video. 

The intent is to simply take videos without captions and add them in, either translated or untranslated. Spoken audio is converted to text, translated, then embeded back into the original video. The exported videos can be shared. Audio files can also be transcribed and translated.

The goals are to provide:

- Best-effort transcription & translation of spoken video content.
- Subtitle preparation in SRT or VTT formats.
- Voice dubbing of translations.
- Export the original video with subtitles and/or dubbed audio.

## 📝 Definitions

- **STT** - Speech to Text
- **TTS** - Text to Speech
- **SRT** - SubRip Subtitle format
- **Caption** - spoken audio converted to text. Known as Captions, stored in SRT format.
- **Subtitles** - text-based captions inserted into the video. Enabled in the video player. (CC button)
- **Transcription / Transcribe** - spoken audio converted to text. May be formatted as closed captions or subtitles. Also known as STT.
- **Translation** - converting text from one language to another, or translating spoken audio to text.
- **Dubbing** - converting spoken audio from one language to another as spoken audio. Could also be known as TTS.

## **🎯 Main Features**

- Transcribe spoken audio to text (STT).
- Translate English to the top 10 foreign languages.
- Translate many Foreign languages to English.
- Translated audio dubs overlay or replace existing audio.
- Generate a new video with the transcribed or translated captions… ready for sharing. 👍

## Workflow

![The multi-step user flow as they progress through the app - from upload to video export.](PollyDub_Workflow_2.png)

The multi-step user flow as they progress through the app - from upload to video export.

## 🥞 Use Cases

PollyDub involves a multi-step process that allows the user to choose more advanced processing options for a given media file. The process allows the user to select the features that are needed and may ignore the rest.

### Possible use cases

1. **Foreign to English with video export**
Transcribe and Translate a foreign video to English captions. Add captions to original video.
2. **Foreign to English**
Transcribe and Translate a foreign video to English captions text.
3. **Foreign only with video export**
Transcribe foreign language to captions. Add captions to original video.
4. **Foreign only**
Transcribe foreign language to captions text.
5. **English to Foreign with video export**
Transcribe and Translate an English video to foreign language captions. Add captions to original video.
6. **English to Foreign**
Transcribe and Translate an English video to foreign language captions text.
7. **English only with video export**
Transcribe English to captions. Add captions to original video.
8. **English only**
Transcribe English to captions text.
9. **English to Foreign (Audio)**
Transcribe and Translate an audio file to captions text.
10. **English only (Audio)**
Transcribe an audio file to captions text.
11. **Foreign to English (Audio)**
Transcribe and Translate an audio file to captions text.
12. **Foreign only (Audio)**
Transcribe an audio file to captions text.

| # | Language Use Case | Media | Transcribe | Translate | Encode |
| --- | --- | --- | --- | --- | --- |
| 1 | Foreign to English | Video | Y | Y | Y |
| 2 | Foreign to English | Video | Y | Y |  |
| 3 | Foreign only | Video | Y |  | Y |
| 4 | Foreign only | Video | Y |  |  |
| 5 | English to Foreign | Video | Y | Y | Y |
| 6 | English to Foreign | Video | Y | Y |  |
| 7 | English only | Video | Y |  | Y |
| 8 | English only | Video | Y |  |  |
| 9 | English to Foreign | Audio | Y | Y |  |
| 11 | Foreign to English | Audio | Y | Y |  |
| 10 | English only | Audio | Y |  |  |
| 12 | Foreign only | Audio | Y |  |  |

*.*_.

## Media Content

Some tips on what types of content that transcribe better than others.

- Little to no background noise.
- No background music, unless it is very faint.
- Single speaker.
- Multiple speakers with no interrupting.
- Fast speaking is okay as long as there is good audio quality.

## 📁 Media Uploads

Video or Audio files are uploaded using a chunked based method. This is to ensure the media files are uploaded safely, however upload speed may be slower than usual.

Uploads can be paused and resumed.

While uploading, please do not exit or navigate away from the page, otherwise the upload process will be aborted.

Uploads can be up to **2 GB** in size. **HOWEVER…**

<aside>
💡

It is strongly recommended that video files are compressed prior to upload. Not only can it greatly speed up the upload time, it can also save ~75% in storage space. 

When compressing, do not resample the audio. Keep the audio quality as high as possible. Select ‘AAC Passthru’ if available.

[**Handbrake**](https://handbrake.fr) (Handbrake.fr) is excellent for compressing videos while maintaining the same visual quality.

</aside>

### **Acceptable Media Formats**

| Video | Audio |
| --- | --- |
| MP4 | MP3 |
| MOV | M4A |
| MKV | WAV |
| QT | OGG |
|  | FLAC |

*.*_.

## 🔊 Transcription

There is only one transcription performed on the original media file, in the original language. This transcription can be downloaded in Word or Text formats. Subtitles can be downloaded in SRT or VTT formats.

Once the media is successfully uploaded, the transcription begins. The language of the speaker is detected automatically.

When the transcription process is completed, the **Status** field on the **Media** page will update to **Ready**. 

In case the transcription process failed, the **Status** will show “**Failed**”.

When the media **Status** says “**Ready**”, you’re good to go for the next step. The next step could be a translation, or encoding a new video with subtitles.

-insert graphic-

The subtitles may be edited on the website, or downloaded and modified in your favorite text editor. This gives you the flexibility to merge the edited subtitles with the original video using your own video editing software.

Editing subtitles locally may be the best option when updating subtitle text for long media files.

## 👂Translations

[Argos Translate](https://www.argosopentech.com/) is primarily used for translation. However, there are a few language pairs that use Whisper language models for translations to English. 

Argos models support these language pairs: https://www.argosopentech.com/argospm/index/

Whisper models support these languages: https://whisper-api.com/docs/languages/

Translations may be edited on the website, or downloaded and modified in a text editor.

Editing translations locally is the best option when updating translations for long media files.

### Supported Languages

**TBD**

| Language | Code | Enabled |
| --- | --- | --- |
| Albanian | sq | ❌ |
| Arabic | ar | ✅ |
| Azerbaijani | az | ❌ |
| Basque | eu | ❌ |
| Bengali | bn | ❌ |
| Bulgarian | bg | ⚙ |
| Catalan | ca | ❌ |
| Chinese (simplified) | zh | ✅ |
| Chinese (traditional) | zt | ✅ |
| Czech | cs | ⚙ |
| Danish | da | ✅ |
| Dutch | nl | ✅ |
| English | en | ✅ |
| Esperanto | eo | ✅ |
| Estonian | et | ✅ |
| Finnish | fi | ✅ |
| French | fr | ✅ |
| German | de | ✅ |
| Greek | el | ✅ |
| Hebrew | he | ✅ |
| Hindi | hi | ✅ |
| Hungarian | hu | ✅ |
| Indonesian | id | ✅ |
| Italian | it | ✅ |
| Japanese | ja | ✅ |
| Korean | ko | ✅ |
| Latvian | lv | ❌ |
| Lithuanian | lt | ❌ |
| Malay | ms | ❌ |
| Norwegian | nb | ✅ |
| Persian | fa | ✅ |
| Polish | pl | ✅ |
| Portuguese | pt | ✅ |
| Portuguese (Brazil) | pb | ✅ |
| Romanian | ro | ✅ |
| Russian | ru | ✅ |
| Slovak | sk | ❌ |
| Slovenian | sl | ❌ |
| Spanish | es | ✅ |
| Swedish | sv | ✅ |
| Tagalog | tl | ❌ |
| Thai | th | ✅ |
| Turkish | tr | ✅ |
| Ukranian | uk | ✅ |

._.

### Tested Languages

- The original languages have been tested to transcribe or translate successfully.
- Minor word issues may be present, and require editing.

| Language | Code | Transcribe | Translate From/To |
| --- | --- | --- | --- |
| Albanian | sq |  |  |
| Arabic | ar | ✅ | ✅ |
| Azerbaijani | az |  |  |
| Basque | eu |  |  |
| Bengali | bn |  |  |
| Bulgarian | bg | ✅ | ✅ |
| Catalan | ca |  |  |
| Chinese (simplified) | zh | ✅ | ✅ |
| Chinese (traditional) | zt | NA | NA |
| Czech | cs | ✅ | ✅ |
| Danish | da |  |  |
| Dutch | nl |  |  |
| English | en | ✅ | ✅ |
| Esperanto | eo | ❌ |  |
| Estonian | et |  |  |
| Finnish | fi |  |  |
| French | fr | ✅ | ✅ |
| German | de | ✅ | ✅ |
| Greek | el | ✅ | ✅ |
| Hebrew | he | ✅ | ✅ |
| Hindi | hi |  |  |
| Hungarian | hu |  |  |
| Indonesian | id |  |  |
| Italian | it | ✅ | ✅ |
| Japanese | ja | ✅ | ✅ |
| Korean | ko | ✅ | ✅ |
| Latvian | lv |  |  |
| Lithuanian | lt |  |  |
| Malay | ms |  |  |
| Norwegian | nb |  |  |
| Persian | fa | ✅ | ✅ |
| Polish | pl | ✅ | ✅ |
| Portuguese | pt | ✅ | ✅ |
| Portuguese (Brazil) | pb |  |  |
| Romanian | ro | ✅ | ✅ |
| Russian | ru | ✅ | ✅ |
| Slovak | sk |  |  |
| Slovenian | sl |  |  |
| Spanish | es | ✅ | ✅ |
| Swedish | sv | ✅ | ✅ |
| Tagalog | tl |  |  |
| Thai | th |  |  |
| Turkish | tr | ✅ | ✅ |
| Ukranian | uk | ✅ | ✅ |

._.

## 🗣 Voice Dubbing

Dubbing is basically known as Text-to-Speech (TTS).

After the original transcript is translated to another language, an audio dub can be created from the translated text.

The platform is currently using [Kokoro TSS](https://github.com/nazdridoy/kokoro-tts), an open source TTS engine. Kokoro supports 8 language, 9 if you include English (British). The languages supported are: English (American), English (British), French, Italian, Spanish, Portuguese (Brazil), Japanese, Chinese (Simplified), and Hindi.

The voice dubbing landscape is changing quickly, with new solutions coming available. We are watching the space to improve language coverage.

## 🎞 Encodes

Encoding takes the original video and adds transcribed or translated subtitles. Encoding can also add voice dubbed audio from translations (optional). 

### Subtitles

There are three subtitling methods:

**HardSub:** Subtitles are rendered into the original video. The subtitle text is permanently “burned” into the video and cannot be removed. There is a default font pre-selected for each language. Prior to encoding, users may chose a different font, font style, and font size if they wish.

**SoftSub:** Subtitles are inserted into the original video as data. When playing the video in the video player, the user selects that subtitle language. For example, in [VLC](https://www.videolan.org/vlc/), go to `Subtitle` > `Sub Track` > `English`.

**MultiSub:** Multisub videos contain multiple SoftSub subtitles. If two or more translations have been made, any combination of subtitles can be added to a MultiSub video. Example: Spanish, French, Italian translations have been made. The user may select any combination of two or more of these three languages which are included with the MultiSub video. When playing the video in the video player, the user selects a subtitle language. For example, in VLC, go to `Subtitle` > `Sub Track` > `Italian`.

### Dubbed Audio

Dubbed audio may also be added to the original video. 

There are three dub types:

**Voiceover**: The source audio volume is lowered by 75%. The voice dubbed audio is merged with the attenuated source audio, at full volume. Documentaries often do this; the original language is still slightly heard.

**Replace**: The source audio is replaced with the voice dubbed audio.

**Track**: The source audio remains as per the original video. The voice dubbed audio is added as an extra audio track. This additional audio track may be selected in the video player.

The new video can be downloaded and shared on any other platform.

## 🥇 Performance Expectations

Due to the CPU intensiveness of transcription processing through Whisper models, the time to complete a transcription depends on the length of the media content. Larger language models are more accurate but take considerably more time to transcribe.

The system architecture does not support GPU processing, so the transcription speed will be somewhat slower with CPU-only transcriptions. Thus it may take longer to generate captions.

The longer the video file, the longer it will take to prepare the captions, translate, and burn the captions back into the original video. Therefore, shorter clips will perform better in a shorter amount of time.

The system is able to transcribe with approximately 90% efficiency with the ‘Base’ model. For example, a 1 hour video can be transcribed in 5-6 minutes.

The ‘Small’ model is able to transcribe with approximately 60-65% efficiency.

## ⚙ System Status

The **Status** page provides an activity summary of any media currently being processed. 

This page is for admins only.

During Beta or Production launch, maintenance on the backend should only be performed when there is no activity (all usage counts are at 0).

The backend services may be restarted after a code deployment or upgrade. Therefore, it’s important to make sure that nobody is using the system during the maintenance.

## 📚 History

I was looking into transcribing media back around 2023. I wanted to *transcribe* videos and make that text searchable. I collected 1,000s and then 10,000s of videos and had no easy way of going back and searching what someone said. I had no way of finding a video about a specific topic someone mentioned unless it came from memory.

I was tinkering around with the Deepgram API at the time. Deepgram is really impressive - high accuracy and high performance. But that high quality comes at a huge cost.

I looked into several online solutions already created. They all have significant limitations on content duration. The number of minutes provided per month is very limiting and quite frustrating. These kind of online services become expensive very quickly.

Somewhere around 2024, I began thinking about how I could *translate* select videos as well.

2025 was when it got serious. I have over 60,000 video files to search, including some audio.

Thanks to a generous server donor, it’s happening. 🏁 🏎 🦜 🤞