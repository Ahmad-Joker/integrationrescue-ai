# Render a championship deck with PowerPoint (Windows): one PNG per slide, a PDF copy and a contact sheet.
#   powershell -File scripts/render_championship_deck.ps1 [-Out competition/championship_preview] [-NoPdf]
#   powershell -File scripts/render_championship_deck.ps1 -Name IntegrationRescue_Championship_V2 -Out competition/championship_v2_preview
param([string]$Out = "competition/championship_preview", [switch]$NoPdf,
      [string]$Name = "IntegrationRescue_Championship_Final_15_Slides")
$Root = Split-Path -Parent $PSScriptRoot
$Deck = Join-Path $Root "competition\$Name.pptx"
$Pdf = Join-Path $Root "competition\$Name.pdf"
$Dest = if ([IO.Path]::IsPathRooted($Out)) { $Out } else { Join-Path $Root $Out }
New-Item -ItemType Directory -Force $Dest | Out-Null
$app = New-Object -ComObject PowerPoint.Application
$p = $app.Presentations.Open($Deck, $true, $false, $false)
for ($i = 1; $i -le $p.Slides.Count; $i++) {
  $p.Slides.Item($i).Export((Join-Path $Dest ("slide{0:D2}.png" -f $i)), "PNG", 1920, 1080)
}
if (-not $NoPdf) { $p.SaveAs($Pdf, 32) }  # 32 = ppSaveAsPDF
$n = $p.Slides.Count
$p.Close(); $app.Quit()
python (Join-Path $Root "scripts\contact_sheet.py") $Dest
Write-Host "rendered $n slides to $Dest$(if (-not $NoPdf) { " and $Pdf" })"
