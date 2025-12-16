<?php
// Evitar mostrar errores
error_reporting(0);
ini_set('display_errors', 0);

session_start();
require_once 'config.php';

header('Content-Type: application/json');

// Obtener JSON desde el frontend
$input = json_decode(file_get_contents('php://input'), true);

if (!$input || !isset($input['answers']) || !isset($input['totalScore'])) {
    echo json_encode(['success' => false, 'message' => 'Datos incompletos']);
    exit;
}

// Intentar obtener userId de la sesión primero, si no está disponible usar el del JSON
$userId = null;
if (isset($_SESSION['user_id'])) {
    $userId = $_SESSION['user_id'];
} elseif (isset($input['userId']) && !empty($input['userId'])) {
    $userId = $input['userId'];
    // Validar que el userId existe en la base de datos
    try {
        $pdo = getConnection();
        $stmt = $pdo->prepare("SELECT Id_Usuario FROM tbl_usuario WHERE Id_Usuario = ?");
        $stmt->execute([$userId]);
        $user = $stmt->fetch();
        if (!$user) {
            echo json_encode(['success' => false, 'message' => 'Usuario no encontrado en la base de datos']);
            exit;
        }
    } catch (PDOException $e) {
        echo json_encode(['success' => false, 'message' => 'Error validando usuario: ' . $e->getMessage()]);
        exit;
    }
} else {
    echo json_encode(['success' => false, 'message' => 'Usuario no autenticado. Por favor, inicia sesión.']);
    exit;
}

$answers     = $input['answers'];
$totalScore  = $input['totalScore'];

