$ErrorActionPreference='Stop'
if(!$env:IRON_HOME){$env:IRON_HOME=(Resolve-Path "$PSScriptRoot/../../cache/iron").Path}
$t=$env:IRON_HOME
$site="$t/mlir-aie/ironenv/Lib/site-packages"
$env:MLIR_AIE_INSTALL_DIR="$site/mlir_aie"
$env:PEANO_INSTALL_DIR="$site/llvm-aie"
$env:XRT_ROOT="$t/xrt_sdk/xrt"
$env:PYTHONPATH="$site;$site/mlir_aie/python;$env:XRT_ROOT/python"
$env:PATH="$t/python313;$t/python313/Library/bin;$env:MLIR_AIE_INSTALL_DIR/bin;$env:MLIR_AIE_INSTALL_DIR/lib;$env:XRT_ROOT;$env:XRT_ROOT/lib;$env:SystemRoot/System32/AMD;$env:PATH"
$env:NPU_CACHE_HOME=Join-Path ([IO.Path]::GetFullPath("$t/../../..")) ('cache-npu-experiments/'+(Split-Path (Get-Location) -Leaf))
$env:NPU2='0'
$env:OPENBLAS_NUM_THREADS='1'
$py="$t/python313/python.exe"
function Enable-Compiler {
 $v=Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio/Installer/vswhere.exe'
 $dev=& $v -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -find 'Common7/Tools/Launch-VsDevShell.ps1'|Select-Object -First 1
 & $dev -Arch amd64 -HostArch amd64 -SkipAutomaticLocation|Out-Null
}


if($env:PHX_CACHE){$env:NPU_CACHE_HOME=$env:PHX_CACHE}
