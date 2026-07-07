import asyncio
import os
import subprocess
import tempfile

import pyttsx3

from config import (
    EDGE_VOICE,
    TTS_ENGINE,
    VOICE_POWERSHELL_RATE,
    VOICE_PREFERRED_LOCALES,
    VOICE_PREFERRED_NAMES,
    VOICE_RATE,
    VOICE_VOLUME,
)

try:
    import edge_tts
except ImportError:
    edge_tts = None


MALE_VOICE_HINTS = ("george", "david", "pablo", "jorge", "mark", "richard", "alvaro", "ryan")
FEMALE_VOICE_HINTS = ("helena", "zira", "hazel", "sabina", "laura", "elvira")


def _score_voice(name, voice_id):
    combined = f"{name} {voice_id}".lower()
    score = 0

    for preferred in VOICE_PREFERRED_NAMES:
        if preferred.lower() in combined:
            score += 10

    for locale in VOICE_PREFERRED_LOCALES:
        token = locale.lower().replace("-", "_")
        if token in combined or locale.lower() in combined:
            score += 5

    if any(hint in combined for hint in MALE_VOICE_HINTS):
        score += 3

    if any(hint in combined for hint in FEMALE_VOICE_HINTS):
        score -= 2

    return score


def select_pyttsx3_voice(engine):
    voices = engine.getProperty("voices")
    if not voices:
        return None, None

    ranked = sorted(
        (
            (_score_voice(voice.name or "", voice.id or ""), voice)
            for voice in voices
        ),
        key=lambda item: item[0],
        reverse=True,
    )
    best_score, best_voice = ranked[0]
    if best_score <= 0:
        return voices[0], voices[0].name
    return best_voice, best_voice.name


def select_powershell_voice_name():
    script = """
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$preferred = @('{names}')
$voices = @()
foreach ($installed in $s.GetInstalledVoices()) {{
    $info = $installed.VoiceInfo
    $voices += [PSCustomObject]@{{
        Name = $info.Name
        Culture = $info.Culture.Name
    }}
}}
$best = $null
$bestScore = -1
foreach ($voice in $voices) {{
    $score = 0
    $name = $voice.Name.ToLower()
    $culture = $voice.Culture.ToLower()
    foreach ($pref in $preferred) {{
        if ($name.Contains($pref.ToLower())) {{ $score += 10 }}
    }}
    foreach ($locale in @('{locales}')) {{
        if ($culture -eq $locale.ToLower()) {{ $score += 5 }}
    }}
    if ($name -match 'george|david|pablo|jorge|mark|richard') {{ $score += 3 }}
    if ($name -match 'helena|zira|hazel|sabina|laura') {{ $score -= 2 }}
    if ($score -gt $bestScore) {{
        $bestScore = $score
        $best = $voice.Name
    }}
}}
if ($null -eq $best -and $voices.Count -gt 0) {{
    $best = $voices[0].Name
}}
$best
""".format(
        names="','".join(VOICE_PREFERRED_NAMES),
        locales="','".join(VOICE_PREFERRED_LOCALES),
    )

    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        capture_output=True,
        text=True,
        check=False,
    )
    voice_name = result.stdout.strip()
    return voice_name or None


class PowerShellSpeaker:
    def __init__(self, rate=0, voice_name=None):
        self.rate = rate
        self.voice_name = voice_name or select_powershell_voice_name()

    def say(self, text):
        env = os.environ.copy()
        env["JARVIS_SPEECH_TEXT"] = text
        env["JARVIS_SPEECH_RATE"] = str(self.rate)
        env["JARVIS_SPEECH_VOICE"] = self.voice_name or ""

        command = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.Rate = [int]$env:JARVIS_SPEECH_RATE; "
            "if ($env:JARVIS_SPEECH_VOICE) { "
            "$s.SelectVoice($env:JARVIS_SPEECH_VOICE) }; "
            "$s.Speak($env:JARVIS_SPEECH_TEXT)"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            env=env,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def runAndWait(self):
        return None


class EdgeSpeaker:
    def __init__(self, voice=EDGE_VOICE):
        self.voice = voice

    def say(self, text):
        asyncio.run(self._speak_async(text))

    def runAndWait(self):
        return None

    async def _speak_async(self, text):
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
            temp_path = temp_file.name

        try:
            communicate = edge_tts.Communicate(text, self.voice)
            await communicate.save(temp_path)
            self._play_mp3(temp_path)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def _play_mp3(self, path):
        normalized = path.replace("\\", "/")
        command = (
            "$player = New-Object System.Windows.Media.MediaPlayer; "
            f"$player.Open([uri]::new('file:///{normalized}')); "
            "$player.Play(); "
            "while ($player.NaturalDuration.HasTimeSpan -eq $false) { "
            "Start-Sleep -Milliseconds 100 }; "
            "while ($player.Position -lt $player.NaturalDuration.TimeSpan) { "
            "Start-Sleep -Milliseconds 100 }"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


class JarvisSpeaker:
    def __init__(self):
        self.backend_name = "unknown"
        self.voice_name = "desconocida"
        self._speaker = self._build_speaker()

    def _build_speaker(self):
        if TTS_ENGINE in {"edge", "auto"} and edge_tts is not None:
            speaker = EdgeSpeaker()
            self.backend_name = "edge-tts"
            self.voice_name = EDGE_VOICE
            return speaker

        try:
            speaker = pyttsx3.init()
            speaker.setProperty("rate", VOICE_RATE)
            speaker.setProperty("volume", VOICE_VOLUME)
            selected_voice, selected_name = select_pyttsx3_voice(speaker)
            if selected_voice is not None:
                speaker.setProperty("voice", selected_voice.id)
            self.backend_name = "pyttsx3"
            self.voice_name = selected_name or "predeterminada"
            return speaker
        except Exception:
            voice_name = select_powershell_voice_name()
            speaker = PowerShellSpeaker(
                rate=VOICE_POWERSHELL_RATE,
                voice_name=voice_name,
            )
            self.backend_name = "powershell"
            self.voice_name = voice_name or "predeterminada"
            return speaker

    def say(self, text):
        if not text:
            return
        self._speaker.say(text)

    def runAndWait(self):
        self._speaker.runAndWait()

    def describe(self):
        return f"{self.backend_name} ({self.voice_name})"