// ----------------------------------------------------------------------
// 0. VERIFICAR SI EL USUARIO YA COMPLETÓ EL TEST
// ----------------------------------------------------------------------
try {
    $pdo = getConnection();
    
    // Verificar si el usuario ya tiene un historial completado
    $checkStmt = $pdo->prepare("
        SELECT Id_historial 
        FROM tbl_historial 
        WHERE Id_UsuarioFK = ? AND estado = 'Completado'
        LIMIT 1
    ");
    $checkStmt->execute([$userId]);
    $existingTest = $checkStmt->fetch(PDO::FETCH_ASSOC);
    
    if ($existingTest) {
        // El usuario ya completó el test, no permitir guardar de nuevo
        echo json_encode([
            'success' => false, 
            'message' => 'Ya has completado esta evaluación. Solo puedes realizarla una vez.',
            'already_completed' => true
        ]);
        exit;
    }
} catch(PDOException $e) {
    // Si hay error en la verificación, continuar (pero registrar el error)
    error_log('Error verificando test completado: ' . $e->getMessage());
}

// ----------------------------------------------------------------------
// 1. Crear un PROMPT PROFESIONAL para IA
// ----------------------------------------------------------------------

$prompt = "
Eres un analista experto en psicometría y comportamiento humano.
Evalúa habilidades blandas basadas en las respuestas del usuario.

Reglas del test:
1 = bajo
2 = medio
3 = alto

Aquí están las respuestas del usuario:
" . json_encode($answers, JSON_PRETTY_PRINT) . "

Puntaje total: $totalScore

Quiero que generes:

1. La habilidad blanda más fuerte del usuario.
2. La habilidad blanda más débil.
3. Un análisis profesional (4–6 líneas), claro y fácil de leer.
4. Una recomendación concreta para mejorar la habilidad más débil.
5. NO devuelvas JSON, solo texto limpio en este formato:
6. IMPORTANTE: NO menciones el puntaje numérico en tu respuesta. Solo describe las habilidades y características del perfil.

Habilidad más fuerte: …
Habilidad más débil: …
Análisis: …
Recomendación: …
";

// ----------------------------------------------------------------------
// 2. Guardar HISTORIAL y RESPUESTAS
// ----------------------------------------------------------------------

try {
    $pdo = getConnection();
    $pdo->beginTransaction();

    // Crear historial
    $stmt = $pdo->prepare("
        INSERT INTO tbl_historial (Id_UsuarioFK, fecha, estado) 
        VALUES (?, CURDATE(), 'Completado')
    ");
    $stmt->execute([$userId]);
    $historialId = $pdo->lastInsertId();

    // Guardar cada respuesta del usuario
    $stmt = $pdo->prepare("
        INSERT INTO tbl_respuestas (Id_historial, pregunta, respuesta, puntaje) 
        VALUES (?, ?, ?, ?)
    ");

    foreach ($answers as $answer) {
        $stmt->execute([
            $historialId,
            $answer['question'],
            $answer['answer'],
            $answer['score']
        ]);
    }

// ----------------------------------------------------------------------
// 3. LLAMAR A LA API DE IA EN PHP (reemplaza Flask)
// ----------------------------------------------------------------------

    // Incluir las funciones de análisis de IA
    require_once __DIR__ . '/ai_analysis_functions.php';
    
    // Intentar usar APIs externas primero
    $analysis = null;
    
    // Intentar OpenRouter (modelos gratuitos)
    if (function_exists('tryOpenRouterFree')) {
        $result = tryOpenRouterFree($prompt, getenv('OPENROUTER_API_KEY') ?: '');
        if ($result && strlen(trim($result)) > 10) {
            $analysis = preg_replace('/\n\s*\n\s*\n+/', "\n\n", $result);
            $analysis = preg_replace('/ +/', ' ', $analysis);
            $analysis = trim($analysis);
        }
    }
    
    // Si OpenRouter falló, intentar Groq
    if (!$analysis && function_exists('tryGroqAPI')) {
        $groqKey = getenv('GROQ_API_KEY') ?: '';
        if ($groqKey) {
            $result = tryGroqAPI($prompt, $groqKey);
            if ($result && strlen(trim($result)) > 10) {
                $analysis = preg_replace('/\n\s*\n\s*\n+/', "\n\n", $result);
                $analysis = preg_replace('/ +/', ' ', $analysis);
                $analysis = trim($analysis);
            }
        }
    }
    
    // Si Groq falló, intentar Together AI
    if (!$analysis && function_exists('tryTogetherAI')) {
        $togetherKey = getenv('TOGETHER_API_KEY') ?: '';
        if ($togetherKey) {
            $result = tryTogetherAI($prompt, $togetherKey);
            if ($result && strlen(trim($result)) > 10) {
                $analysis = preg_replace('/\n\s*\n\s*\n+/', "\n\n", $result);
                $analysis = preg_replace('/ +/', ' ', $analysis);
                $analysis = trim($analysis);
            }
        }
    }
    
    // Si todas las APIs fallaron, usar respuesta de fallback
    if (!$analysis && function_exists('generateFallbackResponse')) {
        $analysis = generateFallbackResponse($prompt);
    } elseif (!$analysis) {
        // Último recurso: mensaje genérico
        $analysis = "Habilidad más fuerte: Comunicación\nHabilidad más débil: Trabajo en equipo\n\nAnálisis: Basado en las respuestas proporcionadas, se observa un perfil equilibrado con fortalezas en comunicación y áreas de mejora en colaboración.\n\nRecomendación: Participar en talleres de trabajo en equipo y buscar oportunidades de colaboración en proyectos grupales.";
    }

// ----------------------------------------------------------------------
// 4. Guardar el resultado final (puntaje + análisis IA)
// ----------------------------------------------------------------------

    $stmt = $pdo->prepare("
        INSERT INTO tbl_resultados (Id_historiaLFK, puntaje_total, resultado_final, fecha_registro) 
        VALUES (?, ?, ?, NOW())
    ");

    $stmt->execute([$historialId, $totalScore, $analysis]);

    $pdo->commit();

// ----------------------------------------------------------------------
// 5. Respuesta al Frontend
// ----------------------------------------------------------------------

    echo json_encode([
        'success' => true,
        'message' => 'Resultados guardados correctamente',
        'analysis' => $analysis
    ]);

} catch (PDOException $e) {

    if ($pdo->inTransaction()) {
        $pdo->rollback();
    }

    echo json_encode([
        'success' => false,
        'message' => 'Error guardando resultados',
        'error'   => $e->getMessage()
    ]);
}
