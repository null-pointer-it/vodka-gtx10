param([switch]$SelfTest)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework
[xml]$layout = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
    Title="GRAPPA   /   Pascal" Width="980" Height="684" MinWidth="780" MinHeight="565"
    WindowStartupLocation="CenterScreen" Background="#0C0B0A" Foreground="#F5F2EE" FontFamily="Segoe UI" FontSize="15">
  <Window.Resources>
    <Style TargetType="Button">
      <Setter Property="Background" Value="#26221F"/><Setter Property="Foreground" Value="#F5F2EE"/>
      <Setter Property="FontWeight" Value="SemiBold"/><Setter Property="Padding" Value="20,12"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="Button">
        <Border Name="B" Background="{TemplateBinding Background}" CornerRadius="7" Padding="{TemplateBinding Padding}">
          <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
        </Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="B" Property="Opacity" Value=".8"/></Trigger>
          <Trigger Property="IsEnabled" Value="False"><Setter TargetName="B" Property="Opacity" Value=".45"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate></Setter.Value></Setter>
    </Style>
    <Style TargetType="RadioButton">
      <Setter Property="Foreground" Value="#F5F2EE"/><Setter Property="Margin" Value="0,6"/>
      <Setter Property="VerticalContentAlignment" Value="Center"/>
    </Style>
    <Style TargetType="CheckBox">
      <Setter Property="Foreground" Value="#F5F2EE"/><Setter Property="Margin" Value="0,7"/>
      <Setter Property="VerticalContentAlignment" Value="Center"/>
    </Style>
    <Style TargetType="ListBoxItem">
      <Setter Property="Cursor" Value="Hand"/><Setter Property="Foreground" Value="#C5BCB4"/>
      <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="ListBoxItem">
        <Border Name="Item" Padding="16,12" Background="Transparent" Margin="0,2" CornerRadius="6">
          <ContentPresenter/>
        </Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="Item" Property="Background" Value="#26221F"/></Trigger>
          <Trigger Property="IsSelected" Value="True"><Setter Property="Foreground" Value="#FF9348"/><Setter TargetName="Item" Property="Background" Value="#352013"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate></Setter.Value></Setter>
    </Style>
    <Style x:Key="Card" TargetType="Border">
      <Setter Property="CornerRadius" Value="9"/><Setter Property="Background" Value="#1C1917"/>
      <Setter Property="BorderBrush" Value="#332D29"/><Setter Property="BorderThickness" Value="1"/>
      <Setter Property="Padding" Value="20,15"/><Setter Property="Margin" Value="0,0,0,14"/>
    </Style>
    <Style x:Key="H" TargetType="TextBlock">
      <Setter Property="FontSize" Value="28"/><Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="Margin" Value="0,0,0,20"/>
    </Style>
    <Style x:Key="Label" TargetType="TextBlock">
      <Setter Property="FontWeight" Value="SemiBold"/><Setter Property="Foreground" Value="#FF9348"/>
      <Setter Property="FontSize" Value="12"/><Setter Property="Margin" Value="0,0,0,8"/>
    </Style>
  </Window.Resources>
  <DockPanel>
    <Border DockPanel.Dock="Left" Width="192" Background="#141210" Padding="14,24" BorderThickness="0,0,1,0" BorderBrush="#2A2522">
      <DockPanel>
        <StackPanel DockPanel.Dock="Top" Margin="14,0,0,30">
          <TextBlock Text="GRAPPA" FontWeight="Bold" FontSize="25"/>
          <TextBlock Text="PASCAL   /   GTX 10" Foreground="#F97316" FontSize="11"/>
        </StackPanel>
        <TextBlock DockPanel.Dock="Bottom" Margin="14,0" Text="Series S   /   DX12" Foreground="#A89F96" FontSize="12"/>
        <ListBox Name="Nav" Background="Transparent" BorderThickness="0" SelectedIndex="0">
          <ListBoxItem Content="&#9654;    Gioca"/><ListBoxItem Content="&#9881;    Impostazioni"/>
          <ListBoxItem Content="&#9636;    Salvataggi"/><ListBoxItem Content="&#9678;    Sistema"/>
          <ListBoxItem Content="&#8801;    Log e risultati"/>
        </ListBox>
      </DockPanel>
    </Border>
    <Border DockPanel.Dock="Bottom" Padding="24,16" Background="#141210" BorderBrush="#2A2522" BorderThickness="0,1,0,0">
      <DockPanel>
        <Button DockPanel.Dock="Right" Name="Play" Content="&#9654;    Gioca" Background="#F97316" Foreground="#140900" Width="152" IsDefault="True"/>
        <TextBlock Name="Status" VerticalAlignment="Center" TextWrapping="Wrap" Foreground="#D8D1CB" FontSize="13" Margin="0,0,16,0"/>
      </DockPanel>
    </Border>
    <ScrollViewer VerticalScrollBarVisibility="Auto" Padding="30,22">
      <Grid Name="Pages">
        <StackPanel>
          <TextBlock Style="{StaticResource H}" Text="Gioca"/>
          <Border Style="{StaticResource Card}"><StackPanel>
            <TextBlock Style="{StaticResource Label}" Text="PROFILO DI AVVIO"/>
            <RadioButton Name="NewBuild" IsChecked="True" Content="Geometry 5   /   MVFG 2.3"/>
            <RadioButton Name="Previous" Content="Geometry 4   /   MVFG 2.2"/>
            <RadioButton Name="Baseline" Content="Geometry 2 Indirect   /   MVFG 2.2"/>
          </StackPanel></Border>
          <Border Style="{StaticResource Card}"><StackPanel>
            <TextBlock Style="{StaticResource Label}" Text="SESSIONE    /    1920 x 1080"/>
            <CheckBox Name="Generation" IsChecked="True" Content="Generazione fotogrammi   2x"/>
            <CheckBox Name="Benchmark" Content="Benchmark   /   45 secondi"/>
            <TextBlock TextWrapping="Wrap" Foreground="#BFB6AD" FontSize="13" Margin="0,4">Dopo 10 s di gioco, percorri lo stesso tragitto per 45 s. Il risultato appare alla chiusura del gioco.</TextBlock>
          </StackPanel></Border>
          <TextBlock Name="Last" TextWrapping="Wrap" Foreground="#D4CCC5"/>
        </StackPanel>
        <StackPanel Visibility="Collapsed">
          <TextBlock Style="{StaticResource H}" Text="Impostazioni"/>
          <Border Style="{StaticResource Card}"><StackPanel>
            <TextBlock Style="{StaticResource Label}" Text="UPSCALER    /    SOLO PER QUESTA SESSIONE"/>
            <RadioButton Name="DefaultScale" IsChecked="True" Content="Usa impostazioni del gioco (F10)"/>
            <RadioButton Name="Quality" Content="FSR Quality   /   1280 x 720"/>
            <RadioButton Name="Ultra" Content="FSR Ultra Quality   /   77%"/>
            <RadioButton Name="Balanced" Content="FSR Balanced   /   58%"/>
            <TextBlock TextWrapping="Wrap" Foreground="#BFB6AD" Margin="0,12,0,0">FSR Native non disponibile su questa build Series S.</TextBlock>
          </StackPanel></Border>
        </StackPanel>
        <StackPanel Visibility="Collapsed">
          <TextBlock Style="{StaticResource H}" Text="Salvataggi"/>
          <Border Style="{StaticResource Card}"><StackPanel>
            <TextBlock Style="{StaticResource Label}" Text="ARCHIVIO LOCALE GRAPPA"/>
            <TextBlock Name="SavePath" TextWrapping="Wrap" Margin="0,0,0,18"/>
            <Button Name="Saves" Content="Apri cartella salvataggi" HorizontalAlignment="Left"/>
          </StackPanel></Border>
        </StackPanel>
        <StackPanel Visibility="Collapsed">
          <TextBlock Style="{StaticResource H}" Text="Sistema"/>
          <Border Style="{StaticResource Card}"><StackPanel>
            <TextBlock Style="{StaticResource Label}" Text="COMPONENTI LOCALI"/>
            <TextBlock Name="Components" LineHeight="30" TextWrapping="Wrap"/>
          </StackPanel></Border>
        </StackPanel>
        <StackPanel Visibility="Collapsed">
          <TextBlock Style="{StaticResource H}" Text="Log e risultati"/>
          <Button Name="Logs" Content="Apri cartella log" HorizontalAlignment="Left" Margin="0,0,0,18"/>
          <Border Style="{StaticResource Card}"><StackPanel>
            <TextBlock Style="{StaticResource Label}" Text="ULTIMO BENCHMARK"/>
            <TextBlock Name="Results" TextWrapping="Wrap" LineHeight="26"/>
          </StackPanel></Border>
        </StackPanel>
      </Grid>
    </ScrollViewer>
  </DockPanel>
