# Encoding

PollyDub supports exporting videos that have subtitles and/or audio dubs added. The subtitling method selected depends on the intended audience.

## Videos with Subtitles

Subtitle text comes from Transcriptions or Translations.

Subtitles can be added to video in three ways:

1. Hardsub
2. SoftSub
3. MultiSub

### HardSub

HardSubs have subtitle text rendered on top of the original video. The subtitle text is permanently 'burned' into the video and it cannot be removed. There is a default font pre-selected for each language. Users can chose a different font if they wish.

### SoftSub

SoftSubs are inserted into the original video as data on a separate elementary stream. To display these subtitles, the user has to enable them in the video player by selecting the subtitle language to display. For example, in [VLC](https://www.videolan.org/vlc/), go to `Subtitle` > `Sub Track` > `English`.

### MultiSub

Multisub videos contain multiple SoftSubs. If two or more translations have been made, any combination of subtitles can be added to a MultiSub video. Example: Spanish, French, Italian translations have been made. The user can select any combination of these three languages to be added to the MultiSub video. To display one of the subtitle languages, the user has to enable them in the video player by selecting the subtitle language to display. For example, in VLC, go to `Subtitle` > `Sub Track` > `Italian`.

## Videos with Audio Dubs (Voiceovers)

TBD

## Processing Expectations

The processing time to create a video is roughly 25-35% of the original video file duration. So if a video is 10 minutes, it will take about 2.5 to 3.5 minutes to be generated.