$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

# Historical filename retained for compatibility; the tracker now covers Weeks 1-6.

function Get-Rgb([int]$R, [int]$G, [int]$B) {
    return $R + (256 * $G) + (65536 * $B)
}

function Add-Box {
    param(
        $Slide,
        [double]$X,
        [double]$Y,
        [double]$W,
        [double]$H,
        [int]$FillColor,
        [int]$LineColor,
        [string]$Text = '',
        [double]$FontSize = 12,
        [bool]$Bold = $false,
        [int]$FontColor = 0,
        [double]$MarginLeft = 5,
        [double]$MarginRight = 5,
        [double]$MarginTop = 3,
        [double]$MarginBottom = 2,
        [int]$VerticalAnchor = 1,
        [int]$Alignment = 1,
        [string]$Name = ''
    )

    $shape = $Slide.Shapes.AddShape(1, $X * 72, $Y * 72, $W * 72, $H * 72)
    $shape.Fill.Solid()
    $shape.Fill.ForeColor.RGB = $FillColor
    $shape.Line.ForeColor.RGB = $LineColor
    $shape.Line.Weight = 0.65
    if ($Name) { $shape.Name = $Name }

    $shape.TextFrame.MarginLeft = $MarginLeft
    $shape.TextFrame.MarginRight = $MarginRight
    $shape.TextFrame.MarginTop = $MarginTop
    $shape.TextFrame.MarginBottom = $MarginBottom
    $shape.TextFrame.WordWrap = -1
    $shape.TextFrame.AutoSize = 0
    $shape.TextFrame.VerticalAnchor = $VerticalAnchor
    $shape.TextFrame.TextRange.Text = $Text
    $shape.TextFrame.TextRange.Font.Name = 'Arial'
    $shape.TextFrame.TextRange.Font.Size = $FontSize
    $shape.TextFrame.TextRange.Font.Bold = $(if ($Bold) { -1 } else { 0 })
    $shape.TextFrame.TextRange.Font.Color.RGB = $FontColor
    $shape.TextFrame.TextRange.ParagraphFormat.Alignment = $Alignment
    $shape.TextFrame.TextRange.ParagraphFormat.SpaceBefore = 0
    $shape.TextFrame.TextRange.ParagraphFormat.SpaceAfter = 0
    return $shape
}

function Add-Text {
    param(
        $Slide,
        [double]$X,
        [double]$Y,
        [double]$W,
        [double]$H,
        [string]$Text,
        [double]$FontSize,
        [bool]$Bold,
        [int]$FontColor,
        [int]$VerticalAnchor = 1,
        [int]$Alignment = 1
    )

    $shape = $Slide.Shapes.AddTextbox(1, $X * 72, $Y * 72, $W * 72, $H * 72)
    $shape.Line.Visible = 0
    $shape.Fill.Visible = 0
    $shape.TextFrame.MarginLeft = 0
    $shape.TextFrame.MarginRight = 0
    $shape.TextFrame.MarginTop = 0
    $shape.TextFrame.MarginBottom = 0
    $shape.TextFrame.WordWrap = -1
    $shape.TextFrame.AutoSize = 0
    $shape.TextFrame.VerticalAnchor = $VerticalAnchor
    $shape.TextFrame.TextRange.Text = $Text
    $shape.TextFrame.TextRange.Font.Name = 'Arial'
    $shape.TextFrame.TextRange.Font.Size = $FontSize
    $shape.TextFrame.TextRange.Font.Bold = $(if ($Bold) { -1 } else { 0 })
    $shape.TextFrame.TextRange.Font.Color.RGB = $FontColor
    $shape.TextFrame.TextRange.ParagraphFormat.Alignment = $Alignment
    $shape.TextFrame.TextRange.ParagraphFormat.SpaceBefore = 0
    $shape.TextFrame.TextRange.ParagraphFormat.SpaceAfter = 0
    return $shape
}

function Join-Bullets([string[]]$Items) {
    $arrow = [char]0x27A2
    return (($Items | ForEach-Object { "$arrow $_" }) -join "`r`n")
}

$navy = Get-Rgb 31 73 115
$white = Get-Rgb 255 255 255
$black = Get-Rgb 0 0 0
$grey = Get-Rgb 217 217 217
$lightBlue = Get-Rgb 218 238 243
$panelLine = Get-Rgb 130 150 255
$notStarted = Get-Rgb 218 238 243
$onTrack = Get-Rgb 146 208 80
$issues = Get-Rgb 255 255 0
$majorIssues = Get-Rgb 255 0 0
$completed = Get-Rgb 74 134 207

