"""Win AIO by Duy Anh - v7.18: lệnh PowerShell đọc thông tin máy (tách khỏi win_aio.py cho gọn).
FAST_PS: phần nhanh hiện ngay · SLOW_PS: bản quyền, BitLocker, Secure Boot, TPM, key BIOS, pin, SMART, driver thiếu."""


FAKE_SYSINFO = {
    "pc": {"name": "DUYANH-PC", "user": "DUYANH-PC\\duyanh", "maker": "Dell Inc.", "model": "OptiPlex 7090", "tag": "7XK2F93", "type": "Desktop"},
    "os": {"name": "Windows 11 Pro", "ver": "24H2", "build": "26100.2314", "arch": "64-bit", "installed": "12/03/2025",
           "boot": "19/11/2026 08:02", "license": "Đã kích hoạt", "bitlocker": "Tắt"},
    "cpu": {"name": "Intel(R) Core(TM) i7-10700 CPU @ 2.90GHz", "cores": 8, "threads": 16, "mhz": 4800, "socket": "LGA1200"},
    "ram": {"total": 32, "type": "DDR4", "speed": 2933, "slots": 4,
            "sticks": [{"size": 16, "slot": "DIMM1", "maker": "Samsung"}, {"size": 16, "slot": "DIMM2", "maker": "Samsung"}]},
    "gpu": [{"name": "NVIDIA GeForce RTX 3060", "vram": 12, "res": "2560×1440", "hz": 144, "driver": "32.0.15.6614"},
            {"name": "Intel(R) UHD Graphics 630", "vram": 1, "res": "", "hz": 0, "driver": "31.0.101.2125"}],
    "disks": [{"name": "Samsung SSD 980 PRO 1TB", "bus": "NVMe", "media": "SSD", "size": 1000, "health": "Tốt"},
              {"name": "WDC WD20EZBX-00AYRA0", "bus": "SATA", "media": "HDD", "size": 2000, "health": "Tốt"}],
    "vols": [{"l": "C", "label": "Windows", "fs": "NTFS", "size": 476.3, "free": 120.5, "bl": ""},
             {"l": "D", "label": "Data", "fs": "NTFS", "size": 931.5, "free": 800.1, "bl": ""},
             {"l": "E", "label": "", "fs": "", "size": 1863.0, "free": 0, "bl": "locked"}],
    "board": {"maker": "Dell Inc.", "product": "0K6CM1", "bios": "Dell Inc. 1.21.0", "bios_date": "12/03/2024",
              "mode": "UEFI", "secure": "Bật", "tpm": "2.0"},
    "net": [{"name": "Ethernet", "desc": "Intel(R) Ethernet Connection (11) I219-LM", "ip": "192.168.1.25",
             "mac": "A4-BB-6D-12-34-56", "speed": "1 Gbps"}],
}


