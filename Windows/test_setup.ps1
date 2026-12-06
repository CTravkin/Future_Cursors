$ErrorActionPreference = 'Stop'
$text = [IO.File]::ReadAllText($env:FUTURE_TEST_SETUP)
$body = ($text -split '(?m)^# PowerShell\r?$', 2)[1]
$null = [scriptblock]::Create($body)
. ([scriptblock]::Create(($body -split '(?m)^# Run cursor setup\r?$', 2)[0]))

class TestCursorSettings {
    [hashtable]$Values = @{}
    [hashtable]$Kinds = @{}

    [string[]] GetValueNames() { return @($this.Values.Keys) }
    [object] GetValue([string]$name) { return $this.Values[$name] }
    [object] GetValue([string]$name, [object]$default, [string]$options) {
        if ($this.Values.ContainsKey($name)) { return $this.Values[$name] }
        return $default
    }
    [string] GetValueKind([string]$name) { return $this.Kinds[$name] }
    [void] SetValue([string]$name, [object]$value) { $this.SetValue($name, $value, 'String') }
    [void] SetValue([string]$name, [object]$value, [string]$kind) {
        $this.Values[$name] = $value
        $this.Kinds[$name] = $kind
    }
    [void] DeleteValue([string]$name, [bool]$throwOnMissingValue) {
        $this.Values.Remove($name)
        $this.Kinds.Remove($name)
    }
    [void] Dispose() {}
}

class TestCursorRegistry {
    [TestCursorSettings]$Settings = [TestCursorSettings]::new()
    [TestCursorSettings]$Schemes = [TestCursorSettings]::new()

    [TestCursorSettings] OpenSubKey([string]$key, [bool]$writable) {
        return $this.CreateSubKey($key)
    }
    [TestCursorSettings] CreateSubKey([string]$key) {
        if ($key -eq 'Control Panel\Cursors') { return $this.Settings }
        if ($key -eq 'Control Panel\Cursors\Schemes') { return $this.Schemes }
        throw "Unexpected registry key: $key"
    }
}

function Assert-True([bool]$condition, [string]$message) {
    if (-not $condition) { throw $message }
}

Assert-True ($body -notmatch '(?i)-Verb\s+RunAs') 'Cursor setup should run without requesting elevation'

$id = [Guid]::NewGuid().ToString('N')
$directory = Join-Path ([IO.Path]::GetTempPath()) "Future cursors test $id"
$settings = [TestCursorSettings]::new()
$state = @{ Reloads = 0 }
$settings.SetValue('', 'Future Black')
$settings.SetValue('Arrow', 'C:\Example\other.cur')
$settings.SetValue('CursorBaseSize', 48, 'DWord')
Reset-ActiveCursorTheme $settings 'Future Cyan' $directory { throw 'Inactive scheme was changed' }
Assert-True ($settings.GetValue('') -eq 'Future Black') 'The other scheme should remain active'
Assert-True ($settings.GetValue('Arrow') -eq 'C:\Example\other.cur') 'The other cursor was changed'

# A customized scheme may still refer to a file from the theme being removed.
$settings.SetValue('IBeam', "$directory\future_beam.cur")
$settings.SetValue('Pan', "$directory\future_move.cur")
Reset-ActiveCursorTheme $settings 'Future Cyan' $directory { $state.Reloads++ }
Assert-True ($settings.GetValue('') -eq 'Windows Aero') 'The Windows scheme was not selected'
Assert-True ($settings.GetValue('Scheme Source') -eq 2) 'The scheme must be marked as built-in'
Assert-True ($settings.GetValue('Pan') -eq '') 'A custom role still refers to an owned file'
Assert-True ($settings.GetValue('CursorBaseSize') -eq 48) 'Pointer accessibility size was modified'
Assert-True ($state.Reloads -eq 1) 'The native refresh must be called once'

