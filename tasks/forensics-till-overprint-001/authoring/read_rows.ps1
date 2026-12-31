param(
    [Parameter(Mandatory=$true)][string]$Folder,
    [Parameter(Mandatory=$true)][string]$Result
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime]
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
$bridge = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object { $_.Name -eq "AsTask" -and $_.GetParameters().Count -eq 1 -and
        $_.IsGenericMethod -and $_.GetGenericArguments().Count -eq 1 } |
    Select-Object -First 1

function Wait-RowRecognition($Operation, [Type]$Type) {
    $task = $bridge.MakeGenericMethod($Type).Invoke($null, @($Operation))
    $task.GetAwaiter().GetResult()
}

$rows = [ordered]@{}
foreach ($probe in (Get-ChildItem -LiteralPath $Folder -File -Filter '*.png' | Sort-Object Name)) {
    $file = Wait-RowRecognition ([Windows.Storage.StorageFile]::GetFileFromPathAsync($probe.FullName)) ([Windows.Storage.StorageFile])
    $stream = Wait-RowRecognition ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    try {
        $decoder = Wait-RowRecognition ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Wait-RowRecognition ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        try {
            $read = Wait-RowRecognition ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
            $words = $read.Lines | ForEach-Object { $_.Words } | Sort-Object { $_.BoundingRect.X }
            $rows[$probe.BaseName] = (($words | ForEach-Object { $_.Text }) -join '') -replace '[^0-9]', ''
        } finally { $bitmap.Dispose() }
    } finally { $stream.Dispose() }
}
$data = [ordered]@{recognizer=$engine.RecognizerLanguage.LanguageTag; rows=$rows}
[System.IO.File]::WriteAllText($Result, (ConvertTo-Json -InputObject $data -Depth 5), [System.Text.UTF8Encoding]::new($false))
Write-Output "$($engine.RecognizerLanguage.LanguageTag) $($rows.Count) crops"