FAST_PS = r"""
$ErrorActionPreference='SilentlyContinue'
function Q($c,$ns='root\cimv2'){ try { @(Get-CimInstance -Namespace $ns -Query $c -ErrorAction Stop) } catch { @() } }
function E($v,$m){ if($null -eq $v){ return '' }; $t=[string]$v; if($t -match '^\d+$'){ $r=$m[[int]$t]; if($r){ $r } else { '' } } else { $t } }
function D($d){ if($d){ try { ([datetime]$d).ToString('dd/MM/yyyy') } catch { '' } } else { '' } }
$cs=Q 'SELECT Manufacturer, Model, TotalPhysicalMemory FROM Win32_ComputerSystem' | Select-Object -First 1
$os=Q 'SELECT Caption, BuildNumber, InstallDate, LastBootUpTime, OSArchitecture FROM Win32_OperatingSystem' | Select-Object -First 1
$bios=Q 'SELECT SerialNumber, SMBIOSBIOSVersion, ReleaseDate, Manufacturer FROM Win32_BIOS' | Select-Object -First 1
$bb=Q 'SELECT Manufacturer, Product FROM Win32_BaseBoard' | Select-Object -First 1
$enc=Q 'SELECT ChassisTypes FROM Win32_SystemEnclosure' | Select-Object -First 1
$ver=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$wn=($os.Caption -replace '^Microsoft ','').Trim(); if([int]$ver.CurrentBuild -ge 22000){ $wn=$wn -replace 'Windows 10','Windows 11' }
$tag=[string]$bios.SerialNumber; if($tag -match '^(to be filled.*|default string|system serial number|none|not applicable|o\.e\.m\.|0+)?$'){ $tag='' }
$laptop=@(8,9,10,11,12,14,18,21,30,31,32)
$type='Desktop'; foreach($c in @($enc.ChassisTypes)){ if($laptop -contains [int]$c){ $type='Laptop' } }
$cpu=Q 'SELECT Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed, SocketDesignation FROM Win32_Processor' | Select-Object -First 1
$mem=Q 'SELECT Capacity, Speed, ConfiguredClockSpeed, SMBIOSMemoryType, Manufacturer, DeviceLocator FROM Win32_PhysicalMemory'
$slots=(Q 'SELECT MemoryDevices FROM Win32_PhysicalMemoryArray' | Measure-Object MemoryDevices -Sum).Sum
$types=@{26='DDR4';34='DDR5';24='DDR3';30='LPDDR4';35='LPDDR5';29='LPDDR3'}
$sp=$mem | Select-Object -First 1; $spd= if($sp.ConfiguredClockSpeed){$sp.ConfiguredClockSpeed}else{$sp.Speed}
$vram=@{}; Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}' | ForEach-Object {
  $p=Get-ItemProperty $_.PSPath; if($p.DriverDesc -and $p.'HardwareInformation.qwMemorySize'){ $vram[$p.DriverDesc]=[double]$p.'HardwareInformation.qwMemorySize' } }
$gpu=@(Q 'SELECT Name, AdapterRAM, CurrentHorizontalResolution, CurrentVerticalResolution, CurrentRefreshRate, DriverVersion FROM Win32_VideoController' |
  Where-Object { $_.Name -notmatch 'Remote Display|Mirror|Basic Display' } | ForEach-Object {
  $v= if($vram[$_.Name]){$vram[$_.Name]}else{[double]$_.AdapterRAM}
  [ordered]@{ name=$_.Name; vram=[math]::Round($v/1GB,1); res=$(if($_.CurrentHorizontalResolution){"$($_.CurrentHorizontalResolution)×$($_.CurrentVerticalResolution)"}else{''}); hz=[int]$_.CurrentRefreshRate; driver=[string]$_.DriverVersion } })
$bus=@{7='USB';11='SATA';17='NVMe';8='RAID';10='SAS';3='ATA';12='SD'}; $mt=@{3='HDD';4='SSD';5='SCM'}
$hm=@{'0'='Tốt';'1'='Cảnh báo';'2'='Lỗi';'Healthy'='Tốt';'Warning'='Cảnh báo';'Unhealthy'='Lỗi'}
$disks=@(Q 'SELECT FriendlyName, MediaType, BusType, Size, HealthStatus FROM MSFT_PhysicalDisk' 'root\Microsoft\Windows\Storage' | ForEach-Object {
  $m=E $_.MediaType $mt; if($m -eq 'Unspecified'){ $m='' }
  [ordered]@{ name=[string]$_.FriendlyName; bus=(E $_.BusType $bus); media=$m; size=[math]::Round($_.Size/1GB); health=[string]$hm[[string]$_.HealthStatus] } })
$vols=@(Get-Volume | Where-Object { $_.DriveLetter -and $_.Size -gt 0 -and $_.DriveType -in 'Fixed','Removable' } | Sort-Object DriveLetter | ForEach-Object {
  [ordered]@{ l=[string]$_.DriveLetter; label=[string]$_.FileSystemLabel; fs=[string]$_.FileSystem; size=[math]::Round($_.Size/1GB,1); free=[math]::Round($_.SizeRemaining/1GB,1); bl='' } })
$net=@(Get-NetAdapter -Physical | Where-Object Status -eq 'Up' | ForEach-Object {
  $ip=(Get-NetIPAddress -InterfaceIndex $_.ifIndex -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '169.254*' } | ForEach-Object IPAddress) -join ', '
  [ordered]@{ name=$_.Name; desc=$_.InterfaceDescription; ip=$ip; mac=$_.MacAddress; speed=[string]$_.LinkSpeed } })
[ordered]@{
 pc=[ordered]@{ name=$env:COMPUTERNAME; user="$env:USERDOMAIN\$env:USERNAME"; maker=[string]$cs.Manufacturer; model=[string]$cs.Model; tag=$tag; type=$type }
 os=[ordered]@{ name=$wn; ver=[string]$ver.DisplayVersion; build="$($ver.CurrentBuild).$($ver.UBR)"; arch=[string]$os.OSArchitecture; installed=(D $os.InstallDate);
   boot=$(if($os.LastBootUpTime){([datetime]$os.LastBootUpTime).ToString('dd/MM/yyyy HH:mm')}else{''}); license='Đang kiểm tra...'; bitlocker='Đang kiểm tra...' }
 cpu=[ordered]@{ name=(($cpu.Name -replace '\s+',' ').Trim()); cores=[int]$cpu.NumberOfCores; threads=[int]$cpu.NumberOfLogicalProcessors; mhz=[int]$cpu.MaxClockSpeed; socket=[string]$cpu.SocketDesignation }
 ram=[ordered]@{ total=[math]::Round(($mem | Measure-Object Capacity -Sum).Sum/1GB); type=[string]$types[[int]$sp.SMBIOSMemoryType]; speed=[int]$spd; slots=[int]$slots;
   sticks=@($mem | ForEach-Object { [ordered]@{ size=[math]::Round($_.Capacity/1GB); slot=[string]$_.DeviceLocator; maker=([string]$_.Manufacturer).Trim() } }) }
 gpu=$gpu; disks=$disks; vols=$vols
 board=[ordered]@{ maker=[string]$bb.Manufacturer; product=[string]$bb.Product; bios=("$($bios.Manufacturer) $($bios.SMBIOSBIOSVersion)").Trim(); bios_date=(D $bios.ReleaseDate);
   mode=$(if($env:firmware_type){$env:firmware_type}else{''}); secure='Đang kiểm tra...'; tpm='Đang kiểm tra...' }
 net=$net } | ConvertTo-Json -Depth 5 -Compress
"""