$newPaths = @(1..17 | ForEach-Object { "$directory\future_$_.cur" })
Set-ActiveCursorTheme $settings 'Future Cyan' 1 $newPaths @() { $state.Reloads++ }
Assert-True ($settings.GetValue('') -eq 'Future Cyan') 'The installed scheme was not selected'
Assert-True ($settings.GetValue('Scheme Source') -eq 1) 'The installed scheme must be marked as a user scheme'
Assert-True ($settings.GetValue('Arrow') -eq $newPaths[0]) 'The first cursor role was not applied'
Assert-True ($settings.GetValue('Person') -eq $newPaths[16]) 'The last cursor role was not applied'
Assert-True ($state.Reloads -eq 2) 'Installing a scheme must also reload cursors'
$failed = $false
try {
    Reset-ActiveCursorTheme $settings 'Future Cyan' $directory { throw 'Cannot refresh cursors' }
} catch {
    $failed = $_.Exception.Message -eq 'Cannot refresh cursors'
}
Assert-True $failed 'A native refresh failure must abort removal'
Assert-True ($settings.GetValue('') -eq 'Future Cyan') 'The saved scheme was not restored'
Assert-True ($settings.GetValue('Arrow') -eq $newPaths[0]) 'The saved pointer was not restored'

$source = "$directory source"
[void][IO.Directory]::CreateDirectory($source)
$unpacked = Join-Path $source 'future_arrow.cur'
$owned = Join-Path $directory 'future_arrow.cur'
$other = Join-Path $directory 'another.cur'
try {
    [IO.File]::WriteAllText($unpacked, 'owned')
    Update-CursorFiles 'install' $source $directory @('future_arrow.cur')
    Assert-True ([IO.File]::ReadAllText($owned) -eq 'owned') 'The cursor file was not installed'
    [IO.File]::WriteAllText($other, 'keep')
    [IO.File]::WriteAllText($unpacked, 'updated')
    Update-CursorFiles 'install' $source $directory @('future_arrow.cur')
    Assert-True ([IO.File]::ReadAllText($owned) -eq 'updated') 'Reinstall should replace the cursor file'
    Update-CursorFiles 'uninstall' '' $directory @('future_arrow.cur', 'future_working.ani')
    Assert-True (-not [IO.File]::Exists($owned)) 'The packaged cursor file was not removed'
    Assert-True ([IO.File]::ReadAllText($other) -eq 'keep') 'An unrelated file was touched'
    [IO.File]::Delete($other)
    Update-CursorFiles 'uninstall' '' $directory @('future_arrow.cur')
    Assert-True (-not [IO.Directory]::Exists($directory)) 'The empty theme directory was not removed'
    Update-CursorFiles 'uninstall' '' $directory @('future_arrow.cur')
} finally {
    [IO.File]::Delete($unpacked)
    [IO.Directory]::Delete($source)
    if ([IO.Directory]::Exists($directory)) {
        [IO.File]::Delete($owned)
        [IO.File]::Delete($other)
        [IO.Directory]::Delete($directory)
    }
}

$profiles = $env:FUTURE_TEST_PROFILES
$profileA = Join-Path $profiles 'profile A'
$profileB = Join-Path $profiles 'profile B'
$windows = Join-Path $profiles 'Windows'
$source = Join-Path $profiles 'extracted'
$legacy = Join-Path $windows 'Cursors\Future Cyan'
foreach ($folder in @($profileA, $profileB, $source, $legacy)) {
    [void][IO.Directory]::CreateDirectory($folder)
}
$cursorFile = 'future_arrow.cur'
$legacyPath = Join-Path $legacy $cursorFile
[IO.File]::WriteAllText($legacyPath, 'shared legacy cursor')
[IO.File]::WriteAllText((Join-Path $source $cursorFile), 'new cursor')

$accountA = [TestCursorRegistry]::new()
$accountB = [TestCursorRegistry]::new()
foreach ($account in @($accountA, $accountB)) {
    $account.Settings.SetValue('', 'Future Cyan')
    $account.Settings.SetValue('Arrow', $legacyPath)
    $account.Schemes.SetValue('Future Cyan', $legacyPath)
}

# Removing a legacy theme changes only the invoking user's registry.
$accountB.Settings.SetValue('', 'Custom legacy pointers')
Invoke-CursorSetup 'uninstall' 'Future Cyan' @($cursorFile) $source $profileB $windows $accountB {}
Assert-True ($accountB.Settings.GetValue('') -eq 'Windows Aero') 'The active legacy theme was not switched'
Assert-True ($null -eq $accountB.Schemes.GetValue('Future Cyan')) 'The legacy scheme remained registered'
Assert-True ($accountA.Schemes.GetValue('Future Cyan') -eq $legacyPath) 'Another user lost their legacy registration'
Assert-True ([IO.File]::ReadAllText($legacyPath) -eq 'shared legacy cursor') 'Shared legacy files were touched'

