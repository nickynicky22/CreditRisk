<#
.SYNOPSIS
    Applique les migrations CreditRisk AI à la base, après une sauvegarde complète.

.DESCRIPTION
    Le compte applicatif n'a aucun droit DDL : les migrations doivent être
    exécutées par le propriétaire de la base (généralement `postgres`). Ce script
    automatise ce qui était fait à la main dans PgAdmin :

      1. vérifie que psql et pg_dump répondent ;
      2. sauvegarde la base (format personnalisé, restaurable avec pg_restore) ;
      3. refuse de continuer si la sauvegarde est absente ou vide ;
      4. applique les migrations une par une, en s'arrêtant à la première erreur ;
      5. vérifie que les objets attendus existent et affiche leur état.

    Aucun mot de passe n'est écrit sur le disque. Il est demandé une fois s'il
    n'est pas déjà fourni par PGPASSWORD ou par un fichier pgpass
    (%APPDATA%\postgresql\pgpass.conf).

.PARAMETER IncludeDataFixes
    Applique aussi les scripts de données (doublon d'identité, fiche en double,
    rattachement d'agence). Ils sont idempotents, mais 0005 attribue une agence
    provisoire aux lignes sans agence : à n'utiliser qu'en connaissance de cause.

.EXAMPLE
    .\migrate.ps1 -DryRun
    Affiche les commandes sans rien exécuter.

.EXAMPLE
    .\migrate.ps1
    Sauvegarde la base puis applique 0001, 0002 et 0003.

.EXAMPLE
    .\migrate.ps1 -IncludeDataFixes -BackupDirectory D:\sauvegardes
    Inclut les scripts de données et range la sauvegarde ailleurs.
#>
[CmdletBinding()]
param(
    [string]$Database = "creditrisk_ai",
    [string]$DbUser = "postgres",
    [string]$DbHostName = "localhost",
    [int]$Port = 5432,
    [string]$BackupDirectory = "",
    [switch]$IncludeDataFixes,
    [switch]$DryRun,
    [switch]$NoPromptPassword
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version 2.0

# PSScriptRoot n'est pas garanti à la liaison des paramètres avec -File.
if ([string]::IsNullOrWhiteSpace($BackupDirectory)) {
    $BackupDirectory = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\..\backups"))
}

# Ordre d'application. Toute nouvelle migration doit être ajoutée ici : le
# script ne devine pas l'ordre à partir des noms de fichiers.
$SchemaMigrations = @(
    "0001_p0_correctifs.sql",
    "0002_lot2_teg_identite_etats.sql",
    "0002_neutraliser_pd_max.sql",
    "0003_lot1_perimetres.sql"
)
# Les lots 3A, 3C et 5B (anciens scripts 0006 à 0008) sont désormais créés par
# la chaîne Alembic : ne pas les réintroduire dans cette liste.
$DataMigrations = @(
    "0002a_lot2_doublon_identite.sql",
    "0004_lot2_doublon_client.sql",
    "0005_lot1_agences_donnees_existantes.sql"
)

$MigrationDirectory = Join-Path $PSScriptRoot "migrations"
$script:InjectedPassword = $false

function Find-PgTool {
    param([Parameter(Mandatory = $true)][string]$Name)

    $command = Get-Command "$Name.exe" -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }

    foreach ($root in @("C:\Program Files\PostgreSQL", "C:\Program Files (x86)\PostgreSQL")) {
        if (-not (Test-Path $root)) { continue }
        $candidates = Get-ChildItem $root -Directory |
            Sort-Object { [int]($_.Name -replace '[^0-9].*$', '') } -Descending |
            ForEach-Object { Join-Path $_.FullName "bin\$Name.exe" } |
            Where-Object { Test-Path $_ }
        if ($candidates) { return @($candidates)[0] }
    }
    throw "$Name.exe introuvable. Installez les outils clients PostgreSQL ou ajoutez son dossier bin au PATH."
}

function Invoke-Psql {
    param([Parameter(Mandatory = $true)][string[]]$PsqlArgs)

    if ($DryRun) {
        Write-Host ("[dry-run] psql " + ($PsqlArgs -join " ")) -ForegroundColor DarkGray
        return
    }
    # psql écrit ses NOTICE sur stderr : avec ErrorActionPreference = Stop,
    # PowerShell 5.1 transformerait un simple avertissement en erreur fatale.
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $output = & $script:Psql -w -X -v ON_ERROR_STOP=1 -h $DbHostName -p $Port -U $DbUser -d $Database @PsqlArgs 2>&1
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previous
    }
    if ($code -ne 0) {
        throw "psql a échoué (code $code) :`n$($output -join "`n")"
    }
    return $output
}

function Request-PasswordIfNeeded {
    if ($NoPromptPassword -or $DryRun) { return }
    if ($env:PGPASSWORD) { return }
    $pgpass = Join-Path $env:APPDATA "postgresql\pgpass.conf"
    if (Test-Path $pgpass) { return }

    $secure = Read-Host -AsSecureString "Mot de passe PostgreSQL pour '$DbUser' (non enregistré)"
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $env:PGPASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
        $script:InjectedPassword = $true
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    }
}

try {
    $script:Psql = Find-PgTool -Name "psql"
    $PgDump = Find-PgTool -Name "pg_dump"

    Write-Host "PostgreSQL : $script:Psql" -ForegroundColor Cyan
    Write-Host "Base cible : $Database sur $DbHostName`:$Port (rôle $DbUser)" -ForegroundColor Cyan

    Request-PasswordIfNeeded

    # --- 1. Connexion -------------------------------------------------------
    $who = Invoke-Psql -PsqlArgs @("-tAc", "select current_user || ' / ' || current_database()")
    if (-not $DryRun) {
        Write-Host ("Connecté : " + (($who -join "").Trim())) -ForegroundColor Green
    }

    # --- 2. Sauvegarde ------------------------------------------------------
    if (-not (Test-Path $BackupDirectory)) {
        if ($DryRun) {
            Write-Host "[dry-run] création du dossier $BackupDirectory" -ForegroundColor DarkGray
        } else {
            New-Item -ItemType Directory -Path $BackupDirectory -Force | Out-Null
        }
    }
    $stamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $backupPath = Join-Path $BackupDirectory ("{0}_{1}.dump" -f $Database, $stamp)
    $dumpArgs = @(
        "--format=custom",
        "--compress=6",
        "--file=$backupPath",
        "-h", $DbHostName, "-p", "$Port", "-U", $DbUser, "-d", $Database
    )

    if ($DryRun) {
        Write-Host "[dry-run] pg_dump $($dumpArgs -join ' ')" -ForegroundColor DarkGray
    } else {
        Write-Host "Sauvegarde en cours…" -ForegroundColor Cyan
        $previous = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        try {
            $dumpOutput = & $PgDump -w @dumpArgs 2>&1
            $dumpCode = $LASTEXITCODE
        } finally {
            $ErrorActionPreference = $previous
        }
        if ($dumpCode -ne 0) {
            throw "pg_dump a échoué (code $dumpCode) : aucune migration lancée.`n$($dumpOutput -join "`n")"
        }
        if (-not (Test-Path $backupPath)) { throw "Sauvegarde absente après pg_dump : arrêt." }
        $size = (Get-Item $backupPath).Length
        if ($size -lt 1024) { throw "Sauvegarde suspecte ($size octets) : arrêt avant migration." }
        Write-Host ("Sauvegarde : {0} ({1:N0} Ko)" -f $backupPath, ($size / 1KB)) -ForegroundColor Green
    }

    # --- 3. Migrations ------------------------------------------------------
    $files = @($SchemaMigrations)
    if ($IncludeDataFixes) { $files += $DataMigrations }

    $applied = @()
    foreach ($fileName in $files) {
        $path = Join-Path $MigrationDirectory $fileName
        if (-not (Test-Path $path)) { throw "Migration introuvable : $path" }
        Write-Host "-> $fileName" -ForegroundColor Cyan
        Invoke-Psql -PsqlArgs @("-q", "-f", $path) | Out-Null
        $applied += $fileName
        if (-not $DryRun) { Write-Host "  appliquée" -ForegroundColor Green }
    }

    # --- 4. Vérification ----------------------------------------------------
    $verification = @"
select 'colonnes_teg' as controle,
       count(*)::text as valeur,
       'attendu 4' as attendu
from information_schema.columns
where table_schema = 'public' and table_name = 'loan_applications'
  and column_name in ('fees_fcfa','insurance_fcfa','commission_fcfa','other_fees_fcfa')
union all
select 'table_transitions', coalesce(to_regclass('public.application_status_transitions')::text, 'absente'), 'présente'
union all
select 'index_identite', coalesce((select indexname from pg_indexes
        where schemaname='public' and indexname='uq_identification_document'), 'absent'), 'présent'
union all
select 'declencheur', coalesce((select tgname from pg_trigger
        where tgrelid='loan_applications'::regclass and tgname='trg_application_status_guard'), 'absent'), 'présent'
union all
select 'colonnes_agence', count(*)::text, 'attendu 3'
from information_schema.columns
where table_schema='public' and column_name='agency'
  and table_name in ('users','customers','loan_applications');
"@
    if ($DryRun) {
        Write-Host "[dry-run] vérification finale du schéma" -ForegroundColor DarkGray
    } else {
        Write-Host "`nVérification du schéma :" -ForegroundColor Cyan
        $report = Invoke-Psql -PsqlArgs @("-c", $verification)
        $report | ForEach-Object { Write-Host $_ }
    }

    Write-Host "`nTerminé. Migrations appliquées : $($applied -join ', ')" -ForegroundColor Green
    if (-not $DryRun) { Write-Host "Sauvegarde conservée : $backupPath" -ForegroundColor Green }
} finally {
    if ($script:InjectedPassword) {
        Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
    }
}
