param([switch]$Build)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 . ./env.ps1
 foreach($item in @($py,"$site/mlir_aie","$env:PEANO_INSTALL_DIR/bin/clang.exe","$env:XRT_ROOT/python/pyxrt.pyd","$env:SystemRoot/System32/AMD/xrt-smi.exe")){
  if(!(Test-Path -LiteralPath $item)){throw "Missing prerequisite $item. Check IRON_HOME. No fallback."}
 }
 if($Build){
  if($env:NPU_CACHE_HOME -match '\s'){throw 'Set a writable space-free PHX_CACHE path'}
  Enable-Compiler
  & $py -B build.py
  if($LASTEXITCODE){throw 'Build failed'}
 }
 & $py -B check.py
 if($LASTEXITCODE){throw 'XRT test failed. No fallback.'}
} finally {Pop-Location}
