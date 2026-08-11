# Encoding

PollyDub can export videos with subtitles only, or with voice dubbed audio. The subtitling method selected depends on the intended audience.

## Videos with Subtitles

Subtitle text comes from Transcriptions or Translations.

Subtitles can be added to video in three ways:

1. Hardsub
2. SoftSub
3. MultiSub

### HardSub

HardSubs have subtitle text rendered with the original video. The subtitle text is permanently 'burned' into the video and cannot be removed. There is a default font pre-selected for each language. Prior to encoding, users may chose a different font if they wish.

### SoftSub

SoftSubs are inserted into the original video as data on a separate elementary stream. When playing the video in the video player, the user chooses that subtitle language. For example, in [VLC](https://www.videolan.org/vlc/), go to `Subtitle` > `Sub Track` > `English`.

### MultiSub

Multisub videos contain multiple SoftSub subtitles. If two or more translations have been made, any combination of subtitles can be added to a MultiSub video. Example: Spanish, French, Italian translations have been made. The user may select any combination of these three languages to be added to the MultiSub video. When playing the video in the video player, the user chooses that subtitle language. For example, in VLC, go to `Subtitle` > `Sub Track` > `Italian`.

## Videos with Voice Dubbed Audio

In addition to subtitles, translated voice dubbed audio may be added to videos as well.

There are three dub types available.

1. **Voiceover**: The source audio volume is lowered by 75%. The voice dubbed audio is merged with the attenuated source audio, at full volume. Documentaries often do this; the original language is still slightly heard.

2. **Replace**: The source audio is removed and replaced with the voice dubbed audio.

3. **Track**: The source audio remains as per the original video. The voice dubbed audio is added as an extra audio track. This additional audio track may be selected in the video player.

## Processing Expectations

The processing time to encode a video is roughly 25-35% of the original video file duration. So if a video is 10 minutes, it will take about 2.5 to 3.5 minutes to be generated. 

Video encodes with dubbed audio may take slightly longer.