# Windows PowerShell 5.1 reads the Chinese interface text using the UTF-8 BOM.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()

function Show-SetupWindow {
    $player = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
    $mpv = Join-Path $player 'mpv.exe'
    if (!(Test-Path -LiteralPath $mpv -PathType Leaf)) {
        throw '找不到 mpv.exe。请完整解压发行包，再从 MPV 文件夹打开首次设置。'
    }

    $options = @(
        @{ Title = 'Whisper · CPU'; Action = 'Whisper'; Args = '-Device cpu'
           Description = '在没有兼容 NVIDIA 显卡的电脑上，从视频配音生成字幕。Whisper 的 CPU 和 CUDA 选项共用模型，切换时可复用已下载的文件。' }
        @{ Title = 'Whisper · NVIDIA CUDA'; Action = 'Whisper'; Args = '-Device cuda'
           Description = '用兼容的 NVIDIA 显卡加速字幕识别。请先安装支持 CUDA 的显卡驱动；也可以选择 Whisper 的 CPU 选项。' }
        @{ Title = '画质增强 · NVIDIA RTX'; Action = 'VapourSynth'
           Description = '安装 VapourSynth、插件和模型，用于 RTX 画质增强。首次下载约 2.71 GiB，解包和生成 TensorRT 引擎还需要额外空间。' }
        @{ Title = 'Qwen · NVIDIA CUDA'; Action = 'Qwen'
           Description = '安装 Qwen3-ASR 的运行环境和模型，用于识别字幕。需要兼容的 NVIDIA 显卡和 CUDA 驱动。' }
        @{ Title = 'SenseVoice · NVIDIA CUDA'; Action = 'SenseVoice'
           Description = '安装 SenseVoiceSmall 的运行环境和模型，用于识别字幕。需要兼容的 NVIDIA 显卡和 CUDA 驱动。' }
        @{ Title = '迁移旧版资料'; Action = 'Migrate'
           Description = '浏览并选中旧版播放器的 mpv.exe，再勾选要带到新版的资料。遇到同名文件时保留新版文件。' }
    )
    $ink = [Drawing.ColorTranslator]::FromHtml('#17243A')
    $muted = [Drawing.ColorTranslator]::FromHtml('#43536A')
    $accent = [Drawing.ColorTranslator]::FromHtml('#2354B4')
    $surface = [Drawing.Color]::White
    $form = [Windows.Forms.Form]::new()
    $font = [Drawing.Font]::new('Microsoft YaHei UI', 10)
    $headingFont = [Drawing.Font]::new($font.FontFamily, 21, [Drawing.FontStyle]::Bold)
    $detailFont = [Drawing.Font]::new($font.FontFamily, 14, [Drawing.FontStyle]::Bold)
    $logFont = [Drawing.Font]::new('Consolas', 10)

    function Add-Control([Windows.Forms.Control]$Parent, [Windows.Forms.Control]$Control, [string]$Text,
        [int]$X, [int]$Y, [int]$Width, [int]$Height) {
        $Control.Text = $Text
        $Control.SetBounds($X, $Y, $Width, $Height)
        $Parent.Controls.Add($Control)
        return ,$Control
    }

    $form.Text = 'MPV 首次设置'
    $form.ClientSize = [Drawing.Size]::new(760, 440)
    $form.AutoScaleDimensions = [Drawing.SizeF]::new(96, 96)
    $form.AutoScaleMode = 'Dpi'
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.StartPosition = 'CenterScreen'
    $form.Font = $font
    $form.ForeColor = $ink
    $form.BackColor = [Drawing.ColorTranslator]::FromHtml('#EFF4FA')

    $title = Add-Control $form ([Windows.Forms.Label]::new()) 'MPV 首次设置' 24 18 680 42
    $title.Font = $headingFont
    $intro = Add-Control $form ([Windows.Forms.Label]::new()) '普通播放开箱即用。需要时，再安装组件或迁移旧版资料。' 26 63 680 21
    $intro.ForeColor = $muted

    $null = Add-Control $form ([Windows.Forms.Label]::new()) '选择要做的事' 26 107 238 23
    $list = Add-Control $form ([Windows.Forms.ListBox]::new()) '' 24 133 226 250
    $list.AccessibleName = '选择要做的事'
    $list.IntegralHeight = $false
    $list.ItemHeight = 34
    $list.DrawMode = 'OwnerDrawFixed'
    $list.BorderStyle = 'None'
    $list.Add_DrawItem({
        param($sender, $item)
        if ($item.Index -lt 0) { return }
        $item.DrawBackground()
        $bounds = $item.Bounds
        $bounds.Inflate(-12, 0)
        [Windows.Forms.TextRenderer]::DrawText($item.Graphics, $sender.Items[$item.Index].ToString(),
            $item.Font, $bounds, $item.ForeColor, 'Left,VerticalCenter,EndEllipsis,NoPrefix')
        $item.DrawFocusRectangle()
    })
    foreach ($option in $options) { $null = $list.Items.Add($option.Title) }

    $pane = Add-Control $form ([Windows.Forms.Panel]::new()) '' 266 104 470 280
    $pane.BackColor = $surface
    $heading = Add-Control $pane ([Windows.Forms.Label]::new()) '' 18 14 434 30
    $heading.Font = $detailFont
    $description = Add-Control $pane ([Windows.Forms.Label]::new()) '' 18 57 434 118
    $description.ForeColor = $muted
    $source = Add-Control $pane ([Windows.Forms.TextBox]::new()) '' 18 136 326 29
    $source.AccessibleName = '旧版播放器文件夹'
    $source.ReadOnly = $true
    $browse = Add-Control $pane ([Windows.Forms.Button]::new()) '浏览…' 352 133 100 31
    $personal = Add-Control $pane ([Windows.Forms.CheckBox]::new()) '复制播放进度、字幕和个人文件' 18 180 434 26
    $private = Add-Control $pane ([Windows.Forms.CheckBox]::new()) '保存旧 local.conf 的副本，供之后核对' 18 214 434 26
    $progress = Add-Control $pane ([Windows.Forms.ProgressBar]::new()) '' 18 54 434 6
    $progress.AccessibleName = '任务进度'
    $log = Add-Control $pane ([Windows.Forms.TextBox]::new()) '' 18 72 434 190
    $log.AccessibleName = '任务详情'
    $log.Multiline = $true
    $log.ScrollBars = 'Vertical'
    $log.ReadOnly = $true
    $log.BackColor = $surface
    $log.Font = $logFont
    $progress.Visible = $log.Visible = $false

    $status = Add-Control $form ([Windows.Forms.Label]::new()) '' 24 398 488 36
    $status.ForeColor = $muted
    $close = Add-Control $form ([Windows.Forms.Button]::new()) '关闭' 523 396 94 32
    $run = Add-Control $form ([Windows.Forms.Button]::new()) '安装' 629 396 107 32
    $run.FlatStyle = 'Flat'
    $run.FlatAppearance.BorderSize = 0
    $run.BackColor = $accent
    $run.ForeColor = $surface
    $form.AcceptButton = $run
    $form.CancelButton = $close

    $task = @{ Process = $null; Output = @(); Failed = $false }
    $timer = [Windows.Forms.Timer]::new()
    $timer.Interval = 120

    function Update-RunButton {
        if ($list.SelectedIndex -lt 0 -or $task.Process) { $run.Enabled = $false; return }
        $migrating = $options[$list.SelectedIndex].Action -eq 'Migrate'
        $run.Enabled = !$migrating -or ($source.Text -and ($personal.Checked -or $private.Checked))
        $run.Text = if ($task.Failed -and $migrating) { '修改选择' } elseif ($task.Failed) {
            '重试'
        } elseif ($migrating) { '迁移' } else { '安装' }
    }

    function Show-Selection {
        $option = $options[$list.SelectedIndex]
        $migrating = $option.Action -eq 'Migrate'
        $task.Failed = $false
        $heading.Text = $option.Title
        $description.Text = $option.Description
        $description.Height = if ($migrating) { 63 } else { 118 }
        $description.Visible = $true
        $log.Visible = $progress.Visible = $false
        $source.Visible = $browse.Visible = $personal.Visible = $private.Visible = $migrating
        $status.Text = if ($migrating) { '请选择旧版目录和要迁移的资料。' } else { '安装所选组件时会下载运行环境和模型。' }
        Update-RunButton
    }

    $list.Add_SelectedIndexChanged({ if ($list.SelectedIndex -ge 0) { Show-Selection } })
    $personal.Add_CheckedChanged({ Update-RunButton })
    $private.Add_CheckedChanged({ Update-RunButton })
    $browse.Add_Click({
        $dialog = [Windows.Forms.OpenFileDialog]::new()
        try {
            $dialog.Title = '选择旧版播放器的 mpv.exe'
            $dialog.Filter = 'mpv.exe|mpv.exe'
            $dialog.InitialDirectory = $source.Text
            $dialog.RestoreDirectory = $true
            if ($dialog.ShowDialog($form) -eq 'OK') {
                $source.Text = Split-Path $dialog.FileName -Parent
                Update-RunButton
            }
        } finally {
            $dialog.Dispose()
        }
    })
    $close.Add_Click({ $form.Close() })
    $form.Add_FormClosing({
        param($sender, $eventArgs)
        if ($task.Process -and $eventArgs.CloseReason -eq 'UserClosing') { $eventArgs.Cancel = $true }
    })

    $run.Add_Click({
        if ($task.Process) { return }
        $option = $options[$list.SelectedIndex]
        if ($task.Failed -and $option.Action -eq 'Migrate') {
            Show-Selection
            $null = $browse.Focus()
            return
        }
        $arguments = '-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "{0}" -Action {1} -WindowOutput' -f
            (Join-Path $PSScriptRoot 'first-setup.ps1'), $option.Action
        if ($option.Action -eq 'Migrate') {
            $selection = if ($personal.Checked -and $private.Checked) { 'All' } elseif ($personal.Checked) {
                'PersonalFiles'
            } else {
                'PrivateConfig'
            }
            $from = $source.Text -replace '\\+$', '$0$0'
            $arguments += ' -From "{0}" -MigrationSelection {1}' -f $from, $selection
        } elseif ($option.Args) {
            $arguments += ' ' + $option.Args
        }
        $process = [Diagnostics.Process]::new()
        $process.StartInfo.FileName = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $process.StartInfo.Arguments = $arguments
        $process.StartInfo.WorkingDirectory = $player
        $process.StartInfo.UseShellExecute = $false
        $process.StartInfo.CreateNoWindow = $true
        $process.StartInfo.RedirectStandardOutput = $true
        $process.StartInfo.RedirectStandardError = $true
        $process.StartInfo.StandardOutputEncoding = [Text.Encoding]::UTF8
        $process.StartInfo.StandardErrorEncoding = [Text.Encoding]::UTF8
        try {
            $null = $process.Start()
        } catch {
            $process.Dispose()
            $null = [Windows.Forms.MessageBox]::Show($form, $_.Exception.Message, '无法启动安装任务', 'OK', 'Error')
            return
        }
        $task.Process = $process
        $task.Output = foreach ($reader in @($process.StandardOutput, $process.StandardError)) {
            @{ Reader = $reader; Pending = $reader.ReadLineAsync() }
        }
        $list.Enabled = $run.Enabled = $close.Enabled = $false
        $description.Visible = $source.Visible = $browse.Visible = $personal.Visible = $private.Visible = $false
        $log.Clear()
        $log.Visible = $progress.Visible = $true
        $progress.Style = 'Marquee'
        $status.Text = if ($option.Action -eq 'Migrate') { '正在迁移资料…' } else { '正在安装组件…' }
        $timer.Start()
    })
    $timer.Add_Tick({
        $lines = [Text.StringBuilder]::new()
        foreach ($stream in $task.Output) {
            # Limit each tick so native tool output cannot block painting the window.
            for ($i = 0; $i -lt 80 -and $stream.Pending -and $stream.Pending.IsCompleted; $i++) {
                $line = $stream.Pending.GetAwaiter().GetResult()
                if ($null -eq $line) { $stream.Pending = $null; break }
                $null = $lines.AppendLine($line)
                $stream.Pending = $stream.Reader.ReadLineAsync()
            }
        }
        if ($lines.Length) {
            if ($log.TextLength -gt 200000) { $log.Text = $log.Text.Substring($log.TextLength - 100000) }
            $log.AppendText($lines.ToString())
        }
        if (!$task.Process.HasExited -or ($task.Output | Where-Object { $_.Pending })) { return }
        $timer.Stop()
        $code = $task.Process.ExitCode
        $task.Process.Dispose()
        $task.Process = $null
        $task.Failed = $code -ne 0
        $progress.Style = 'Continuous'
        $progress.Value = if ($task.Failed) { 0 } else { 100 }
        $migrating = $options[$list.SelectedIndex].Action -eq 'Migrate'
        $status.Text = if ($task.Failed -and $migrating) {
            "迁移失败（退出码 $code）。可查看详情或修改选择。"
        } elseif ($task.Failed) {
            "安装失败（退出码 $code）。可查看详情后重试。"
        } elseif ($migrating) {
            '迁移完成。可以打开新版播放器检查资料。'
        } else {
            '安装完成。请重新打开播放器。'
        }
        $list.Enabled = $close.Enabled = $true
        Update-RunButton
    })
    $list.SelectedIndex = 0
    $form.ActiveControl = $list
    try {
        $null = $form.ShowDialog()
    } finally {
        $timer.Dispose()
        $form.Dispose()
        $font.Dispose()
        $headingFont.Dispose()
        $detailFont.Dispose()
        $logFont.Dispose()
    }
}

try {
    Show-SetupWindow
} catch {
    $null = [Windows.Forms.MessageBox]::Show($_.Exception.Message, 'MPV 首次设置', 'OK', 'Error')
    exit 1
}
