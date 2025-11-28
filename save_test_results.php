<?php
// Evitar mostrar errores
error_reporting(0);
ini_set('display_errors', 0);

session_start();
require_once 'config.php';

header('Content-Type: application/json');

// Verificar sesión
if (!isset($_SESSION['user_id'])) {
    echo json_encode(['success' => false, 'message' => 'Usuario no autenticado']);
    exit;
}

// Obtener JSON desde el frontend
$input = json_decode(file_get_contents('php://input'), true);

if (!$input || !isset($input['answers']) || !isset($input['totalScore'])) {
    echo json_encode(['success' => false, 'message' => 'Datos incompletos']);
    exit;
}

$userId      = $_SESSION['user_id'];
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
// 3. LLAMAR A FLASK PARA OBTENER EL ANÁLISIS DE IA
// ----------------------------------------------------------------------

    $ch = curl_init("http://localhost:5000/api/ai");

    curl_setopt($ch, CURLOPT_POST, true);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_TIMEOUT, 120); // Timeout de 2 minutos
    curl_setopt($ch, CURLOPT_CONNECTTIMEOUT, 10); // Timeout de conexión
    curl_setopt($ch, CURLOPT_HTTPHEADER, ["Content-Type: application/json"]);
    curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode(["prompt" => $prompt]));

    $response = curl_exec($ch);
    $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $curlError = curl_error($ch);
    curl_close($ch);

    // Verificar errores de cURL
    if ($response === false || !empty($curlError)) {
        $analysis = "No se pudo conectar con el servicio de IA. Por favor, intenta de nuevo más tarde.";
    } else {
        $ia = json_decode($response, true);

        // Verificar si hay error en la respuesta
        if (isset($ia["error"])) {
            $errorMsg = $ia["error"];
            if (isset($ia["message"])) {
                $errorMsg .= " " . $ia["message"];
            }
            $analysis = "Error al generar análisis: " . $errorMsg;
        }
        // Manejar distintos formatos posibles de respuesta exitosa
        elseif (isset($ia["text"])) {
            $analysis = $ia["text"];  // Formato del Flask con Zephyr / Flan
        } elseif (isset($ia[0]["generated_text"])) {
            $analysis = $ia[0]["generated_text"]; // Formato HF puro
        } elseif ($httpCode != 200) {
            $analysis = "Error del servidor de IA (código $httpCode). Por favor, intenta de nuevo más tarde.";
        } else {
            $analysis = "No se pudo generar análisis con IA. Por favor, intenta de nuevo más tarde.";
        }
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
