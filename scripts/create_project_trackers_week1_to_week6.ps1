$ErrorActionPreference = 'Stop'

# Compatibility entry point for the tracker generator's historical filename.
$generator = Join-Path $PSScriptRoot 'create_project_trackers_week1_to_week5.ps1'
& $generator
