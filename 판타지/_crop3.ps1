Add-Type -AssemblyName System.Drawing
$src = [System.Drawing.Image]::FromFile('C:\Users\DELL\_screen.png')
# Higher resolution crops of each strip of the left terminal
$regions = @(
  @{name='header'; x=150; y=130; w=560; h=200},
  @{name='mid';    x=150; y=330; w=560; h=120},
  @{name='prompt'; x=150; y=450; w=560; h=200}
)
foreach ($r in $regions) {
  $crop = New-Object System.Drawing.Bitmap $r.w, $r.h
  $g = [System.Drawing.Graphics]::FromImage($crop)
  $g.DrawImage($src, (New-Object System.Drawing.Rectangle 0,0,$r.w,$r.h), (New-Object System.Drawing.Rectangle $r.x,$r.y,$r.w,$r.h), [System.Drawing.GraphicsUnit]::Pixel)
  $scale = 4
  $big = New-Object System.Drawing.Bitmap ($r.w*$scale), ($r.h*$scale)
  $g2 = [System.Drawing.Graphics]::FromImage($big)
  $g2.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $g2.DrawImage($crop, 0, 0, $r.w*$scale, $r.h*$scale)
  $big.Save("C:\Users\DELL\_zoom_$($r.name).png")
}
Write-Host "Zoomed crops saved"