</Window>
'@
$window = [Windows.Markup.XamlReader]::Load([Xml.XmlNodeReader]::new($layout))
$newBuild = $window.FindName('NewBuild')
$previous = $window.FindName('Previous')
$generation = $window.FindName('Generation')
$status = $window.FindName('Status')
$play = $window.FindName('Play')
$logs = Join-Path $PSScriptRoot 'logs'
$nav=$window.FindName('Nav')
$pages=$window.FindName('Pages')
$nav.Add_SelectionChanged({
    for($i=0;$i -lt $pages.Children.Count;$i++){
        $pages.Children[$i].Visibility=if($nav.SelectedIndex -eq $i){'Visible'}else{'Collapsed'}
    }
})
$saves=Join-Path $PSScriptRoot 'state\data\7952987A\saves'
$window.FindName('SavePath').Text=$saves
$window.FindName('Saves').IsEnabled=Test-Path -LiteralPath $saves
$window.FindName('Saves').Add_Click({Invoke-Item -LiteralPath $saves})
$window.FindName('Components').Text=(@('grappa-geometry5.exe','grappa-geometry4.exe','grappa-mvfg22.exe','d3d12.dll','D3D12\D3D12Core.dll','fsr\amd_fidelityfx_loader_dx12.dll','GRAPPA-Benchmark.ps1')|ForEach-Object {
    if(Test-Path -LiteralPath (Join-Path $PSScriptRoot $_)){"OK       $_"}else{"Manca       $_"}
}) -join [Environment]::NewLine
function Show-Report {
    $result=$window.FindName('Results')
    $last=$window.FindName('Last')
    $result.Text='Nessun benchmark completato.'
    $last.Text=''
    if(!(Test-Path -LiteralPath $logs)){return}
    $file=Get-ChildItem -LiteralPath $logs -Filter 'benchmark-*.json'|Sort-Object LastWriteTime -Descending|Select-Object -First 1
    if(!$file){return}
    try {
        $r=Get-Content -Raw -LiteralPath $file.FullName|ConvertFrom-Json
        $last.Text="Ultimo test    /    $($r.RealFPS) FPS reali    /    $($r.TotalFPS) totali    /    $($r.MeanMS) ms"
        $result.Text=@($r.Profile,$file.LastWriteTime.ToString('dd/MM/yyyy HH:mm'),$last.Text,
            "1% low   $($r.Low1FPS) FPS     /     Scarti   $($r.Dropped)",
            "P50   $($r.P50MS) ms     /     P95   $($r.P95MS) ms     /     P99   $($r.P99MS) ms",
            "Draw per frame   $($r.Draws)     /     Render   $($r.Render)",
            "Command list   $($r.ListsMS) ms     /     Preparazione   $($r.PrepMS) ms") -join [Environment]::NewLine
    }catch{$result.Text='Report non leggibile.'}
}
Show-Report
function Set-LaunchOptions {
    $env:LARP_HITCH_MS=$null
    $env:LARP_UPSCALER=$null
    $env:LARP_UPSCALER_SCALE=$null
    $script:bench=$window.FindName('Benchmark').IsChecked
    if($script:bench){$env:LARP_HITCH_MS='1'}
    $scales=@{Quality='0.6666667'; Ultra='0.77'; Balanced='0.58'}
    foreach($choice in $scales.Keys){
        if($window.FindName($choice).IsChecked){
            $env:LARP_UPSCALER='fsr'
            $env:LARP_UPSCALER_SCALE=$scales[$choice]
        }
    }
}
function Get-GameCommand {
    $scriptName = if ($newBuild.IsChecked) { 'GRAPPA-Geometry5.cmd' } elseif ($previous.IsChecked) { 'GRAPPA-Geometry4.cmd' } else { 'GRAPPA-MVFG22.cmd' }
    if ($generation.IsChecked) { return $scriptName }
    return "$scriptName base"
}
function Test-GameBusy {
    return [bool](Get-Process -Name 'grappa-*','vodka','meshemu-conv' -ErrorAction SilentlyContinue)
}
$window.FindName('Logs').Add_Click({
    if (Test-Path -LiteralPath $logs) { Invoke-Item -LiteralPath $logs }
    else { $status.Text = 'Nessun log disponibile.' }
})
$play.Add_Click({
    try {
        if (Test-GameBusy) { throw 'Gioco o convertitore attivo. Attendi la chiusura.' }
        $exe = if ($newBuild.IsChecked) { 'grappa-geometry5.exe' } elseif ($previous.IsChecked) { 'grappa-geometry4.exe' } else { 'grappa-mvfg22.exe' }
        if ($newBuild.IsChecked -and !(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'GRAPPA-Geometry4.cmd'))) { throw 'File mancante - GRAPPA-Geometry4.cmd' }
        foreach ($file in @($exe, 'GRAPPA-MVFG22.cmd', 'Play-GTX10.cmd', 'GRAPPA-Profile.cmd', (Get-GameCommand).Split(' ')[0])) {
            if (!(Test-Path -LiteralPath (Join-Path $PSScriptRoot $file))) { throw "File mancante - $file" }
        }
        $env:GRAPPA_GEOMETRY_V4 = $null
        $env:GRAPPA_GEOMETRY_V5 = $null
        $env:GRAPPA_MVFG23 = $null
        Set-LaunchOptions
        $script:profile=Get-GameCommand
        $script:started=[DateTime]::Now
        $play.IsEnabled = $false
        $status.Text = 'Sessione in corso. Lascia aperta la console del gioco.'
        $script:gameProcess = Start-Process -FilePath $env:ComSpec -WorkingDirectory $PSScriptRoot -ArgumentList "/d /c $script:profile" -PassThru
        $pages.Children[0].IsEnabled=$false
        $pages.Children[1].IsEnabled=$false
        $timer.Start()
    } catch { $play.IsEnabled = $true; $status.Text = $_.Exception.Message }
})
$timer = [Windows.Threading.DispatcherTimer]::new()
$timer.Interval = [TimeSpan]::FromSeconds(1)
$timer.Add_Tick({
    if ($script:gameProcess.HasExited) {
        $timer.Stop()
        $play.IsEnabled = $true
        $pages.Children[0].IsEnabled=$true
        $pages.Children[1].IsEnabled=$true
        $status.Text = if ($script:gameProcess.ExitCode -eq 0) { 'Sessione terminata.' } else { 'Avvio interrotto. Controlla i log.' }
        if($script:bench -and $script:gameProcess.ExitCode -eq 0){
            try{
                $log=Get-ChildItem -LiteralPath $logs -Filter 'vodka-gtx10-*.log' | Where-Object LastWriteTime -ge $script:started | Sort-Object LastWriteTime -Descending | Select-Object -First 1
                if(!$log){throw 'Log della sessione assente.'}
                $status.Text=& (Join-Path $PSScriptRoot 'GRAPPA-Benchmark.ps1') -Log $log.FullName -Profile $script:profile
                Show-Report
                $nav.SelectedIndex=4
            }catch{$status.Text=$_.Exception.Message}
        }
        $script:gameProcess.Dispose()
    }
})
if ($SelfTest) {
    foreach($i in 1,2,3,4,0){
        $nav.SelectedIndex=$i
        if($pages.Children[$i].Visibility -ne 'Visible'){throw 'Scheda non disponibile'}
    }
    $window.FindName('Benchmark').IsChecked=$true
    $window.FindName('Quality').IsChecked=$true
    Set-LaunchOptions
    if($env:LARP_HITCH_MS -ne '1' -or $env:LARP_UPSCALER_SCALE -ne '0.6666667'){throw 'Benchmark errato'}
    $window.FindName('Benchmark').IsChecked=$false
    $window.FindName('DefaultScale').IsChecked=$true
    Set-LaunchOptions
    if($env:LARP_HITCH_MS -or $env:LARP_UPSCALER){throw 'Impostazioni residue'}
    foreach ($choice in @('NewBuild','Previous','Baseline')) {
        $window.FindName($choice).IsChecked = $true
        foreach ($fg in @($true,$false)) {
            $generation.IsChecked = $fg
            $expected = @{NewBuild='GRAPPA-Geometry5.cmd';Previous='GRAPPA-Geometry4.cmd';Baseline='GRAPPA-MVFG22.cmd'}[$choice]
            if (!$fg) { $expected += ' base' }
            if ((Get-GameCommand) -ne $expected) { throw 'Profilo errato' }
            Get-GameCommand
        }
    }
    $window.Close()
    return
}
$status.Text = if (Test-GameBusy) { 'Gioco o convertitore attivo.' } else { 'Pronto per giocare.' }
try { [void]$window.ShowDialog() } finally { $timer.Stop() }
