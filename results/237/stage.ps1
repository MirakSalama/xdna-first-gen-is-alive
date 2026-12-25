param([Parameter(Mandatory)][string]$Source)
$ErrorActionPreference='Stop'
$pin=Get-Content pins.json -Raw|ConvertFrom-Json
if($pin.Count -ne 12){throw 'Expected twelve files'}
$root=New-Item -Type Directory 'private-bundle'
foreach($m in $pin){
 $f=Join-Path $Source $m.File
 if($m.File -ne (Split-Path $f -Leaf) -or (Get-Item $f).Length -ne $m.Bytes){throw $m.File}
 Copy-Item -LiteralPath $f -Destination $root
 if((Get-FileHash "$root/$($m.File)").Hash -ne $m.Hash){throw "Mismatched $($m.File)"}
}
'Validated isolated bundle'
