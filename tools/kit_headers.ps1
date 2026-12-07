# The vintage SDK ships DOS text files. GCC rejects the trailing control-Z markers.
$ErrorActionPreference='Stop'
foreach($name in 'bup','cdc','gfs'){
    $bytes=[IO.File]::ReadAllBytes("../../Compiler/SGL_302j/INC/SEGA_$name.H")
    $length=$bytes.Length
    while($length -gt 0 -and $bytes[$length-1] -in 0,10,13,26){$length--}
    $source=[Text.Encoding]::GetEncoding(28591).GetString($bytes,0,$length)
    if($name -eq 'gfs'){$source=$source.Replace('"sega_cdc.h"','"cdc.h"')}
    [IO.File]::WriteAllText("build/$name.h",$source+[Environment]::NewLine,[Text.Encoding]::GetEncoding(28591))
}

# Generate the runtime size from the very bytes staged on the disc.
$terrain=[IO.File]::ReadAllBytes('assets/groundglass-ground.bin')
if($terrain.Length -le 0 -or $terrain.Length -gt 0x3e000){
    throw 'Terrain exceeds its low-RAM reservation (or is empty)'
}
[IO.File]::WriteAllBytes('build/disc/TERRAIN.BIN',$terrain)
[IO.File]::WriteAllText('build/terrain_size.h',("#define TERRAIN_BYTES {0}`n" -f $terrain.Length),[Text.Encoding]::ASCII)
