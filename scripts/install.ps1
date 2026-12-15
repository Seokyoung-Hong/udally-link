# udally-link 한 줄 설치(Windows PowerShell 5.1·7): irm https://udally.quanect.kr/link/install.ps1 | iex
# 다시 실행하면 업데이트(이미 연결돼 있으면 다시 연결하지 않음). 제거: irm https://udally.quanect.kr/link/uninstall.ps1 | iex
# 자동 설치 / 세부 설정. UDALLY_INSTALL_MODE=auto로 무인 설치. 관리자 권한 불필요.
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
& {
$ErrorActionPreference = 'Stop'
# docker·uv가 내는 UTF-8 출력을 한국어 Windows 콘솔(CP949)에서도 깨지지 않게 읽는다. 끝나면 되돌린다.
$prevEnc = [Console]::OutputEncoding
$prevPythonIoEncoding = [Environment]::GetEnvironmentVariable('PYTHONIOENCODING', 'Process')
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
try {
# Run이 Python stdout을 파이프로 받으므로 CP949 대신 읽는 쪽과 같은 UTF-8을 쓴다.
$env:PYTHONIOENCODING = 'utf-8'
Set-StrictMode -Version 2
# PowerShell 진행 막대는 화면 위쪽을 덮어 다른 출력과 겹친다(이 스크립트 안에서만 끈다)
$ProgressPreference = 'SilentlyContinue'

# ---------- 릴리스 값(.github/workflows/release.yml이 채운다) ----------
$Version = '0.1.0'
$Commit = '130510f93e57c03c8b07edf1aa0b137a6e310d3c'
$Image = 'ghcr.io/seokyoung-hong/udally-link'
$Repo = 'https://github.com/Seokyoung-Hong/udally-link'
$Digest = @{ cpu = ''; cuda = ''; openvino = '' }
$UvVersion = '0.13.0'
$Ct2RocmZip = 'https://github.com/OpenNMT/CTranslate2/releases/download/v4.8.2/rocm-python-wheels-Windows.zip'
$Ct2RocmSha256 = '43da4baa5feaee49f77e176277a9647f99c493173c81a0bc60f491cac97532c2'
# CTranslate2 Windows ROCm 휠이 기대하는 AMD 공식 ROCm 휠(_rocm_sdk_core·_rocm_sdk_libraries_custom DLL 폴더)
$RocmWheels = @(
  'https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/rocm_sdk_core-7.2.1-py3-none-win_amd64.whl',
  'https://repo.radeon.com/rocm/windows/rocm-rel-7.2.1/rocm_sdk_libraries_custom-7.2.1-py3-none-win_amd64.whl'
)

# ---------- 시험용 덮어쓰기(평소에는 비움) ----------
function GetEnv($name, $default) { $v = [Environment]::GetEnvironmentVariable($name); if ($v) { $v } else { $default } }
$UdallyUrl = GetEnv 'UDALLY_URL' 'https://udally.quanect.kr'
$Name = GetEnv 'UDALLY_NAME' 'udally-link'
$Volume = GetEnv 'UDALLY_VOLUME' 'udally-link'
$LegacyName = 'udally-stt'  # 옛 이름(컨테이너·볼륨·uv 도구·시작프로그램). 있으면 정리하고 새 이름으로
$Dry = (GetEnv 'UDALLY_DRY_RUN' '0') -eq '1'
$Force = GetEnv 'UDALLY_FORCE' ''
$GpuForce = GetEnv 'UDALLY_GPU' ''
if ($UdallyUrl -notmatch '^(https://|http://(127\.0\.0\.1|localhost|host\.docker\.internal))') { throw 'UDALLY_URL은 https:// 주소여야 합니다.' }

# PowerShell 5.1은 TLS 1.2가 기본이 아닐 수 있다
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

function Say($t) { Write-Host $t }
function Run([string]$exe, [string[]]$argv) {
  if ($Dry) { Say ("[dry-run] $exe " + ($argv -join ' ')); return 0 }
  & $exe @argv | Out-Host
  return $LASTEXITCODE
}
# 오래 걸리고 출력이 많은 명령: 출력은 로그 파일로, 화면에는 경과 시간 한 줄만. 실패하면 로그 끝을 보여 준다.
function RunLogged([string]$label, [string]$exe, [string[]]$argv) {
  if ($Dry) { Say ("[dry-run] $exe " + ($argv -join ' ')); return 0 }
  $log = Join-Path $env:TEMP 'udally-link-install.log'
  $quoted = @($argv | ForEach-Object { '"' + $_ + '"' })
  $p = Start-Process $exe -ArgumentList $quoted -NoNewWindow -PassThru -RedirectStandardError $log
  $null = $p.Handle  # 핸들을 잡아 두지 않으면 PowerShell 5.1에서 ExitCode가 비어 있다
  $sw = [Diagnostics.Stopwatch]::StartNew()
  do {
    $done = $p.WaitForExit(1000)
    if (-not [Console]::IsOutputRedirected) { Write-Host -NoNewline ("`r  {0} {1}:{2:00}" -f $label, [int][Math]::Floor($sw.Elapsed.TotalMinutes), $sw.Elapsed.Seconds) }
  } until ($done)
  Write-Host ''
  if ($p.ExitCode -ne 0) {
    Get-Content $log -Encoding UTF8 -Tail 30 | ForEach-Object { Say $_ }
    Say "전체 로그: $log"
  }
  return $p.ExitCode
}
# uv는 내려받기에 실패하면 이미 설치된 것까지 지운다. 설치하는 동안 옮겨 두고(그동안 사용자가 다시 켜지도 못한다) 실패하면 되돌린다.
function InstallTool([string[]]$argv, [string]$exe) {
  if ($Dry) { $null = RunLogged '설치' uv $argv; return }
  $tool = Join-Path (& uv tool dir) 'udally-link'
  $bak = "$tool-backup"; $exeBak = "$exe.backup"
  if (Test-Path $bak) { if (Test-Path $tool) { Remove-Item -Recurse -Force $tool } }  # 지난 설치가 중간에 끊겼다 — 옮겨 둔 쪽이 온전하다
  elseif (Test-Path $tool) {
    for ($i = 1; ; $i++) {  # 방금 끈 프로그램이 파일을 놓을 때까지 기다린다
      try { Move-Item $tool $bak; break } catch { if ($i -ge 20) { throw '유달리 링크가 아직 실행 중이라 설치할 수 없습니다. 알림 영역에서 끝낸 뒤 다시 실행해 주세요.' }; Start-Sleep -Milliseconds 500 }
    }
    if (Test-Path $exe) { Move-Item -Force $exe $exeBak }
  }
  $ok = $false
  try { $ok = (RunLogged '내려받아 설치하는 중(처음에는 몇 분 걸립니다)' uv $argv) -eq 0 }
  finally {
    if (-not $ok -and (Test-Path $bak)) {
      if (Test-Path $tool) { Remove-Item -Recurse -Force $tool }
      Move-Item $bak $tool
      if (Test-Path $exeBak) { Move-Item -Force $exeBak $exe }
      Say '설치하지 못해 이전 버전으로 되돌렸습니다.'
    }
  }
  if (-not $ok) { throw 'uv 설치에 실패했습니다.' }
  Remove-Item -Recurse -Force $bak, $exeBak -ErrorAction SilentlyContinue
}
function Quiet([string]$exe, [string[]]$argv) {
  $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
  try { & $exe @argv *> $null; return ($LASTEXITCODE -eq 0) } catch { return $false } finally { $ErrorActionPreference = $old }
}

function Test-TuiSupport {
  if ((GetEnv 'UDALLY_TUI' '') -eq '0' -or [Console]::IsInputRedirected) { return $false }
  try { return $Host.UI.RawUI.WindowSize.Width -ge 40 } catch { return $false }
}
function Read-TuiKey { return $Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown').VirtualKeyCode }
function Show-TuiMenu($title, $items, $selected) {
  Clear-Host
  Write-Host '  유달리 PC 연결 설치' -ForegroundColor Cyan
  Write-Host ''
  Write-Host "  $title"
  Write-Host ''
  for ($i = 0; $i -lt $items.Count; $i++) {
    if ($i -eq $selected) { Write-Host ("  > " + $items[$i]) -ForegroundColor Cyan }
    else { Write-Host ("    " + $items[$i]) }
  }
  Write-Host ''
  Write-Host '  ↑↓ 이동 · Enter 선택 · Esc 취소' -ForegroundColor DarkGray
}
function Choose($title, $items, $default = 1) {
  if (Test-TuiSupport) {
    $selected = $default - 1
    while ($true) {
      try { Show-TuiMenu $title $items $selected; $key = Read-TuiKey }
      catch { break } # 화면 제어가 없는 호스트는 번호 입력으로 전환
      switch ($key) {
        38 { $selected = ($selected + $items.Count - 1) % $items.Count }
        40 { $selected = ($selected + 1) % $items.Count }
        36 { $selected = 0 }
        35 { $selected = $items.Count - 1 }
        13 { return ($selected + 1) }
        27 { throw [OperationCanceledException]::new('설치를 취소했습니다.') }
      }
    }
  }
  Say $title
  for ($i = 0; $i -lt $items.Count; $i++) { Say ("{0}. {1}" -f ($i + 1), $items[$i]) }
  while ($true) {
    $answer = Read-Host "번호 선택 (Enter: $default)"
    if (-not $answer) { return $default }
    if ($answer -match '^[0-9]+$' -and [int]$answer -ge 1 -and [int]$answer -le $items.Count) { return [int]$answer }
    Say '표시된 번호를 입력해 주세요.'
  }
}

$AutoStart = (GetEnv 'UDALLY_AUTOSTART' '1') -eq '1'
$Options = @{
  LINK_DEVICE = GetEnv 'LINK_DEVICE' 'auto'
  LINK_GPUS = GetEnv 'LINK_GPUS' ''
  LINK_CPU_FALLBACK = GetEnv 'LINK_CPU_FALLBACK' '0'
  LINK_NAME = GetEnv 'LINK_NAME' ''
  LINK_PROFILE = GetEnv 'LINK_PROFILE' 'balanced'
}
function SelectOptions {
  $mode = GetEnv 'UDALLY_INSTALL_MODE' ''
  if ($mode -and $mode -notin @('auto', 'advanced')) { throw 'UDALLY_INSTALL_MODE: auto 또는 advanced' }
  if (-not $mode) {
    if ($Dry -or [Console]::IsInputRedirected) { $mode = 'auto' }
    elseif ((Choose '설치 방법을 선택해 주세요.' @('자동 설치 (권장)', '세부 설정')) -eq 2) { $mode = 'advanced' }
    else { $mode = 'auto' }
  }
  if ($mode -eq 'auto') { Say '자동 설치: 정확성 우선 · 장치 자동 감지 · GPU 오류 시 중단 · 자동 시작'; return }
  $focus = 1
  while ($true) {
    $methodName = switch ($Force) { 'uv' { 'uv' } 'docker' { 'Docker' } default { '자동 감지' } }
    $deviceName = switch ($Options.LINK_DEVICE) { 'cpu' { 'CPU' } 'auto' { '자동 감지 (GPU 우선)' } default { 'GPU' } }
    $gpuName = if ($Options.LINK_GPUS) { $Options.LINK_GPUS } else { '전체' }
    $fallbackName = if ($Options.LINK_CPU_FALLBACK -eq '1') { 'CPU로 전환' } else { '중단' }
    $startName = if ($AutoStart) { '켜기' } else { '끄기' }
    $pcName = if ($Options.LINK_NAME) { $Options.LINK_NAME } else { '컴퓨터 이름' }
    $profileName = switch ($Options.LINK_PROFILE) { 'accuracy' { '정확성 우선' } 'throughput' { '처리량 우선' } default { '균형 (권장)' } }
    $focus = Choose '세부 설정 · 항목을 선택해 변경하세요.' @(
      "설치 방식     : $methodName", "처리 장치     : $deviceName", "사용할 GPU    : $gpuName",
      "GPU 오류 시   : $fallbackName", "자동 시작     : $startName", "PC 이름       : $pcName", "전사 우선순위 : $profileName", '설치 시작', '취소'
    ) $focus
    switch ($focus) {
      1 {
        $method = Choose '설치 방식' @('자동 감지', 'uv', 'Docker')
        $Force = @('', 'uv', 'docker')[$method - 1]
        if ($Force -eq 'docker' -and -not $Digest['cpu'] -and -not (GetEnv 'UDALLY_IMAGE' '')) {
          Say '공개 Docker 이미지가 아직 없습니다. uv로 설치합니다.'
          $Force = 'uv'
        }
      }
      2 {
        $device = Choose '처리 장치' @('자동 감지 (GPU 우선)', 'GPU', 'CPU')
        if ($device -eq 3) { $GpuForce = 'cpu'; $Options.LINK_DEVICE = 'cpu'; $Options.LINK_GPUS = '' }
        elseif ($device -eq 2) {
          $GpuForce = ''; $GpuForce = GpuKind
          if ($GpuForce -eq 'cpu') { throw '사용할 GPU를 찾지 못했습니다.' }
          $Options.LINK_DEVICE = $GpuForce
        } else { $GpuForce = ''; $Options.LINK_DEVICE = 'auto' }
      }
      3 {
        if ((GpuKind) -ne 'cuda') { Say 'GPU 번호 선택은 NVIDIA GPU에서 사용할 수 있습니다.'; continue }
        $available = @()
        if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
          & nvidia-smi --query-gpu=index,name --format=csv,noheader | Out-Host
          $available = @(& nvidia-smi --query-gpu=index --format=csv,noheader | ForEach-Object { $_.Trim() })
        }
        while ($true) {
          $ids = [string](Read-Host '사용할 GPU 번호 (Enter: 전체, 여러 개는 0,1)')
          if (-not $ids) { $Options.LINK_GPUS = ''; break }
          if ($ids -match '^\d+(,\d+)*$' -and -not @($ids.Split(',') | Where-Object { $available -notcontains $_ }).Count) { $Options.LINK_GPUS = $ids; break }
          Say '표시된 GPU 번호를 쉼표로 구분해 주세요.'
        }
      }
      4 { $Options.LINK_CPU_FALLBACK = if ((Choose 'GPU 오류 시' @('중단 (권장)', 'CPU로 전환')) -eq 1) { '0' } else { '1' } }
      5 { $AutoStart = (Choose '로그인할 때 자동 시작' @('켜기', '끄기')) -eq 1 }
      6 { $Options.LINK_NAME = [string](Read-Host 'PC 이름 (Enter: 컴퓨터 이름)') }
      7 { $choice = Choose '전사 우선순위' @('균형 (권장, 의심 구간 재확인)', '정확성 우선 (순차, 느림)', '처리량 우선'); $Options.LINK_PROFILE = @('balanced', 'accuracy', 'throughput')[$choice - 1] }
      8 { break }
      9 { throw [OperationCanceledException]::new('설치를 취소했습니다.') }
    }
    if ($focus -eq 8) { break }
  }

}

function SaveOptions {
  if ($Dry) { Say ('[dry-run] 설치 설정 저장: ' + ($Options | ConvertTo-Json -Compress)); return }
  $dir = Join-Path $env:APPDATA 'udally-link'
  New-Item -ItemType Directory -Force $dir | Out-Null
  [IO.File]::WriteAllText((Join-Path $dir 'options.json'), ($Options | ConvertTo-Json), (New-Object Text.UTF8Encoding $false))
  foreach ($key in $Options.Keys) { [Environment]::SetEnvironmentVariable($key, $Options[$key], 'Process') }
}

# ---------- GPU 판별: NVIDIA > AMD > Intel > CPU ----------
function GpuKind {
  if ($GpuForce) { return $GpuForce }
  $ids = @(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | ForEach-Object { $_.PNPDeviceID })
  if ($ids -match 'VEN_10DE') { return 'cuda' }
  if ($ids -match 'VEN_1002') { return 'rocm' }
  if ($ids -match 'VEN_8086') { return 'openvino' }
  return 'cpu'
}

# ---------- Docker 경로(NVIDIA·Intel·CPU. AMD는 Docker Desktop에 ROCm 경로가 없어 uv) ----------
function DockerInstall($kind) {
  $gpuArgs = @()
  if ($kind -eq 'cuda') {
    if ($Dry -or (Quiet docker @('run', '--rm', '--gpus', 'all', 'busybox', 'true'))) { $gpuArgs = @('--gpus', 'all') }
    elseif ($Options.LINK_CPU_FALLBACK -eq '1') { $kind = 'cpu' }
    else { throw 'Docker에서 GPU를 사용할 수 없습니다. uv 설치 또는 GPU 설정을 확인해 주세요.' }
  } elseif ($kind -eq 'openvino') {
    # Docker Desktop(WSL2)에서 Intel GPU: OpenVINO 공식 안내
    $gpuArgs = @('--device', '/dev/dxg', '-v', '/usr/lib/wsl:/usr/lib/wsl')
  }
  $ref = GetEnv 'UDALLY_IMAGE' ''
  if (-not $ref) {
    $d = $Digest[$kind]
    if (-not $d -and $kind -ne 'cpu') { throw '이 GPU용 공개 이미지가 없습니다. uv로 설치해 주세요.' }
    if (-not $d) { throw '릴리스 값(이미지 digest)이 비어 있습니다. 유달리 화면의 설치 명령을 다시 복사해 주세요.' }
    $ref = "$Image@$d"
    if ((Run docker @('pull', $ref)) -ne 0) { throw "이미지를 받지 못했습니다: $ref" }
  }
  Say "udally-link $Version ($kind, Docker)를 설치합니다."
  # udally-stt 시절 볼륨(토큰·모델)이 있고 새 볼륨이 없으면 그것을 이어 쓴다(다시 연결하지 않게)
  $vol = $Volume
  if (-not (GetEnv 'UDALLY_VOLUME' '') -and (Quiet docker @('volume', 'inspect', $LegacyName)) -and -not (Quiet docker @('volume', 'inspect', $Volume))) { $vol = $LegacyName }
  if ($Name -ne $LegacyName -and (Quiet docker @('inspect', $LegacyName))) {
    Say "옛 이름 컨테이너 ${LegacyName}을 지우고 ${Name}으로 바꿉니다."
    if ($Dry) { Say "[dry-run] docker rm -f $LegacyName" } else { Quiet docker @('rm', '-f', $LegacyName) | Out-Null }
  }
  if (-not $Dry) { Quiet docker @('rm', '-f', $Name) | Out-Null } else { Say "[dry-run] docker rm -f $Name" }
  $restart = if ($AutoStart) { 'unless-stopped' } else { 'no' }
  $optionArgs = @()
  foreach ($key in $Options.Keys) { $optionArgs += @('-e', "$key=$($Options[$key])") }
  $argv = @('run', '-d', '--name', $Name, '--restart', $restart, '-v', "${vol}:/cache", '-e', "UDALLY_URL=$UdallyUrl") + $optionArgs + $gpuArgs + @($ref, 'connect')
  if ($Dry) { Say ('[dry-run] docker ' + ($argv -join ' ')) }
  else { & docker @argv | Out-Null; if ($LASTEXITCODE -ne 0) { throw '컨테이너를 시작하지 못했습니다.' } }
  if ($Dry) { return }
  # 이미 연결됐으면(볼륨에 토큰) 바로 끝. 아니면 기기 인증 주소·코드가 보일 때까지 로그를 보여 준다.
  $seen = 0
  for ($i = 0; $i -lt 450; $i++) {
    if (Quiet docker @('exec', $Name, 'test', '-f', '/cache/udally-link.json')) {
      Say "연결되었습니다. 이 PC가 켜져 있는 동안 유달리가 전사에 씁니다(컨테이너 $Name)."
      return
    }
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $lines = @(docker logs $Name 2>&1 | ForEach-Object { "$_" })
    $ErrorActionPreference = $old
    if ($lines.Count -gt $seen) { $lines[$seen..($lines.Count - 1)] | Where-Object { $_ -notmatch ' (INFO|WARNING) ' } | ForEach-Object { Say $_ } }
    $seen = $lines.Count
    if (-not (docker ps -q -f "name=^/$Name$" -f status=running)) { throw "컨테이너가 멈췄습니다: docker logs $Name" }
    Start-Sleep -Seconds 2
  }
  throw '15분 안에 연결되지 않았습니다. 다시 실행해 주세요.'
}

# ---------- uv로 설치할 때 Docker로 깔린 이전 버전 정리 ----------
# 두 벌이 함께 돌면 유달리에 PC가 둘로 보이고 작업을 나눠 받는다. 컨테이너의 연결 토큰은 uv 쪽에 연결이 없을 때만
# 옮겨 써서(같은 PC 항목·모델 설정 유지) 다시 연결하지 않게 한다. 받은 모델(볼륨)은 남긴다.
function RemoveDockerInstall {
  if ((GetEnv 'UDALLY_UPDATE' '') -eq '1') { return }  # 자동 업데이트: 이미 uv로 옮겨 온 PC다
  if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { return }
  if (-not (Quiet docker @('info'))) { Say 'Docker가 꺼져 있어 Docker로 설치한 이전 버전이 있는지 확인하지 못했습니다. 있다면 Docker를 켠 뒤 이 명령을 다시 실행해 주세요.'; return }
  $linkFile = Join-Path $env:APPDATA 'udally-link\link.json'
  foreach ($n in @($Name, $LegacyName) | Select-Object -Unique) {
    if (-not (Quiet docker @('inspect', $n))) { continue }
    Say "Docker로 설치한 이전 버전(컨테이너 $n)을 지우고 uv 설치로 바꿉니다."
    if ($Dry) { Say "[dry-run] docker cp/rm $n"; continue }
    $tmp = Join-Path $env:TEMP "udally-link-$n.json"
    $moved = $false
    if (-not (Test-Path $linkFile)) {
      foreach ($f in '/cache/udally-link.json', '/cache/udally-stt.json') {
        if (Quiet docker @('cp', "${n}:$f", $tmp)) {
          New-Item -ItemType Directory -Force (Split-Path $linkFile) | Out-Null
          Move-Item -Force $tmp $linkFile; $moved = $true; break
        }
      }
    }
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $img = docker inspect -f '{{.Config.Image}}' $n 2>$null
    $vol = docker inspect -f '{{range .Mounts}}{{if eq .Destination "/cache"}}{{.Name}}{{end}}{{end}}' $n 2>$null
    $ErrorActionPreference = $old
    Quiet docker @('rm', '-f', $n) | Out-Null
    # 토큰을 옮기지 않았으면 컨테이너 쪽 연결을 유달리에서 끊는다(남은 PC 항목이 꺼진 채 보이지 않게)
    if (-not $moved -and $img -and $vol) { Quiet docker @('run', '--rm', '-v', "${vol}:/cache", $img, 'unlink') | Out-Null }
    if ($vol) { Say "받은 모델은 Docker 볼륨 $vol 에 남아 있습니다. 필요 없으면: docker volume rm $vol" }
  }
}

# ---------- uv 경로 ----------
function UvInstall($kind) {
  RemoveDockerInstall
  $bin = Join-Path $HOME '.local\bin'
  $env:Path = "$bin;$env:Path"
  if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Say "uv ${UvVersion}을 사용자 영역에 설치합니다."
    if ($Dry) { Say "[dry-run] irm https://astral.sh/uv/$UvVersion/install.ps1 | iex" }
    else { $env:UV_NO_MODIFY_PATH = '1'; Invoke-RestMethod "https://astral.sh/uv/$UvVersion/install.ps1" | Invoke-Expression }
  }
  $src = GetEnv 'UDALLY_SOURCE' ''
  if (-not $src) { if (-not $Commit) { throw '릴리스 값(커밋)이 비어 있습니다.' }; $src = "git+$Repo@$Commit" }
  $extra = '[tray]'; $with = @()  # tray = 알림 영역 아이콘
  if ($kind -eq 'cuda') { $extra = '[tray,cuda]' }
  elseif ($kind -eq 'openvino') { $extra = '[tray,openvino]' }
  elseif ($kind -eq 'rocm') {
    Say 'AMD GPU는 실험 지원입니다. CTranslate2 ROCm 휠과 AMD ROCm 7.2.1 휠을 받습니다(약 1.2GB).'
    $dir = Join-Path $env:LOCALAPPDATA 'udally-link'
    $zip = Join-Path $dir 'ct2-rocm.zip'
    $whlDir = Join-Path $dir 'ct2-rocm'
    if ($Dry) { $whl = Join-Path $whlDir 'ctranslate2.whl'; Say "[dry-run] download $Ct2RocmZip" }
    else {
      New-Item -ItemType Directory -Force $dir | Out-Null
      Invoke-WebRequest $Ct2RocmZip -OutFile $zip -UseBasicParsing
      if ((Get-FileHash $zip -Algorithm SHA256).Hash.ToLower() -ne $Ct2RocmSha256) { throw 'CTranslate2 ROCm 휠 검증 실패' }
      if (Test-Path $whlDir) { Remove-Item -Recurse -Force $whlDir }
      Expand-Archive $zip -DestinationPath $whlDir
      $whl = (Get-ChildItem $whlDir -Recurse -Filter 'ctranslate2-*-cp312-*win_amd64.whl' | Select-Object -First 1).FullName
    }
    $with = @('--with', $whl)
    foreach ($w in $RocmWheels) { $with += @('--with', $w) }
  }
  $legacyExe = Join-Path $bin "$LegacyName.exe"
  # 프로그램은 지워졌는데 옛 시작프로그램 바로가기만 남은 경우도 지운다
  if (-not $Dry) { Remove-Item -Force (Join-Path ([Environment]::GetFolderPath('Startup')) "$LegacyName.lnk") -ErrorAction SilentlyContinue }
  if (Test-Path $legacyExe) {
    Say "옛 이름 ${LegacyName}을 지우고 udally-link로 바꿉니다(연결 토큰은 그대로 옮겨 씁니다)."
    if ($Dry) { Say "[dry-run] stop $legacyExe, remove $LegacyName.lnk, uv tool uninstall $LegacyName" }
    else {
      Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $legacyExe } | Stop-Process -Force
      Remove-Item -Force (Join-Path ([Environment]::GetFolderPath('Startup')) "$LegacyName.lnk") -ErrorAction SilentlyContinue
      Quiet uv @('tool', 'uninstall', $LegacyName) | Out-Null
    }
  }
  Say "udally-link $Version ($kind, uv)를 설치합니다."
  # 실행 중이면 Windows가 exe를 잠가 uv가 덮어쓰지 못한다(업데이트 실패). 설치 전에 끈다(자식 python까지).
  if (-not $Dry) { Get-Process -Name 'udally-link' -ErrorAction SilentlyContinue | ForEach-Object { & cmd.exe /c "taskkill /PID $($_.Id) /T /F >nul 2>&1" } }
  $exe = Join-Path $bin 'udally-link.exe'
  InstallTool (@('tool', 'install', '--force', '--python', '3.12', "udally-link$extra @ $src") + $with) $exe
  SaveOptions
  $env:UDALLY_URL = $UdallyUrl
  if ((Run $exe @('connect', '--until-linked')) -ne 0) { throw '연결하지 못했습니다.' }
  # 자동 시작: 시작프로그램 폴더 바로가기. 관리자 권한 불필요.
  # 콘솔 창을 띄우지 않는다: conhost --headless(Windows 10 1809+)로 실행하고 로그는 파일(LINK_LOG_FILE)로 남긴다.
  $lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'udally-link.lnk'
  $conhost = Join-Path $env:SystemRoot 'System32\conhost.exe'
  $logFile = Join-Path $env:LOCALAPPDATA 'udally-link\link.log'
  $runArgs = "--headless `"$exe`" connect --tray"
  if ($Dry) { Say "[dry-run] 자동 시작=$AutoStart (log $logFile), 시작 메뉴·앱 목록 등록" }
  else {
    $dir = Join-Path $env:LOCALAPPDATA 'udally-link'
    $ico = Join-Path $dir 'udally-link.ico'
    $py = Join-Path (& uv tool dir) 'udally-link\Scripts\python.exe'
    & $py -c "import sys, tray; tray.image().save(sys.argv[1], sizes=[(16, 16), (32, 32), (48, 48)])" $ico
    function Shortcut($path) {
      $s = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
      $s.TargetPath = $conhost; $s.Arguments = $runArgs; $s.WindowStyle = 7; $s.IconLocation = $ico
      $s.Description = '유달리 링크: 내 PC로 회의 녹음 전사'; $s.Save()
    }
    if ($AutoStart) { Shortcut $lnk } else { Remove-Item -LiteralPath $lnk -ErrorAction SilentlyContinue }
    # 시작 메뉴: 꺼져 있으면 켜고, 켜져 있으면 유달리의 PC 화면을 연다
    Shortcut (Join-Path ([Environment]::GetFolderPath('Programs')) '유달리 링크.lnk')
    # 설정 → 앱 목록(사용자 영역, 관리자 권한 불필요). [제거]는 내려받아 둔 uninstall.ps1을 돌린다.
    $un = Join-Path $dir 'uninstall.ps1'
    try {  # 못 받아도 설치는 계속(앱 목록 [제거]만 이전 파일 또는 없음)
      Invoke-WebRequest "$UdallyUrl/link/uninstall.ps1" -OutFile $un -UseBasicParsing
      # Windows PowerShell 5.1은 BOM 없는 파일을 CP949로 읽는다 — 한글이 깨지지 않게 BOM을 붙인다
      [IO.File]::WriteAllText($un, [IO.File]::ReadAllText($un, [Text.Encoding]::UTF8), (New-Object Text.UTF8Encoding $true))
    } catch { Say "제거 스크립트를 받지 못했습니다: $_" }
    $key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\udally-link'
    New-Item -Path $key -Force | Out-Null
    @{ DisplayName = '유달리 링크'; DisplayVersion = $Version; Publisher = '유달리'; DisplayIcon = $ico
       InstallLocation = $dir; URLInfoAbout = "$UdallyUrl/settings/stt"
       UninstallString = "powershell.exe -NoProfile -ExecutionPolicy Bypass -Command `"& '$un'; Start-Sleep 5`"" }.GetEnumerator() |
      ForEach-Object { Set-ItemProperty -Path $key -Name $_.Key -Value $_.Value }
    foreach ($n in 'NoModify', 'NoRepair') { Set-ItemProperty -Path $key -Name $n -Value 1 -Type DWord }
    [Environment]::SetEnvironmentVariable('UDALLY_URL', $UdallyUrl, 'User')
    [Environment]::SetEnvironmentVariable('LINK_LOG_FILE', $logFile, 'User'); $env:LINK_LOG_FILE = $logFile
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe } | ForEach-Object { & cmd.exe /c "taskkill /PID $($_.Id) /T /F >nul 2>&1" }
    Start-Process $conhost -ArgumentList $runArgs -WindowStyle Hidden
  }
  Say '작업 표시줄 알림 영역(시계 옆)에 유달리 링크 아이콘이 생겼습니다. 시작 메뉴의 "유달리 링크"로 다시 켤 수 있고, 설정 → 앱에서 제거할 수 있습니다.'
  Say "로그는 $logFile 에 남습니다."
  if ($AutoStart) { Say '로그인할 때 자동으로 켜집니다(시작프로그램).' }
  else { Say '자동 시작을 껐습니다. 이번에는 연결을 시작합니다.' }
}

. SelectOptions
$kind = GpuKind
# 이미지 릴리스 전에는 실행 가능한 uv 설치를 사용한다.
if (-not $Digest['cpu'] -and -not (GetEnv 'UDALLY_IMAGE' '') -and $Force -ne 'docker') {
  $Force = 'uv'
  Say '공개 Docker 이미지 릴리스가 없어 uv로 설치합니다.'
}
$hasDocker = ($Force -ne 'uv') -and (Get-Command docker -ErrorAction SilentlyContinue) -and (Quiet docker @('info'))
if (($hasDocker -and $kind -ne 'rocm') -or $Force -eq 'docker') { DockerInstall $kind }
else {
  if ($Force -ne 'uv') { Say 'uv로 설치합니다(Docker 없음 또는 AMD GPU).' }
  UvInstall $kind
}
} finally {
  [Console]::OutputEncoding = $prevEnc
  if ($null -eq $prevPythonIoEncoding) {
    Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue
  } else {
    [Environment]::SetEnvironmentVariable('PYTHONIOENCODING', $prevPythonIoEncoding, 'Process')
  }
}
}