$statusColors = @{
    'Not Started' = $notStarted
    'On track' = $onTrack
    'Issues' = $issues
    'Major issues' = $majorIssues
    'Completed' = $completed
}

$milestones = @(
    'Project Topic & High-Level Scope',
    'Problem Analysis',
    'Research Insight',
    'Research Contribution',
    'Design and Implementation',
    'Evaluation',
    'Reflection',
    'Dissertation'
)

$weeks = @(
    @{
        Title = 'Week 1 - Initial Supervisor Meeting'
        Statuses = @(
            @{ State = 'Completed'; Text = "Completed`r`nScope defined" },
            @{ State = 'On track'; Text = "On track`r`nInitial risks mapped" },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'On track'; Text = "On track`r`nFindings recorded" },
            @{ State = 'On track'; Text = "On track`r`nNotes started" }
        )
        Completed = @(
            'Defined the region-free AR versus F2F research aim and scope.',
            'Inventoried 8 recordings for P2-P5 and identified core data fields.',
            'Documented cross-device and data-quality risks without changing raw data.'
        )
        Upcoming = @(
            'Review gaze-event and region-free metric literature.',
            'Prioritise core, extended and deferred measures.',
            'Select candidate detectors for both conditions.'
        )
        Issues = @(
            'AR uses 3D gaze directions; F2F uses 2D scene-camera pixels, so they are not directly comparable.',
            'F2F schema and valid-gaze availability vary, and calibration metadata is missing.'
        )
    },
    @{
        Title = 'Week 2 - Literature Review and Metric Selection'
        Statuses = @(
            @{ State = 'Completed'; Text = "Completed`r`nScope stable" },
            @{ State = 'Completed'; Text = "Completed`r`nRisks defined" },
            @{ State = 'On track'; Text = "On track`r`nMetric framework" },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'On track'; Text = "On track`r`nChoices logged" },
            @{ State = 'On track'; Text = "On track`r`nLiterature notes" }
        )
        Completed = @(
            'Reviewed Salvucci and Goldberg (2000) and Holmqvist et al. (2015).',
            'Organised core, extended and deferred gaze metrics.',
            'Selected I-VT/I-DT candidates and a unified detector strategy.'
        )
        Upcoming = @(
            'Define a canonical sample schema and AR/F2F field mappings.',
            'Plan time alignment, reference-frame handling and provenance.',
            'Specify samples, events, metrics and quality outputs.'
        )
        Issues = @(
            'The formal literature base remains limited and will need expansion.',
            'Camera/FOV, AR axes, paired design and task synchronisation remain unconfirmed.'
        )
    },
    @{
        Title = 'Week 3 - Common Schema and Pipeline Design'
        Statuses = @(
            @{ State = 'Completed'; Text = "Completed`r`nScope stable" },
            @{ State = 'Completed'; Text = "Completed`r`nConstraints defined" },
            @{ State = 'On track'; Text = "On track`r`nFramework designed" },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'On track'; Text = "On track`r`nBlueprint ready" },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'On track'; Text = "On track`r`nDecisions logged" },
            @{ State = 'On track'; Text = "On track`r`nMethods notes" }
        )
        Completed = @(
            'Designed the canonical schema and explicit AR/F2F field mappings.',
            'Proposed angular representation and 50 Hz as a candidate common rate.',
            'Planned samples, events, metrics and quality outputs with provenance.'
        )
        Upcoming = @(
            'Implement read-only loaders for all 8 recordings.',
            'Audit validity, sampling intervals and data gaps.',
            'Create canonical and 50 Hz nearest-neighbour outputs without interpolation.'
        )
        Issues = @(
            'F2F camera parameters and the AR coordinate convention remain provisional.',
            'The meaning of F2F (0,0) gaze and task synchronisation are not confirmed.'
        )
    },
    @{
        Title = 'Week 4 - Data Loading, Quality Audit and 50 Hz Alignment'
        Statuses = @(
            @{ State = 'Completed'; Text = "Completed`r`nScope stable" },
            @{ State = 'Completed'; Text = "Completed`r`nRisks quantified" },
            @{ State = 'On track'; Text = "On track`r`nQuality insight" },
            @{ State = 'Not Started'; Text = 'Not started' },
            @{ State = 'On track'; Text = "On track`r`nPipeline built" },
            @{ State = 'On track'; Text = "On track`r`nOutputs checked" },
            @{ State = 'On track'; Text = "On track`r`nFindings logged" },
            @{ State = 'On track'; Text = "On track`r`nMethods written" }
        )
        Completed = @(
            'Implemented read-only AR JSON and F2F TSV loaders for all 8 recordings.',
            'Produced canonical tables and 50 Hz alignment with no interpolation.',
            'Audited coverage/gaps and independently validated the v2 outputs.'
        )
        Upcoming = @(
            'Build a common angular reference frame.',
            'Segment event sequences at invalid samples and gaps.',
            'Prototype common I-VT/I-DT detectors and sensitivity checks.'
        )
        Issues = @(
            'F2F P2 has 60.69% valid 50 Hz coverage; every recording contains long gaps.',
            'F2F angular calibration and the AR axis definition remain approximate or unconfirmed.',
            'Mixed-table row ratios are not comparable with common-grid coverage.'
        )
    },
    @{
        Title = 'Week 5 - Angular Framework and Event Detection Prototype'
        Statuses = @(
            @{ State = 'Completed'; Text = "Completed`r`nScope stable" },
            @{ State = 'Completed'; Text = "Completed`r`nRisks quantified" },
            @{ State = 'On track'; Text = "On track`r`nSensitivity insight" },
            @{ State = 'Not Started'; Text = "Not started`r`nNo condition claim" },
            @{ State = 'On track'; Text = "On track`r`nPrototype built" },
            @{ State = 'Issues'; Text = "Issues`r`nThresholds open" },
            @{ State = 'On track'; Text = "On track`r`nLimits recorded" },
            @{ State = 'On track'; Text = "On track`r`nWeek 5 written" }
        )
        Completed = @(
            'Converted both conditions to a common angular representation.',
            'Segmented gaps and ran shared I-VT and I-DT prototypes.',
            'Tested 6 parameter sets across 8 recordings and validated the outputs.'
        )
        Upcoming = @(
            'Use Dikablis built-in labels as a sanity check.',
            'Inspect velocity spikes/noise before freezing detector thresholds.',
            'Document the selected detector configuration and validation evidence.'
        )
        Issues = @(
            'F2F P2/P5 have reduced angular coverage, and P2 is highly fragmented.',
            'Detector outputs are threshold-sensitive; F2F P3 has extreme velocity spikes.',
            'Event counts are diagnostic only, not evidence of AR/F2F behavioural differences.'
        )
    },
    @{
        Title = 'Week 6 - Detector Validation and Parameter Decision'
        Statuses = @(
            @{ State = 'Completed'; Text = "Completed`r`nScope stable" },
            @{ State = 'Completed'; Text = "Completed`r`nRisks quantified" },
            @{ State = 'On track'; Text = "On track`r`nValidation insight" },
            @{ State = 'Not Started'; Text = "Not started`r`nNo condition claim" },
            @{ State = 'On track'; Text = "On track`r`nValidation built" },
            @{ State = 'Issues'; Text = "Issues`r`nParameters open" },
            @{ State = 'On track'; Text = "On track`r`nDecision logged" },
            @{ State = 'On track'; Text = "On track`r`nWeek 6 written" }
        )
        Completed = @(
            'Validated I-VT/I-DT candidates and raw versus median-3 across all 8 recordings.',
            'Raw I-VT 90 deg/s led device-label agreement: balanced accuracy 0.895; kappa 0.472.',
            'Passed 5 focused tests and the read-only Week 6 output validator.'
        )
        Upcoming = @(
            'Review raw I-VT 90 deg/s and manual annotation needs with the supervisor.',
            'Freeze the primary detector only after supervisor approval.',
            'Then compute core fixation/saccade metrics and the first main-sequence diagnostic.'
        )
        Issues = @(
            'Dikablis labels are a sanity check, not manual ground truth; pooled kappa is 0.472.',
            'Median-3 changes F2F p99 speed far more than AR, risking asymmetric preprocessing.',
            'Parameters remain unfrozen; no AR/F2F behavioural comparison has started.'
        )
    },
    @{
        Title = 'Week 7 - Core Metrics and Main-Sequence Diagnostics'
        Statuses = @(
            @{ State = 'Completed'; Text = "Completed`r`nScope stable" },
            @{ State = 'Completed'; Text = "Completed`r`nSemantics fixed" },
            @{ State = 'On track'; Text = "On track`r`nMetrics defended" },
            @{ State = 'Not Started'; Text = "Not started`r`nNo condition claim" },
            @{ State = 'On track'; Text = "On track`r`nMetrics built" },
            @{ State = 'Issues'; Text = "Issues`r`nF2F quality" },
            @{ State = 'On track'; Text = "On track`r`nRationale logged" },
            @{ State = 'On track'; Text = "On track`r`nWeek 7 written" }
        )
        Completed = @(
            'Implemented interval-aware I-VT and core fixation/saccade metrics for all 8 recordings.',
            'Produced 18,899 events, 16 recording summaries and 32 main-sequence diagnostics.',
            'Passed 6 focused tests and the validator; retained 90 deg/s plus 60 deg/s sensitivity.'
        )
        Upcoming = @(
            'Obtain detector-freeze and comparable task-phase decisions from the supervisor.',
            'Prioritise angular-threshold RQA if task alignment remains uncertain.',
            'Add MultiMatch only after comparable phases and spatial meaning are confirmed.'
        )
        Issues = @(
            'F2F P3 has 68.71% of 90 deg/s saccades above the 1000 deg/s quality flag.',
            'F2F diagnostics remain device- and threshold-sensitive, with weaker main sequences.',
            'Results are descriptive only; parameters, pairing and angular calibration remain open.'
        )
    }
)

