param([Parameter(Mandatory)][string]$Core,[Parameter(Mandatory)][string[]]$Roots)
$ErrorActionPreference='Stop'
$qa="$Core/qa"
$f=Get-Content freeze.json -Raw|ConvertFrom-Json
if((Get-FileHash protocol.json).Hash -ne $f.protocol -or (Get-FileHash "$qa/production/rc12/phoenix-core.exe").Hash -ne $f.build){throw 'Freeze mismatch'}
$known=(Get-Content "$qa/scheduler/freeze.json" -Raw|ConvertFrom-Json).known
$prior=(Get-Content "$qa/production/rc12-20*/qwen2.jsonl" -First 1|ConvertFrom-Json).sha
if($prior -in $known -or !$prior -or $known.Count -ne 6){throw 'Control invalid'}
$set=@{}
$rows=foreach($r in $Roots){
 if(!(Test-Path $r)){continue}
 foreach($item in (& rg --no-ignore --hidden --files $r -g '*.gguf' -g '!.git')){
  $m=Get-Item -LiteralPath $item
  if($m.Length -lt 1024 -or $m.Length -gt 1500000000){continue}
  $hash=(Get-FileHash -LiteralPath $m.FullName).Hash.ToLower()
  if($set.ContainsKey($hash)){continue}
  $set[$hash]=$true
  $s=if($hash -in $known){'scheduler control'}elseif($hash -eq $prior){'prior holdout'}else{
   $a=& "$qa/production/rc12/phoenix-core.exe" catalog $m.FullName 2>$null
   if($LASTEXITCODE){'catalog rejected'}elseif(($a|ConvertFrom-Json).schedule.arch -in 'qwen2','llama'){'review provenance'}else{'outside graph'}
  }
  [pscustomobject]@{sha=$hash;bytes=$m.Length;decision=$s}
 }
}
if(@($rows|Where-Object decision -eq 'scheduler control').Count -ne 6 -or $prior -notin $rows.sha){throw 'Coverage failure'}
$rows|ConvertTo-Json|Set-Content inventory.json
$rows|Group-Object decision|Select-Object Name,Count
