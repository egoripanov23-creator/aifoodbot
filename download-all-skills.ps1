# Скрипт для скачивания всех скиллов с opencodeskills.dev
# Использование: .\download-all-skills.ps1
# Можно прерывать и запускать повторно — уже скачанные пропускаются.

$ErrorActionPreference = "Continue"
$ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
$base = "https://opencodeskills.dev/downloads"
$skillsDir = "$env:USERPROFILE\.config\opencode\skills"
$htmlFile = "C:\Users\qwe13\.local\share\opencode\tool-output\tool_20187a1a1001YeMADgN6buES1Q"

# Читаем HTML и извлекаем все уникальные скиллы
$html = Get-Content $htmlFile -Raw
$matches = [regex]::Matches($html, '/downloads/([a-z0-9-]+)/([a-z0-9-]+)\.zip')
$allSkills = @()
$seen = @{}
foreach ($m in $matches) {
    $cat = $m.Groups[1].Value
    $name = $m.Groups[2].Value
    $key = "$cat/$name"
    if (-not $seen.ContainsKey($key)) {
        $seen[$key] = $true
        $allSkills += @{cat=$cat; name=$name}
    }
}

Write-Host "Всего скиллов на странице: $($allSkills.Count)"

# Фильтруем уже установленные
$installed = Get-ChildItem $skillsDir -Directory -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name
$toDownload = $allSkills | Where-Object { $installed -notcontains $_.name }
Write-Host "Уже установлено: $($installed.Count)"
Write-Host "К скачиванию: $($toDownload.Count)"
Write-Host ""

$ok = 0; $fail = 0; $skip = 0
$startTime = Get-Date

foreach ($s in $toDownload) {
    $dir = "$skillsDir\$($s.name)"
    $zip = "$env:TEMP\$($s.name).zip"
    $url = "$base/$($s.cat)/$($s.name).zip"

    # Пропускаем, если папка уже есть и не пуста
    if (Test-Path "$dir\SKILL.md") {
        $skip++
        continue
    }

    New-Item -ItemType Directory -Force -Path $dir | Out-Null

    try {
        curl.exe -fsSL -A "$ua" $url -o $zip 2>$null
        if (Test-Path $zip) {
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            [System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $dir)
            Remove-Item $zip
            $ok++
            Write-Host "[$ok+$fail/$($toDownload.Count)] OK: $($s.name)"
        } else {
            $fail++
            Write-Host "[$ok+$fail/$($toDownload.Count)] FAIL: $($s.name) (no file)"
        }
    } catch {
        $fail++
        Write-Host "[$ok+$fail/$($toDownload.Count)] FAIL: $($s.name) - $($_.Exception.Message)"
    }

    # Показываем прогресс каждые 10
    $total = $ok + $fail
    if ($total % 10 -eq 0) {
        $elapsed = (Get-Date) - $startTime
        $rate = $total / $elapsed.TotalMinutes
        $remaining = ($toDownload.Count - $total) / $rate
        $rateR = [math]::Round($rate, 1)
        $remR = [math]::Round($remaining, 1)
        Write-Host "  Прогресс: $total/$($toDownload.Count), скорость: $rateR/мин, осталось ~$remR мин"
    }
}

$elapsed = (Get-Date) - $startTime
Write-Host ""
Write-Host "=== DONE ==="
Write-Host "Downloaded: $ok, Failed: $fail, Skipped: $skip"
$mins = [math]::Round($elapsed.TotalMinutes, 1)
Write-Host ("Vremya: " + $mins + " min")