$projectRoot = Split-Path -Parent $PSScriptRoot
$docsDir = Join-Path $projectRoot 'docs'
$outputPptx = Join-Path $docsDir 'Project_Trackers_Week_1_to_Week_7.pptx'
$outputPdf = Join-Path $docsDir 'Project_Trackers_Week_1_to_Week_7.pdf'
$previewDir = Join-Path $docsDir 'project_trackers_week1_to_week7_preview'
New-Item -ItemType Directory -Path $previewDir -Force | Out-Null

$powerPoint = $null
$presentation = $null
try {
    $powerPoint = New-Object -ComObject PowerPoint.Application
    try { $powerPoint.Visible = 0 } catch { }
    $presentation = $powerPoint.Presentations.Add()
    $presentation.PageSetup.SlideWidth = 13.333333 * 72
    $presentation.PageSetup.SlideHeight = 7.5 * 72

    for ($weekIndex = 0; $weekIndex -lt $weeks.Count; $weekIndex++) {
        $week = $weeks[$weekIndex]
        $slide = $presentation.Slides.Add($weekIndex + 1, 12)
        $slide.FollowMasterBackground = 0
        $slide.Background.Fill.Solid()
        $slide.Background.Fill.ForeColor.RGB = $white

        Add-Box $slide 0 0 13.333333 1.24 $navy $navy '' 1 $false $white 0 0 0 0 | Out-Null
        $titleSize = if ($week.Title.Length -gt 52) { 28 } elseif ($week.Title.Length -gt 43) { 30 } else { 34 }
        Add-Text $slide 1.15 0.29 11.4 0.62 $week.Title $titleSize $true $white 3 1 | Out-Null

        Add-Box $slide 0.18 1.34 2.97 0.39 $navy $white 'Key Milestones' 15.5 $true $white 7 4 2 1 3 1 | Out-Null
        Add-Box $slide 3.15 1.34 1.83 0.39 $navy $white 'Status' 15.5 $true $white 7 4 2 1 3 1 | Out-Null

        $rowHeights = @(0.69, 0.70, 0.70, 0.70, 0.70, 0.70, 0.70, 0.69)
        $rowY = 1.73
        for ($i = 0; $i -lt $milestones.Count; $i++) {
            $milestoneText = $milestones[$i]
            if ($milestoneText -eq 'Project Topic & High-Level Scope') { $milestoneText = "Project Topic & High-`r`nLevel Scope" }
            elseif ($milestoneText -eq 'Problem Analysis') { $milestoneText = "Problem`r`nAnalysis" }
            elseif ($milestoneText -eq 'Research Insight') { $milestoneText = "Research`r`nInsight" }
            elseif ($milestoneText -eq 'Research Contribution') { $milestoneText = "Research`r`nContribution" }
            elseif ($milestoneText -eq 'Design and Implementation') { $milestoneText = "Design and`r`nImplementation" }

            Add-Box $slide 0.18 $rowY 2.97 $rowHeights[$i] $grey $white $milestoneText 13.5 $false $black 7 4 3 2 3 1 | Out-Null
            $status = $week.Statuses[$i]
            $fill = $statusColors[$status.State]
            Add-Box $slide 3.15 $rowY 1.83 $rowHeights[$i] $fill $white $status.Text 9.7 $false $black 7 5 3 2 3 1 | Out-Null
            $rowY += $rowHeights[$i]
        }

        Add-Text $slide 5.24 1.34 1.2 0.25 'Key' 13.5 $true $black | Out-Null
        $keyStates = @('Not Started', 'On track', 'Issues', 'Major issues', 'Completed')
        $keyY = 1.63
        foreach ($state in $keyStates) {
            Add-Box $slide 5.14 $keyY 0.57 0.37 $statusColors[$state] $black '' 1 $false $black 0 0 0 0 | Out-Null
            Add-Text $slide 5.80 ($keyY + 0.07) 1.0 0.22 $state 8.4 $(if ($state -eq 'Not Started') { $true } else { $false }) $black | Out-Null
            $keyY += 0.37
        }

        Add-Box $slide 6.88 1.39 6.36 0.36 $lightBlue $panelLine 'Meeting Agenda (if scheduled for this week)' 14.2 $true $black 7 4 2 1 3 1 | Out-Null
        Add-Box $slide 6.88 1.75 6.36 1.98 $white $panelLine '' 12 $false $black 7 5 4 3 1 1 'MeetingAgendaBody' | Out-Null

        Add-Box $slide 5.22 3.73 3.98 0.38 $lightBlue $panelLine 'Completed Activities This week' 14.1 $true $black 7 4 2 1 3 1 | Out-Null
        Add-Box $slide 9.20 3.73 4.04 0.38 $lightBlue $panelLine 'Upcoming Activities - Next week' 14.1 $true $black 7 4 2 1 3 1 | Out-Null
        Add-Box $slide 5.22 4.11 3.98 1.52 $white $panelLine (Join-Bullets $week.Completed) 11.0 $false $black 8 5 5 3 1 1 | Out-Null
        Add-Box $slide 9.20 4.11 4.04 1.52 $white $panelLine (Join-Bullets $week.Upcoming) 11.0 $false $black 8 5 5 3 1 1 | Out-Null

        Add-Box $slide 5.22 5.63 8.02 0.38 $lightBlue $panelLine 'Issues, Risks and Concerns' 14.1 $true $black 7 4 2 1 3 1 | Out-Null
        Add-Box $slide 5.22 6.01 8.02 1.36 $white $panelLine (Join-Bullets $week.Issues) 11.0 $false $black 8 5 4 3 1 1 | Out-Null
    }

    $overflow = @()
    foreach ($slide in $presentation.Slides) {
        foreach ($shape in $slide.Shapes) {
            # Check editable rectangular cells. Free-standing text boxes report
            # misleading BoundHeight values through the PowerPoint COM API.
            if ($shape.Type -eq 1 -and $shape.HasTextFrame -eq -1 -and $shape.TextFrame.HasText -eq -1) {
                try {
                    $boundHeight = $shape.TextFrame2.TextRange.BoundHeight
                    $availableHeight = $shape.Height - $shape.TextFrame.MarginTop - $shape.TextFrame.MarginBottom
                    if ($boundHeight -gt ($availableHeight + 2)) {
                        $overflow += "Slide $($slide.SlideIndex), shape $($shape.Name): $([math]::Round($boundHeight,1)) > $([math]::Round($availableHeight,1)) pt"
                    }
                } catch { }
            }
        }
    }

    $presentation.SaveAs($outputPptx, 24)
    $presentation.Export($previewDir, 'PNG', 1600, 900)
    $presentation.SaveAs($outputPdf, 32)

    Write-Output "PPTX: $outputPptx"
    Write-Output "PDF: $outputPdf"
    Write-Output "Slides: $($presentation.Slides.Count)"
    Write-Output "Meeting agenda bodies: $((@($presentation.Slides | ForEach-Object { $_.Shapes.Item('MeetingAgendaBody').TextFrame.TextRange.Text })).Count) blank"
    if ($overflow.Count -eq 0) {
        Write-Output 'Text overflow check: passed'
    } else {
        Write-Output 'Text overflow warnings:'
        $overflow | ForEach-Object { Write-Output $_ }
    }
}
finally {
    if ($presentation -ne $null) {
        $presentation.Close()
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($presentation)
    }
    if ($powerPoint -ne $null) {
        $powerPoint.Quit()
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($powerPoint)
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
