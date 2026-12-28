# Recording the storyteller

Every story line is spoken by one of Google's Gemini voices and saved as a small file in `public/assets/voice/`. The app plays a recording only when its words match exactly. A line without one is read by the visitor's browser.

You need a Gemini API key. Put it in a text file **outside this project**, then:

```
$env:GEMINI_KEY_FILE = "C:\somewhere\google-key.txt"      # PowerShell
python scripts/voice/google.py                            # what is missing. Sends nothing
python scripts/voice/google.py record                     # records what is missing
python scripts/voice/google.py cut                        # cuts the saved takes again. Sends nothing
python scripts/voice/google.py fit                        # compares the voice with the filmed pictures
```

- **Voice and feeling** are in `style.json`: which voice, how it tells the story, and a mood for some chapters.
- **Long takes.** Up to 45 lines go into one take, so it sounds like one person telling a story. Short stories share a take.
- **Every word is checked.** Google writes down what it hears with the time of each word. The script compares that with the story and cuts between lines. Names spelled another way ("Konshu") are fine.
- **Daily limit.** On 27 December 2026 the free level allowed 10 takes a day on `gemini-3.8-flash-tts`. `gemini-3.8-flash-lite-tts` has its own allowance and recorded everything in 3 takes.
- Only our own story lines are sent to Google. On the free level Google may use what is sent to improve its products.
- Use Google's stock voices. Never a copy of an actor's voice.
- Changed a line in `stories/`? Run `record` again. To hear other voices first: `python scripts/voice/samples.py FOLDER voice ...`.