# Updates from 1.0.1 and fresh installations both write to a private profile path.
Invoke-CursorSetup 'install' 'Future Cyan' @($cursorFile) $source $profileA $windows $accountA {}
Invoke-CursorSetup 'install' 'Future Cyan' @($cursorFile) $source $profileB $windows $accountB {}
$installedA = Join-Path $profileA 'Future Cursors\Future Cyan\future_arrow.cur'
$installedB = Join-Path $profileB 'Future Cursors\Future Cyan\future_arrow.cur'
Assert-True ($accountA.Settings.GetValue('Arrow') -eq $installedA) 'The update still uses shared files'
Assert-True ($accountA.Schemes.GetValue('Future Cyan') -eq $installedA) 'The saved legacy registration was not migrated'
Assert-True ($accountB.Schemes.GetValue('Future Cyan') -eq $installedB) 'The other scheme is outside its profile'

Invoke-CursorSetup 'uninstall' 'Future Cyan' @($cursorFile) $source $profileA $windows $accountA {}
Assert-True (-not [IO.File]::Exists($installedA)) 'Uninstall did not remove the current profile files'
Assert-True ([IO.File]::ReadAllText($installedB) -eq 'new cursor') 'Uninstall touched the other profile files'
Assert-True ($accountB.Settings.GetValue('Arrow') -eq $installedB) 'Uninstall changed the other profile settings'
Assert-True ([IO.File]::Exists($legacyPath)) 'Uninstall removed a legacy shared file'

# The new black Future Dark must not uninstall the white theme that used its name.
$oldDark = Join-Path $profileA 'Future Cursors\Future Dark'
[void][IO.Directory]::CreateDirectory($oldDark)
$oldDarkArrow = Join-Path $oldDark $cursorFile
[IO.File]::WriteAllText($oldDarkArrow, 'old white cursor')
$accountA.Settings.SetValue('', 'Future Dark')
$accountA.Settings.SetValue('Arrow', $oldDarkArrow)
$accountA.Schemes.SetValue('Future Dark', $oldDarkArrow)
Invoke-CursorSetup 'uninstall' 'Future Dark' @($cursorFile) $source $profileA $windows $accountA { throw 'The old white scheme was changed' } $true
Assert-True ([IO.File]::ReadAllText($oldDarkArrow) -eq 'old white cursor') 'The old white cursor files were touched'
Assert-True ($accountA.Schemes.GetValue('Future Dark') -eq $oldDarkArrow) 'The old white scheme lost its registration'

Invoke-CursorSetup 'install' 'Future Dark' @($cursorFile) $source $profileA $windows $accountA {} $true
Assert-True ([IO.File]::ReadAllText($oldDarkArrow) -eq 'new cursor') 'The new dark theme was not installed'
Invoke-CursorSetup 'uninstall' 'Future Dark' @($cursorFile) $source $profileA $windows $accountA {} $true
Assert-True ($accountA.Settings.GetValue('') -eq 'Windows Aero') 'The new dark theme remained active'
Assert-True ($null -eq $accountA.Schemes.GetValue('Future Dark')) 'The new dark theme remained registered'
Assert-True (-not [IO.Directory]::Exists($oldDark)) 'The new dark theme files were not removed'

# An edition uses an independent registration and install directory in the same account.
$sameAccount = [TestCursorRegistry]::new()
Invoke-CursorSetup 'install' 'Future' @($cursorFile) $source $profileA $windows $sameAccount {}
Invoke-CursorSetup 'install' 'Future Legacy' @($cursorFile) $source $profileA $windows $sameAccount {}
$legacyEditionPath = Join-Path $profileA 'Future Cursors\Future Legacy\future_arrow.cur'
Invoke-CursorSetup 'uninstall' 'Future' @($cursorFile) $source $profileA $windows $sameAccount { throw 'The other edition was reloaded' }
Assert-True ($sameAccount.Settings.GetValue('') -eq 'Future Legacy') 'The other edition stopped being active'
Assert-True ($sameAccount.Schemes.GetValue('Future Legacy') -eq $legacyEditionPath) 'The other edition lost its registration'
Assert-True ([IO.File]::Exists($legacyEditionPath)) 'The other edition lost its cursor files'
