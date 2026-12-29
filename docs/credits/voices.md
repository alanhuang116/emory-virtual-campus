# Voices

Nobody real speaks here. Every voice whose words can be made out, the guide's and that of the people one meets, was made by a computer in two steps: first a voice was designed from a few written sentences ("a 20-year-old female college student, bright, clear, friendly, she talks casually to a stranger on campus …"), without the recording of any person as a model; then this invented voice read the lines. The English guide is the voice that tells the film "A Year in One Day". The descriptions are kept in `tools/voice/cast.json`. (The murmur of many people at a distance is something else: readings in the public domain, laid over each other until no word is left; see `audio.md`.)

Nobody at Emory, and no speaker of any kind, was asked, recorded or imitated for them. Whoever finds that a voice resembles somebody has met a coincidence.

## Shipped data

| File | What | Source and author | Licence | What we changed |
|---|---|---|---|---|
| `voice/<voice>/<name>.mp3` | about 7,000 short recordings: the guide in two languages, and six people in each of them | our own words (`content.md`), spoken by Qwen3-TTS, run on our own computer | part of this project | the best of two or more takes chosen; silence, rumble and overlong pauses cut out; brought to one loudness (−18 LUFS); saved as MP3 with one channel |
| `voice/index.en.bin`, `voice/index.zh.bin` | which lines there are and how long they take | computed (`tools/voice/record.py`) | part of this project | |

The recordings are not part of the source: they lie with a release of the project and are fetched line by line, only when somebody speaks or a page is read aloud.

## Tools (nothing of them is shipped)

| Tool | What for | Author | Licence |
|---|---|---|---|
| Qwen3-TTS-12Hz-1.7B-VoiceDesign, https://github.com/QwenLM/Qwen3-TTS | designs a voice from a description | Qwen team, Alibaba Cloud | Apache License 2.0 |
| Qwen3-TTS-12Hz-1.7B-Base, https://github.com/QwenLM/Qwen3-TTS | reads the lines in that voice; its measure of likeness also tells whether a recording still sounds like the same person | Qwen team, Alibaba Cloud | Apache License 2.0 |
| Whisper large-v3-turbo, https://github.com/openai/whisper | writes down what it hears, so that every recording can be compared with its text | OpenAI | MIT |
| pypinyin, https://github.com/mozillazg/python-pinyin | compares Chinese by its sounds, not by its characters | mozillazg and contributors | MIT |
| FFmpeg with LAME, https://ffmpeg.org | writes the MP3 files | the FFmpeg and LAME developers | LGPL / GPL |

## How the recordings were checked

A program did it, not a person with headphones: what the recogniser heard had to be the text (at most one word in twenty may differ, in short lines none), the pace, the pitch and the likeness to the reference had to be those of this voice, and there had to be no clipping, no click, no cut-off word and no noise. A recording that failed was spoken again, up to six times (very short lines up to twelve), and so was one with a single word out of place; the best one was kept. Two questions are put separately. A building's name and nothing else is too little to guess at freely: there the recogniser has to say which of all our short lines it hears, and the right one has to be well ahead of the next. (Such short lines, and greetings like "Hey", are also said in front of a sentence and cut off there: on its own a single word comes out shrill or strange.) And a Chinese character with two readings (行, 长, 供 …), or an English word like "read" or "live", looks the same in writing however it was read: there it is asked again, with a character or a spelling in its place that can only be read in one way; where that leaves a doubt, the same voice says the sentence twice more, once with each of these, and the recording is held against the two. Some seventy places turned out to be read wrongly and were spoken again. At the end finished files were taken at random and heard once more, from the visitor's side: the name of the file, the words and the voice had to belong together.

This finds wrong and missing words and broken sound. It does not find every wrong tone of a Chinese syllable, a stress in the wrong place, or a name that people on the campus say differently, and how natural a line sounds only a person can tell: whoever hears something that is not right is asked to tell us, and it can be put right in `tools/voice/say.json`.
