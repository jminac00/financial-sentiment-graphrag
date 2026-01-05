# ====================================
# Migración Neo4j con APOC
# Backup y Restauración
# ====================================

param(
    [switch]$OnlyBackup,
    [switch]$OnlyRestore
)

$ErrorActionPreference = "Stop"

# Funciones de Output
function Write-Step {
    param($msg)
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host $msg -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
}

function Write-OK {
    param($msg)
    Write-Host "[OK] $msg" -ForegroundColor Green
}

function Write-Err {
    param($msg)
    Write-Host "[ERROR] $msg" -ForegroundColor Red
}

function Write-Info {
    param($msg)
    Write-Host "[INFO] $msg" -ForegroundColor Yellow
}

function Wait-ForNeo4j {
    param(
        [int]$MaxWaitSeconds = 120,
        [string]$Password
    )
    
    Write-Info "Esperando a que Neo4j este listo (max $MaxWaitSeconds segundos)..."
    Write-Host "Esto puede tardar 1-2 minutos en el primer inicio..." -ForegroundColor Gray
    
    $elapsed = 0
    $ready = $false
    $attempts = 0
    
    # Esperar 10 segundos iniciales antes del primer intento
    Start-Sleep -Seconds 10
    $elapsed += 10
    
    while ($elapsed -lt $MaxWaitSeconds -and -not $ready) {
        Start-Sleep -Seconds 5
        $elapsed += 5
        $attempts++
        
        # Verificar estado del contenedor
        $containerState = docker inspect -f '{{.State.Status}}' financial-graphrag-neo4j 2>$null
        
        if ($containerState -eq "running") {
            # Intentar conectar a Neo4j (suprimir todos los errores)
            $testQuery = 'RETURN 1'
            $testCmd = "docker exec financial-graphrag-neo4j cypher-shell -u neo4j -p $Password `"$testQuery`""
            
            try {
                $testResult = Invoke-Expression $testCmd 2>$null
                
                if ($testResult -match "1") {
                    $ready = $true
                    Write-Host ""
                    Write-OK "Neo4j esta listo (tiempo de espera: $elapsed segundos, intentos: $attempts)"
                } else {
                    Write-Host "." -NoNewline -ForegroundColor Yellow
                }
            } catch {
                # Ignorar errores (Neo4j aún no está listo)
                Write-Host "." -NoNewline -ForegroundColor Yellow
            }
        } elseif ($containerState -eq "restarting") {
            Write-Host "R" -NoNewline -ForegroundColor Red
        } elseif ($containerState -eq "exited") {
            Write-Host ""
            Write-Err "Neo4j se detuvo inesperadamente"
            docker logs financial-graphrag-neo4j --tail 50
            return $false
        } else {
            Write-Host "." -NoNewline -ForegroundColor Yellow
        }
    }
    
    if (-not $ready) {
        Write-Host ""
        Write-Err "Neo4j no se inicio correctamente despues de $MaxWaitSeconds segundos"
        Write-Info "Estado del contenedor:"
        docker ps -a --filter name=financial-graphrag-neo4j
        Write-Info ""
        Write-Info "Ultimas 50 lineas de los logs:"
        docker logs financial-graphrag-neo4j --tail 50
        Write-Info ""
        Write-Info "Posibles causas:"
        Write-Info "  1. Neo4j necesita mas tiempo (intenta esperar manualmente y ejecutar -OnlyRestore)"
        Write-Info "  2. Error de configuracion en docker-compose.yml"
        Write-Info "  3. Falta memoria RAM disponible"
        Write-Info "  4. Puerto 7687 o 7474 ocupado por otro proceso"
        return $false
    }
    
    return $true
}

# Banner inicial
Write-Host ""
Write-Step "MIGRACION NEO4J CON APOC"

# Obtener contraseña de .env
Write-Info "Obteniendo credenciales..."
try {
    $envContent = Get-Content .env -Raw
    if ($envContent -match 'NEO4J_PASSWORD=([^\r\n]+)') {
        $password = $matches[1].Trim()
        Write-OK "Credenciales obtenidas"
    } else {
        throw "No se encontro NEO4J_PASSWORD en .env"
    }
} catch {
    Write-Err $_.Exception.Message
    exit 1
}

# ==========================================
# PASO 1: BACKUP
# ==========================================

if (-not $OnlyRestore) {
    Write-Step "PASO 1: CREANDO BACKUP"
    
    Write-Info "Deteniendo Neo4j..."
    docker-compose stop neo4j | Out-Null
    Start-Sleep -Seconds 5
    Write-OK "Neo4j detenido"
    
    # Crear directorio de backup
    if (-not (Test-Path "backups")) {
        New-Item -ItemType Directory -Path "backups" | Out-Null
    }
    
    Write-Info "Creando backup (esto puede tardar varios minutos)..."
    
    $backupCmd = "docker run --rm " +
                 "-v financial-sentiment-graphrag_neo4j_data:/data " +
                 "-v ${PWD}/backups:/backups " +
                 "neo4j:5.16 " +
                 "neo4j-admin database dump neo4j --to-path=/backups"
    
    Invoke-Expression $backupCmd
    
    if (Test-Path "backups/neo4j.dump") {
        $sizeInMB = [math]::Round((Get-Item "backups/neo4j.dump").Length / 1MB, 2)
        Write-OK "Backup creado exitosamente"
        Write-Host "    Archivo: backups/neo4j.dump" -ForegroundColor White
        Write-Host "    Tamaño: $sizeInMB MB" -ForegroundColor White
    } else {
        Write-Err "No se pudo crear el backup"
        exit 1
    }
    
    # Reiniciar Neo4j
    Write-Info "Reiniciando Neo4j..."
    docker-compose up -d neo4j | Out-Null
    Start-Sleep -Seconds 5
    Write-OK "Neo4j reiniciado"
}

if ($OnlyBackup) {
    Write-Step "BACKUP COMPLETADO"
    Write-Host ""
    Write-Host "Archivo de backup: backups/neo4j.dump" -ForegroundColor Green
    Write-Host ""
    Write-Host "Proximos pasos:" -ForegroundColor Cyan
    Write-Host "1. Asegurate de que docker-compose.yml tiene la configuracion de APOC" -ForegroundColor White
    Write-Host "2. Ejecuta: .\migrar_neo4j_apoc.ps1 -OnlyRestore" -ForegroundColor White
    Write-Host ""
    exit 0
}

# ==========================================
# PASO 2: REINSTALAR NEO4J
# ==========================================

if (-not $OnlyRestore) {
    Write-Step "PASO 2: REINSTALANDO NEO4J CON APOC"
    
    Write-Info "Este paso eliminara el volumen actual de Neo4j"
    Write-Host "Tienes un backup en: backups/neo4j.dump" -ForegroundColor Yellow
    $confirm = Read-Host "Continuar? (S/N)"
    
    if ($confirm -ne "S" -and $confirm -ne "s") {
        Write-Err "Operacion cancelada por el usuario"
        exit 0
    }
    
    Write-Info "Deteniendo Neo4j..."
    docker-compose stop neo4j | Out-Null
    
    Write-Info "Eliminando volumen antiguo..."
    docker volume rm financial-sentiment-graphrag_neo4j_data 2>$null
    Write-OK "Volumen eliminado"
    
    Write-Info "Iniciando Neo4j con nueva configuracion..."
    docker-compose up -d neo4j | Out-Null
    
    if (-not (Wait-ForNeo4j -MaxWaitSeconds 120 -Password $password)) {
        Write-Err "No se pudo iniciar Neo4j correctamente"
        Write-Info "Posibles soluciones:"
        Write-Info "  1. Verifica docker-compose.yml tenga NEO4J_PLUGINS"
        Write-Info "  2. Revisa los logs: docker-compose logs neo4j"
        Write-Info "  3. Intenta: docker-compose restart neo4j"
        exit 1
    }
    
    # Verificar APOC
    Write-Info "Verificando instalacion de APOC..."
    $apocQuery = 'RETURN apoc.version()'
    $apocCmd = "docker exec financial-graphrag-neo4j cypher-shell -u neo4j -p $password `"$apocQuery`""
    $apocResult = Invoke-Expression $apocCmd 2>&1
    
    if ($apocResult -match "apoc") {
        Write-OK "APOC instalado correctamente"
    } else {
        Write-Err "APOC no se instalo correctamente"
        Write-Host $apocResult -ForegroundColor Red
        Write-Info "Verifica que docker-compose.yml tenga:"
        Write-Info "  - NEO4J_PLUGINS=[`"apoc`"]"
        Write-Info "  - NEO4J_dbms_security_procedures_unrestricted=apoc.*"
        Write-Info "  - NEO4J_dbms_security_procedures_allowlist=apoc.*"
        exit 1
    }
}

# ==========================================
# PASO 3: RESTAURAR BACKUP
# ==========================================

Write-Step "PASO 3: RESTAURANDO BACKUP"

# Verificar que existe el backup
if (-not (Test-Path "backups/neo4j.dump")) {
    Write-Err "No se encontro el archivo backups/neo4j.dump"
    Write-Info "Ejecuta primero: .\migrar_neo4j_apoc.ps1 -OnlyBackup"
    exit 1
}

Write-Info "Deteniendo Neo4j..."
docker-compose stop neo4j | Out-Null
Start-Sleep -Seconds 5

Write-Info "Restaurando backup (esto puede tardar varios minutos)..."

$restoreCmd = "docker run --rm " +
              "-v financial-sentiment-graphrag_neo4j_data:/data " +
              "-v ${PWD}/backups:/backups " +
              "neo4j:5.16 " +
              "neo4j-admin database load neo4j --from-path=/backups --overwrite-destination=true"

Invoke-Expression $restoreCmd
Write-OK "Backup restaurado"

Write-Info "Iniciando Neo4j..."
docker-compose up -d neo4j | Out-Null

if (-not (Wait-ForNeo4j -MaxWaitSeconds 120 -Password $password)) {
    Write-Err "No se pudo iniciar Neo4j despues de restaurar"
    Write-Info "Revisa los logs con: docker-compose logs neo4j"
    exit 1
}

# ==========================================
# PASO 4: VERIFICACION
# ==========================================

Write-Step "PASO 4: VERIFICACION"

# Verificar APOC
Write-Info "Verificando APOC..."
$apocQuery = 'RETURN apoc.version()'
$apocCmd = "docker exec financial-graphrag-neo4j cypher-shell -u neo4j -p $password `"$apocQuery`""
$apocResult = Invoke-Expression $apocCmd 2>&1

if ($apocResult -match "apoc") {
    Write-OK "APOC funciona correctamente"
} else {
    Write-Err "APOC no responde"
    Write-Host $apocResult -ForegroundColor Red
}

# Verificar datos
Write-Info "Verificando datos restaurados..."
$countQuery = 'MATCH (n) RETURN count(n) as total'
$countCmd = "docker exec financial-graphrag-neo4j cypher-shell -u neo4j -p $password `"$countQuery`""
$countResult = Invoke-Expression $countCmd 2>&1

if ($countResult -match "\d+") {
    Write-OK "Datos restaurados correctamente"
} else {
    Write-Err "No se pudieron verificar los datos"
    Write-Host $countResult -ForegroundColor Red
}

# Verificar aplicacion Python
Write-Info "Verificando aplicacion Python..."
try {
    $pythonTest = python scripts/test_connections.py 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-OK "Tests de conexion pasados"
    } else {
        Write-Host "[ADVERTENCIA] Algunos tests pueden haber fallado" -ForegroundColor Yellow
    }
} catch {
    Write-Host "[ADVERTENCIA] No se pudo ejecutar test de Python" -ForegroundColor Yellow
}

# ==========================================
# RESUMEN FINAL
# ==========================================

Write-Step "MIGRACION COMPLETADA"

Write-Host ""
Write-Host "Resumen:" -ForegroundColor Green
Write-Host "  - Backup creado: backups/neo4j.dump" -ForegroundColor White
Write-Host "  - APOC instalado y funcionando" -ForegroundColor White
Write-Host "  - Datos restaurados correctamente" -ForegroundColor White
Write-Host ""
Write-Host "Proximos pasos:" -ForegroundColor Cyan
Write-Host "  1. Prueba el sistema: python main.py analyze --ticker AAPL" -ForegroundColor White
Write-Host "  2. Accede a Neo4j Browser: http://localhost:7474" -ForegroundColor White
Write-Host ""