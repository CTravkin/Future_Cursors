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
}

function Assert-True([bool]$condition, [string]$message) {
    if (-not $condition) { throw $message }
}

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
    & $manageFiles 'install' $source $directory @('future_arrow.cur')
    Assert-True ([IO.File]::ReadAllText($owned) -eq 'owned') 'The cursor file was not installed'
    [IO.File]::WriteAllText($other, 'keep')
    [IO.File]::WriteAllText($unpacked, 'updated')
    & $manageFiles 'install' $source $directory @('future_arrow.cur')
    Assert-True ([IO.File]::ReadAllText($owned) -eq 'updated') 'Reinstall should replace the cursor file'
    & $manageFiles 'uninstall' '' $directory @('future_arrow.cur', 'future_working.ani')
    Assert-True (-not [IO.File]::Exists($owned)) 'The packaged cursor file was not removed'
    Assert-True ([IO.File]::ReadAllText($other) -eq 'keep') 'An unrelated file was touched'
    [IO.File]::Delete($other)
    & $manageFiles 'uninstall' '' $directory @('future_arrow.cur')
    Assert-True (-not [IO.Directory]::Exists($directory)) 'The empty theme directory was not removed'
    & $manageFiles 'uninstall' '' $directory @('future_arrow.cur')
} finally {
    [IO.File]::Delete($unpacked)
    [IO.Directory]::Delete($source)
    if ([IO.Directory]::Exists($directory)) {
        [IO.File]::Delete($owned)
        [IO.File]::Delete($other)
        [IO.Directory]::Delete($directory)
    }
}
