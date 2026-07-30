param(
    [Parameter(Mandatory = $true)]
    [string]$InputMarkdown,

    [Parameter(Mandatory = $true)]
    [string]$OutputDocx
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Escape-XmlText {
    param([AllowEmptyString()][string]$Text)
    return [System.Security.SecurityElement]::Escape($Text)
}

function Clean-MarkdownText {
    param([AllowEmptyString()][string]$Text)
    $clean = $Text -replace '\*\*', ''
    $clean = $clean -replace '(?<!\*)\*([^*\r\n]+)\*(?!\*)', '$1'
    $clean = $clean -replace '`', ''
    $clean = $clean -replace '\[(.*?)\]\((.*?)\)', '$1 ($2)'
    $clean = $clean -replace '<(https?://[^>]+)>', '$1'
    return $clean
}

function New-RunXml {
    param(
        [AllowEmptyString()][string]$Text,
        [int]$Size = 22,
        [bool]$Bold = $false,
        [string]$Font = 'Microsoft YaHei'
    )

    $boldXml = if ($Bold) { '<w:b/><w:bCs/>' } else { '' }
    $safeText = Escape-XmlText (Clean-MarkdownText $Text)
    return "<w:r><w:rPr><w:rFonts w:ascii=`"$Font`" w:hAnsi=`"$Font`" w:eastAsia=`"$Font`"/><w:sz w:val=`"$Size`"/><w:szCs w:val=`"$Size`"/>$boldXml</w:rPr><w:t xml:space=`"preserve`">$safeText</w:t></w:r>"
}

function New-ParagraphXml {
    param(
        [AllowEmptyString()][string]$Text,
        [ValidateSet('Title', 'Heading1', 'Heading2', 'Body', 'Bullet', 'Number', 'Code')]
        [string]$Style = 'Body'
    )

    $settings = switch ($Style) {
        'Title'    { @{ Size = 34; Bold = $true; Before = 0; After = 240; Left = 0; Font = 'Microsoft YaHei' } }
        'Heading1' { @{ Size = 28; Bold = $true; Before = 240; After = 120; Left = 0; Font = 'Microsoft YaHei' } }
        'Heading2' { @{ Size = 24; Bold = $true; Before = 180; After = 80; Left = 0; Font = 'Microsoft YaHei' } }
        'Bullet'   { @{ Size = 21; Bold = $false; Before = 0; After = 60; Left = 420; Font = 'Microsoft YaHei' } }
        'Number'   { @{ Size = 21; Bold = $false; Before = 0; After = 60; Left = 420; Font = 'Microsoft YaHei' } }
        'Code'     { @{ Size = 18; Bold = $false; Before = 0; After = 40; Left = 360; Font = 'Consolas' } }
        default    { @{ Size = 21; Bold = $false; Before = 0; After = 100; Left = 0; Font = 'Microsoft YaHei' } }
    }

    $displayText = switch ($Style) {
        'Bullet' { "$([char]0x2022) $Text" }
        default { $Text }
    }

    $run = New-RunXml -Text $displayText -Size $settings.Size -Bold $settings.Bold -Font $settings.Font
    return "<w:p><w:pPr><w:spacing w:before=`"$($settings.Before)`" w:after=`"$($settings.After)`" w:line=`"330`" w:lineRule=`"auto`"/><w:ind w:left=`"$($settings.Left)`"/><w:jc w:val=`"left`"/></w:pPr>$run</w:p>"
}

function New-TableXml {
    param([string[]]$TableLines)

    $rows = @()
    foreach ($line in $TableLines) {
        $cells = $line.Trim().Trim('|').Split('|') | ForEach-Object { $_.Trim() }
        $isSeparator = $true
        foreach ($cell in $cells) {
            if ($cell -notmatch '^:?-{3,}:?$') {
                $isSeparator = $false
                break
            }
        }
        if (-not $isSeparator) {
            $rows += ,$cells
        }
    }

    if ($rows.Count -eq 0) {
        return ''
    }

    $tableXml = '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders><w:top w:val="single" w:sz="4" w:color="B7C0C8"/><w:left w:val="single" w:sz="4" w:color="B7C0C8"/><w:bottom w:val="single" w:sz="4" w:color="B7C0C8"/><w:right w:val="single" w:sz="4" w:color="B7C0C8"/><w:insideH w:val="single" w:sz="4" w:color="D7DDE2"/><w:insideV w:val="single" w:sz="4" w:color="D7DDE2"/></w:tblBorders><w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>'
    for ($rowIndex = 0; $rowIndex -lt $rows.Count; $rowIndex++) {
        $tableXml += '<w:tr>'
        foreach ($cell in $rows[$rowIndex]) {
            $shade = if ($rowIndex -eq 0) { '<w:shd w:val="clear" w:color="auto" w:fill="DDEBF7"/>' } else { '' }
            $run = New-RunXml -Text $cell -Size 18 -Bold ($rowIndex -eq 0)
            $tableXml += "<w:tc><w:tcPr><w:tcW w:w=`"0`" w:type=`"auto`"/>$shade</w:tcPr><w:p><w:pPr><w:spacing w:after=`"30`"/></w:pPr>$run</w:p></w:tc>"
        }
        $tableXml += '</w:tr>'
    }
    $tableXml += '</w:tbl>'
    return $tableXml
}

$markdownPath = (Resolve-Path -LiteralPath $InputMarkdown).Path
$outputPath = [System.IO.Path]::GetFullPath($OutputDocx)
$outputDirectory = Split-Path -Parent $outputPath
if (-not (Test-Path -LiteralPath $outputDirectory)) {
    New-Item -ItemType Directory -Path $outputDirectory | Out-Null
}

$lines = Get-Content -LiteralPath $markdownPath -Encoding UTF8
$bodyParts = New-Object System.Collections.Generic.List[string]
$inCodeBlock = $false

for ($index = 0; $index -lt $lines.Count; $index++) {
    $line = $lines[$index]

    if ($line -match '^```') {
        $inCodeBlock = -not $inCodeBlock
        continue
    }
    if ($inCodeBlock) {
        $bodyParts.Add((New-ParagraphXml -Text $line -Style Code))
        continue
    }
    if ([string]::IsNullOrWhiteSpace($line)) {
        continue
    }
    if ($line.StartsWith('|')) {
        $tableLines = New-Object System.Collections.Generic.List[string]
        while ($index -lt $lines.Count -and $lines[$index].StartsWith('|')) {
            $tableLines.Add($lines[$index])
            $index++
        }
        $index--
        $bodyParts.Add((New-TableXml -TableLines $tableLines.ToArray()))
        continue
    }
    if ($line -match '^# (.+)$') {
        $bodyParts.Add((New-ParagraphXml -Text $Matches[1] -Style Title))
        continue
    }
    if ($line -match '^## (.+)$') {
        $bodyParts.Add((New-ParagraphXml -Text $Matches[1] -Style Heading1))
        continue
    }
    if ($line -match '^### (.+)$') {
        $bodyParts.Add((New-ParagraphXml -Text $Matches[1] -Style Heading2))
        continue
    }
    if ($line -match '^\s*[-*] (.+)$') {
        $bodyParts.Add((New-ParagraphXml -Text $Matches[1] -Style Bullet))
        continue
    }
    if ($line -match '^\s*(\d+\. .+)$') {
        $bodyParts.Add((New-ParagraphXml -Text $Matches[1] -Style Number))
        continue
    }

    $bodyParts.Add((New-ParagraphXml -Text $line -Style Body))
}

$documentXml = @"
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    $($bodyParts -join "`n")
    <w:sectPr>
      <w:pgSz w:w="11906" w:h="16838"/>
      <w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>
"@

$contentTypes = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>
'@

$rootRelationships = @'
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
'@

if (Test-Path -LiteralPath $outputPath) {
    Remove-Item -LiteralPath $outputPath
}

$stream = [System.IO.File]::Open($outputPath, [System.IO.FileMode]::CreateNew)
try {
    $archive = New-Object System.IO.Compression.ZipArchive($stream, [System.IO.Compression.ZipArchiveMode]::Create, $false)
    try {
        $parts = @{
            '[Content_Types].xml' = $contentTypes
            '_rels/.rels' = $rootRelationships
            'word/document.xml' = $documentXml
        }
        foreach ($partName in $parts.Keys) {
            $entry = $archive.CreateEntry($partName)
            $entryStream = $entry.Open()
            try {
                $writer = New-Object System.IO.StreamWriter($entryStream, (New-Object System.Text.UTF8Encoding($false)))
                try {
                    $writer.Write($parts[$partName])
                }
                finally {
                    $writer.Dispose()
                }
            }
            finally {
                $entryStream.Dispose()
            }
        }
    }
    finally {
        $archive.Dispose()
    }
}
finally {
    $stream.Dispose()
}

Write-Output $outputPath
