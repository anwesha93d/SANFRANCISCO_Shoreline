param(
    [Parameter(Mandatory=$true)][string]$DataFile,
    [Parameter(Mandatory=$true)][string]$OutputFolder
)
# Builds the two sets of 2026 screen textures from the project's CSV.
Add-Type -AssemblyName System.Drawing
$rows = @(Import-Csv -LiteralPath $DataFile)
if ($rows.Count -ne 11) { throw 'Expected 11 monthly 2026 readings.' }
$months = @('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV')
$values = @()
for ($i=0; $i -lt 11; $i++) {
    if ($rows[$i].month -ne ('2026-{0:D2}' -f ($i+1)) -or $rows[$i].vertical_datum -ne 'MSL' -or $rows[$i].datum_epoch -ne '1983-2001') { throw 'Unexpected CSV month or datum.' }
    $values += [double]::Parse($rows[$i].mean_water_level_m_relative_to_MSL,[System.Globalization.CultureInfo]::InvariantCulture)*100
}
New-Item -ItemType Directory -Path $OutputFolder -Force | Out-Null
$metadata = @{ months=$months; values_cm=$values; datum='MSL 1983-2001'; november='partial' } | ConvertTo-Json
Set-Content -LiteralPath (Join-Path $OutputFolder 'screen_data.json') -Value $metadata -Encoding utf8
$bg=[System.Drawing.Color]::FromArgb(255,9,20,31)
$white=[System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(244,249,251))
$muted=[System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(165,190,200))
$cyan=[System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(83,214,225))
$gold=[System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(255,199,83))
$line=[System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(45,71,83),3)
$fontName='Segoe UI'
function Font([float]$size,[bool]$bold=$false) {
    $style=if($bold){[System.Drawing.FontStyle]::Bold}else{[System.Drawing.FontStyle]::Regular}
    return [System.Drawing.Font]::new($fontName,$size,$style,[System.Drawing.GraphicsUnit]::Pixel)
}
function Canvas([int]$w,[int]$h) {
    $bm=[System.Drawing.Bitmap]::new($w,$h,[System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g=[System.Drawing.Graphics]::FromImage($bm);$g.Clear($bg);$g.SmoothingMode=[System.Drawing.Drawing2D.SmoothingMode]::AntiAlias;$g.TextRenderingHint=[System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    return @($bm,$g)
}
function Label($g,[string]$text,$font,$brush,[float]$x,[float]$y) { $g.DrawString($text,$font,$brush,$x,$y) }
function Center($g,[string]$text,$font,$brush,[float]$x,[float]$y) { $size=$g.MeasureString($text,$font);$g.DrawString($text,$font,$brush,($x-$size.Width/2),$y) }
$title=Font 90 $true;$kicker=Font 40 $true;$big=Font 92 $true;$normal=Font 38;$chart=Font 46 $true;$monthFont=Font 48 $true;$tiny=Font 32
$smallTitle=Font 59 $true;$smallValue=Font 125 $true;$smallNormal=Font 42;$smallFoot=Font 35
for ($selected=0; $selected -lt 11; $selected++) {
    $result=Canvas 2048 1180;$bm=$result[0];$g=$result[1]
    Label $g 'SAN FRANCISCO  /  WATER LEVEL MONITOR' $kicker $cyan 80 48
    Label $g 'Water level in 2026' $title $white 76 100
    $g.DrawLine($line,80,220,1968,220)
    Label $g ($months[$selected]+'  '+('{0:+0.0;-0.0;0.0}' -f $values[$selected])+' cm') $big $white 76 245
    Label $g 'MONTHLY MEAN  /  RELATIVE TO 1983–2001 MSL' $normal $muted 83 360
    if ($selected -eq 10) { Label $g 'NOVEMBER: PARTIAL DATA' $normal $gold 1410 295 }
    $left=120.0;$step=164.0;$baseline=958.0;$maxHeight=425.0
    for ($i=0; $i -lt 11; $i++) {
        $cx=$left+$i*$step+62.0;$barHeight=$maxHeight*($values[$i]/40.0);$top=$baseline-$barHeight
        $brush=if($i -eq $selected){$gold}else{$cyan}
        $g.FillRectangle($brush,[float]($cx-37),[float]$top,[float]74,[float]$barHeight)
        Center $g ('{0:0.0}' -f $values[$i]) $chart $white $cx ($top-53)
        Center $g $months[$i] $monthFont $muted $cx 980
    }
    $g.DrawLine($line,110,962,1910,962)
    Label $g 'BAR VALUES IN CM  •  GLASS FILL VISUALISED AT 3×' $tiny $muted 81 1098
    $bm.Save((Join-Path $OutputFolder ('graph_{0:D2}.png' -f $selected)),[System.Drawing.Imaging.ImageFormat]::Png);$g.Dispose();$bm.Dispose()
    $result=Canvas 1024 700;$bm=$result[0];$g=$result[1]
    Label $g 'SF WATERFRONT' $smallNormal $cyan 56 42
    Label $g 'Water level 2026' $smallTitle $white 52 94
    $g.DrawLine($line,55,180,965,180)
    Label $g $months[$selected] $smallNormal $muted 57 218
    Label $g (('{0:+0.0;-0.0;0.0}' -f $values[$selected])+' cm') $smallValue $white 47 280
    $g.FillRectangle($muted,58,470,900,14)
    $g.FillRectangle($cyan,58,470,[float](900*[math]::Min(1.0, $values[$selected]/40.0)),14)
    Label $g 'MONTHLY MEAN  •  1983–2001 MSL' $smallFoot $muted 58 526
    if ($selected -eq 10) { Label $g 'NOVEMBER: PARTIAL DATA' $smallFoot $gold 58 580 }
    $bm.Save((Join-Path $OutputFolder ('kiosk_{0:D2}.png' -f $selected)),[System.Drawing.Imaging.ImageFormat]::Png);$g.Dispose();$bm.Dispose()
}
Write-Output "Created 22 screens from $DataFile in $OutputFolder"
