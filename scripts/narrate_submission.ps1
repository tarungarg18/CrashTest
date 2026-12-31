$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$root=Split-Path -Parent $PSScriptRoot
$audioDir=Join-Path $root 'tmp/submission-video/audio'
New-Item -ItemType Directory -Path $audioDir -Force | Out-Null
$scenes=Get-Content (Join-Path $root 'submission/GHCI-Round2/video-scenes.json') -Raw -Encoding utf8 | ConvertFrom-Json
$voice=New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice.SelectVoice('Microsoft David Desktop');$voice.Rate=0;$voice.Volume=100
try {
  for($i=0;$i -lt $scenes.Count;$i++) {
    $file=Join-Path $audioDir ('scene-'+$i+'.wav')
    $voice.SetOutputToWaveFile($file);$voice.Speak($scenes[$i].text);$voice.SetOutputToNull()
  }
} finally {$voice.Dispose()}
Write-Output 'Seven Windows synthetic narration files generated; no music or external audio service.'