SLOW_PS = r"""
$ErrorActionPreference='SilentlyContinue'
function N($v){ if($null -eq $v -or [string]$v -eq ''){ $null } else { [int64]$v } }
$r=[ordered]@{}
$lic='Không rõ'; try { $l=Get-CimInstance SoftwareLicensingProduct -Filter "PartialProductKey IS NOT NULL AND ApplicationID='55c92734-d682-4d71-983e-d6ec3f16059f'" -ErrorAction Stop | Select-Object -First 1; $lic= if($l.LicenseStatus -eq 1){'Đã kích hoạt'}else{'Chưa kích hoạt'} } catch {}
$r.license=$lic
$blv=@{}; try { Get-BitLockerVolume -ErrorAction Stop | ForEach-Object { $k=([string]$_.MountPoint).TrimEnd(':\').ToUpper()
  $blv[$k]= if([string]$_.LockStatus -eq 'Locked'){'locked'}elseif([string]$_.ProtectionStatus -eq 'On'){'on'}else{''} } } catch {}
$r.blv=$blv
$bl='Không rõ'; try { $v=Get-BitLockerVolume -MountPoint 'C:' -ErrorAction Stop; $bl= if($v.ProtectionStatus -eq 'On'){'BẬT ('+$v.VolumeStatus+')'}else{'Tắt'} } catch {}
$r.bitlocker=$bl
$sb='Không hỗ trợ'; try { $sb= if(Confirm-SecureBootUEFI -ErrorAction Stop){'Bật'}else{'Tắt'} } catch {}
$r.secure=$sb
$tpm='Không có'; try { $t=Get-CimInstance -Namespace root\cimv2\Security\MicrosoftTpm -ClassName Win32_Tpm -ErrorAction Stop | Select-Object -First 1; if($t){ $tpm=([string]$t.SpecVersion -split ',')[0].Trim() } } catch {}
$r.tpm=$tpm
$k=''; $d=''; try { $s=Get-CimInstance SoftwareLicensingService -ErrorAction Stop; $k=[string]$s.OA3xOriginalProductKey; $d=[string]$s.OA3xOriginalProductKeyDescription } catch {}
$r.oem=[ordered]@{ key=$(if($k.Length -ge 5){'XXXXX-XXXXX-XXXXX-XXXXX-'+$k.Substring($k.Length-5)}else{''}); desc=$d }
$bs=Get-CimInstance -Namespace root\wmi -ClassName BatteryStaticData -ErrorAction SilentlyContinue | Select-Object -First 1
$bf=Get-CimInstance -Namespace root\wmi -ClassName BatteryFullChargedCapacity -ErrorAction SilentlyContinue | Select-Object -First 1
$bc=Get-CimInstance -Namespace root\wmi -ClassName BatteryCycleCount -ErrorAction SilentlyContinue | Select-Object -First 1
$wb=Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1
if($bs -or $wb){ $r.battery=[ordered]@{ design=(N $bs.DesignedCapacity); full=(N $bf.FullChargedCapacity); cycles=(N $bc.CycleCount); charge=(N $wb.EstimatedChargeRemaining);
  name=([string]$bs.DeviceName).Trim(); maker=([string]$bs.ManufactureName).Trim(); chem=[string]$bs.Chemistry } }
$r.smart=@(Get-PhysicalDisk -ErrorAction SilentlyContinue | ForEach-Object { $c=$_ | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue
  [ordered]@{ name=[string]$_.FriendlyName; temp=(N $c.Temperature); wear=(N $c.Wear); hours=(N $c.PowerOnHours); rerr=(N $c.ReadErrorsTotal); werr=(N $c.WriteErrorsTotal) } })
$r.drivers=@(Get-CimInstance Win32_PnPEntity -Filter 'ConfigManagerErrorCode<>0' -ErrorAction SilentlyContinue | ForEach-Object {
  [ordered]@{ name=[string]$_.Name; id=[string](@($_.HardwareID)[0]); code=[int]$_.ConfigManagerErrorCode; cls=[string]$_.PNPClass } })
$r | ConvertTo-Json -Depth 5 -Compress
"""


FAKE_SLOW = {"license": "Đã kích hoạt", "bitlocker": "Tắt", "secure": "Bật", "tpm": "2.0", "blv": {"E": "locked"},
             "oem": {"key": "XXXXX-XXXXX-XXXXX-XXXXX-8HVX7", "desc": "[4.0] Core OEM:DM"},
             "battery": {"design": 57000, "full": 46170, "cycles": 312, "charge": 84, "name": "5B10W13930", "maker": "SMP", "chem": "LiP"},
             "smart": [{"name": "Samsung SSD 980 PRO 1TB", "temp": 41, "wear": 3, "hours": 4120, "rerr": 0, "werr": 0},
                       {"name": "WDC WD20EZBX-00AYRA0", "temp": 36, "wear": None, "hours": 19876, "rerr": 0, "werr": 0}],
             "drivers": [{"name": "PCI Simple Communications Controller", "id": "PCI\\VEN_8086&DEV_A0E8&SUBSYS_380117AA&REV_20", "code": 28, "cls": ""},
                         {"name": "", "id": "ACPI\\INT33A1", "code": 28, "cls": ""}]}
