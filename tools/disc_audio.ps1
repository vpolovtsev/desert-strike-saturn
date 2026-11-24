$ErrorActionPreference='Stop'
# build.cmd remains usable without the optional development harness.
$tracks=@('02-last-light','03-copperline','04-procession','05-the-marrow','06-standard-raised','07-the-long-dark','08-event-horizon')
$cue=@('FILE "game.iso" BINARY','  TRACK 01 MODE1/2048','    INDEX 01 00:00:00')
foreach($track in $tracks){
    $filename="$track.wav"
    $source=Get-Item -LiteralPath "assets/music/$filename"
    $copy="build/$filename"
    if(!(Test-Path -LiteralPath $copy) -or $source.LastWriteTimeUtc -ne (Get-Item $copy).LastWriteTimeUtc){Copy-Item -LiteralPath $source.FullName -Destination $copy -Force}
    $cue+='FILE "'+$filename+'" WAVE'
    $cue+='  TRACK '+$track.Substring(0,2)+' AUDIO'
    if($track -eq $tracks[0]){$cue+='    PREGAP 00:02:00'}
    $cue+='    INDEX 01 00:00:00'
}
Set-Content build/game.cue $cue -Encoding ascii
