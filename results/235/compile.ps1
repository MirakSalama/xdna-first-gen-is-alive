param([int]$N=7680,[int]$Bits=4,[ValidateSet(16)][int]$Tiles=16)
$ErrorActionPreference='Stop'
. ./env.ps1
Enable-Compiler
$run="n$N-w$Bits"
$null=New-Item -Type Directory -Force $run
$env:NPU_CACHE_HOME="$env:NPU_CACHE_HOME/$run"
Push-Location $run
try{
 Copy-Item ../stream.cc,../design.py .
 & $py -B design.py $Bits $N $Tiles *> "$Tiles.log"
 if($LASTEXITCODE){Get-Content "$Tiles.log" -Tail 9;throw 'design failed'}
 "$run $Tiles verified"
}finally{Pop-Location}
