$ErrorActionPreference = "Stop"

$pythonCommand = Get-Command python -ErrorAction Stop
$python = $pythonCommand.Source
$sparkHome = (& $python -c "import pyspark; print(pyspark.__path__[0])").Trim()
$jars = Join-Path $sparkHome "jars"
$classes = Join-Path $PSScriptRoot "classes"
$jar = Join-Path $PSScriptRoot "windows-localfs.jar"

New-Item -ItemType Directory -Force -Path $classes | Out-Null

& javac -cp (Join-Path $jars "*") -d $classes (Join-Path $PSScriptRoot "WindowsRawLocalFileSystem.java")
if ($LASTEXITCODE -ne 0) {
    throw "No fue posible compilar WindowsRawLocalFileSystem.java."
}
& jar cf $jar -C $classes ecomtech
if ($LASTEXITCODE -ne 0) {
    throw "No fue posible crear windows-localfs.jar."
}

Write-Output "Adaptador Windows compilado en: $jar"
