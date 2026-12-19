# Voiceover

Ask which voice: gender, age, accent, energy. Offer two or three candidates
that suit the tone and speak the language natively, with previews. Tell the
user that generation spends their ElevenLabs credits, and how many characters
the script has.

Record the whole script as **one take**, so the delivery carries from beat to
beat. `build` cuts it in the silences between the lines and spaces it out.

## With an API key

The user sets `ELEVENLABS_API_KEY` in the environment, or through the agent's
own secret prompt if it has one.

```
REEL voices --language da
REEL voice <dir> --voice-id <id>            # --model eleven_v4 is the default
```

This writes `voiceover.mp3` and `words.json` to `assets/audio/`, and sets them
in `reel.json`. If the take comes back without timestamps, transcribe it as
below. Each `voice` run spends credits again.

## With an MCP server, or the user's own recording

1. Generate the lines as one text with a blank line between beats, or take the
   user's file. Save it in `assets/audio/`.
2. Transcribe it with word timestamps (ElevenLabs Scribe, or any tool that has
   them). Save as `assets/audio/words.json`: `[{"text": "Good", "start": 0.0, "end": 0.21}, ...]`,
   one entry per word of the script, in seconds. Correct the spelling to match
   the script; keep the times.
   Transcribe the saved file, uploaded as a file. Given its own generated take,
   ElevenLabs returns the script with rough times, which can clip a word.
3. Set it in `reel.json`:
   `"voice": {"file": "assets/audio/voiceover.mp3", "words": "assets/audio/words.json"}`

`build` stops if the recording and the script differ, and names the word.

## Direction

`data-voice` may add tags such as `[warm]` or `[short pause]` to `data-say`,
but no other words. For a name that is mispronounced, use a pronunciation
dictionary or respell it for the recording only, through the MCP route, and
put the real spelling in `words.json`.

Changing a line afterwards needs a new take. Say so before changing it.

## Level

The mix is set to -14 LUFS with peaks under -1.5 dB. Music at 0.1 to 0.2 sits
under a voice; without a voice use 0.8 to 1.
