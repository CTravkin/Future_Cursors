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
Reset-ActiveCursorTheme $settings $directory { throw 'Inactive scheme was changed' }
Assert-True ($settings.GetValue('') -eq 'Future Black') 'The other scheme should remain active'
Assert-True ($settings.GetValue('Arrow') -eq 'C:\Example\other.cur') 'The other cursor was changed'

# A customized scheme may still refer to a file from the theme being removed.
$settings.SetValue('IBeam', "$directory\future_beam.cur")
$settings.SetValue('Pan', "$directory\future_move.cur")
Reset-ActiveCursorTheme $settings $directory { $state.Reloads++ }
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
    Reset-ActiveCursorTheme $settings $directory { throw 'Cannot refresh cursors' }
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

# Updating a currently applied scheme must restore its files before reloading the old pointers.
$rollbackAccount = [TestCursorRegistry]::new()
$rollbackScheme = 'Future Rollback'
$rollbackDirectory = Join-Path $profileA "Future Cursors\$rollbackScheme"
$rollbackArrow = Join-Path $rollbackDirectory $cursorFile
[IO.File]::WriteAllText((Join-Path $source $cursorFile), 'previous cursor')
Invoke-CursorSetup 'install' $rollbackScheme @($cursorFile) $source $profileA $windows $rollbackAccount {}
$oldRegistration = $rollbackAccount.Schemes.GetValue($rollbackScheme)
[IO.File]::WriteAllText((Join-Path $source $cursorFile), 'replacement cursor')
$newRole = 'future_busy.ani'
[IO.File]::WriteAllText((Join-Path $source $newRole), 'new animation')
$reloads = @{ Bytes = @() }
$caught = $false
try {
    Invoke-CursorSetup 'install' $rollbackScheme @($cursorFile, $newRole) $source $profileA $windows $rollbackAccount {
        $reloads.Bytes += [IO.File]::ReadAllText($rollbackArrow)
        if ($reloads.Bytes.Count -eq 1) { throw 'Cursor reload failed during update' }
    }
} catch {
    $caught = $_.Exception.Message -eq 'Cursor reload failed during update'
}
Assert-True $caught 'The failed update must be reported to the caller'
Assert-True ([IO.File]::ReadAllText($rollbackArrow) -eq 'previous cursor') 'A failed update left the replacement cursor on disk'
Assert-True (-not [IO.File]::Exists((Join-Path $rollbackDirectory $newRole))) 'A failed update left a newly added file'
Assert-True ($rollbackAccount.Schemes.GetValue($rollbackScheme) -eq $oldRegistration) 'A failed update overwrote the saved registration'
Assert-True ($rollbackAccount.Settings.GetValue('Arrow') -eq $rollbackArrow) 'A failed update changed the active cursor path'
Assert-True (($reloads.Bytes -join ',') -eq 'replacement cursor,previous cursor') 'The previous files were not restored before reapplying the previous scheme'

# A failure after replacing a file, but before applying registry settings, must also restore it.
[void][IO.Directory]::CreateDirectory((Join-Path $rollbackDirectory $newRole))
$failed = $false
try {
    Invoke-CursorSetup 'install' $rollbackScheme @($cursorFile, $newRole) $source $profileA $windows $rollbackAccount {
        throw 'The update should not attempt to reload when a file cannot be replaced'
    }
} catch {
    $failed = $_.Exception -is [IO.IOException] -or $_.Exception.InnerException -is [IO.IOException]
    if (-not $failed) { throw }
}
Assert-True $failed 'The installer did not report a blocked cursor path'
Assert-True ([IO.File]::ReadAllText($rollbackArrow) -eq 'previous cursor') 'An interrupted file update left the replacement cursor on disk'
Assert-True ([IO.Directory]::Exists((Join-Path $rollbackDirectory $newRole))) 'Rollback removed an unrelated directory'
Assert-True ($rollbackAccount.Schemes.GetValue($rollbackScheme) -eq $oldRegistration) 'The interrupted update changed the saved scheme'

# Failed first-time setup must leave no scheme directory or saved entry.
$freshScheme = 'Future Fresh Failure'
$failed = $false
try {
    Invoke-CursorSetup 'install' $freshScheme @($cursorFile) $source $profileA $windows $rollbackAccount -reusesName $true -reload {
        if ($rollbackAccount.Settings.GetValue('') -eq $freshScheme) { throw 'Cannot activate the new scheme' }
    }
} catch {
    $failed = $_.Exception.Message -eq 'Cannot activate the new scheme'
}
Assert-True $failed 'The installer did not report the fresh installation failure'
Assert-True (-not [IO.Directory]::Exists((Join-Path $profileA "Future Cursors\$freshScheme"))) 'A failed first installation left theme files behind'
Assert-True ($null -eq $rollbackAccount.Schemes.GetValue($freshScheme)) 'A failed first installation left a registered scheme behind'
Assert-True ($rollbackAccount.Settings.GetValue('') -eq $rollbackScheme) 'A failed first installation changed the active theme'

# Exercise the generated Poise script against isolated files and registry objects.
$text = [IO.File]::ReadAllText($env:POISE_TEST_SETUP)
$body = ($text -split '(?m)^# PowerShell\r?$', 2)[1]
. ([scriptblock]::Create(($body -split '(?m)^# Run cursor setup\r?$', 2)[0]))
Assert-True ($body.Contains('$windows = $null')) 'Poise should only manage per-user registrations'
$poise = [TestCursorRegistry]::new()
$name = 'Poise Amber Dark'
$external = Join-Path $windows "Cursors\$name\poise_arrow.cur"
$poise.Settings.SetValue('', $name)
$poise.Settings.SetValue('Arrow', $external)
$poise.Schemes.SetValue($name, $external)
$declarations = ($body -split '(?m)^# Run cursor setup\r?$', 2)[1]
$names = [regex]::Matches($declarations, "'(poise_[a-z]+\.(?:cur|ani))'")
$files = @($names | ForEach-Object { $_.Groups[1].Value })
Assert-True ($files.Count -eq 17) 'Unexpected number of Poise cursors'
Invoke-CursorSetup 'uninstall' $name $files '' $profileA $null $poise { throw 'Unrelated scheme reset' }
Assert-True ($poise.Schemes.GetValue($name) -eq $external) 'Unrelated scheme unregistered'
$source = Split-Path $env:POISE_TEST_SETUP
Invoke-CursorSetup 'install' $name $files $source $profileA $null $poise {}
$installed = Join-Path $profileA "Poise\$name"
Assert-True ($poise.Settings.GetValue('Arrow') -eq "$installed\poise_arrow.cur") 'Incorrect Poise path'
Assert-True ($poise.Schemes.GetValue($name).Split(',').Count -eq 17) 'Incomplete Poise registration'
Invoke-CursorSetup 'uninstall' $name $files '' $profileA $null $poise {}
Assert-True (-not [IO.Directory]::Exists($installed)) 'Poise files remained after removal'
Assert-True ($null -eq $poise.Schemes.GetValue($name)) 'Poise registration remained after removal'
Assert-True ($poise.Settings.GetValue('') -eq 'Windows Aero') 'Poise remained active after removal'
