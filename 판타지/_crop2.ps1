Add-Type -AssemblyName System.Drawing
$src = [System.Drawing.Image]::FromFile('C:\Users\DELL\_screen.png')
# Crop just the leftmost panel
$x = 0; $y = 0; $w = 700; $h = 864
$crop = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($crop)
$g.DrawImage($src, (New-Object System.Drawing.Rectangle 0,0,$w,$h), (New-Object System.Drawing.Rectangle $x,$y,$w,$h), [System.Drawing.GraphicsUnit]::Pixel)
$crop.Save('C:\Users\DELL\_term.png')
# Also create an upscaled version for OCR-friendly viewing
$scale = 2
$big = New-Object System.Drawing.Bitmap ($w*$scale), ($h*$scale)
$g2 = [System.Drawing.Graphics]::FromImage($big)
$g2.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g2.DrawImage($crop, 0, 0, $w*$scale, $h*$scale)
$big.Save('C:\Users\DELL\_term_big.png')
Write-Host "Done"
