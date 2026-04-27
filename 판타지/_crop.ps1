Add-Type -AssemblyName System.Drawing
$src = [System.Drawing.Image]::FromFile('C:\Users\DELL\_screen.png')
# Crop left portion (assumed terminal area)
$cropW = 1400
$cropH = 864
$crop = New-Object System.Drawing.Bitmap $cropW, $cropH
$g = [System.Drawing.Graphics]::FromImage($crop)
$g.DrawImage($src, (New-Object System.Drawing.Rectangle 0,0,$cropW,$cropH), (New-Object System.Drawing.Rectangle 0,0,$cropW,$cropH), [System.Drawing.GraphicsUnit]::Pixel)
$crop.Save('C:\Users\DELL\_left.png')
Write-Host "Cropped to $cropW x $cropH"
