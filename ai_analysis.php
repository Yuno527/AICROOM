<?php
/**
 * API de Análisis de IA en PHP (Endpoint HTTP)
 * Reemplaza la funcionalidad de Flask para funcionar directamente en Hostinger
 * 
 * Este archivo actúa como endpoint HTTP que puede ser llamado desde save_test_results.php
 */

// Incluir las funciones
require_once __DIR__ . '/ai_analysis_functions.php';

header('Content-Type: application/json');

// Obtener el prompt desde POST
$input = json_decode(file_get_contents('php://input'), true);

if (!$input || !isset($input['prompt'])) {
    echo json_encode(['error' => 'No prompt recibido']);
    exit;
}

$prompt = $input['prompt'];

// Configuración de APIs (opcional - pueden estar vacías)
// Puedes configurar estas variables de entorno en Hostinger o usar valores por defecto
$GROQ_API_KEY = getenv('GROQ_API_KEY') ?: '';
$TOGETHER_API_KEY = getenv('TOGETHER_API_KEY') ?: '';
$OPENROUTER_API_KEY = getenv('OPENROUTER_API_KEY') ?: '';

// Intentar con cada API disponible en orden de preferencia
$apis = [
    ['OpenRouter', 'tryOpenRouterFree', $OPENROUTER_API_KEY],
    ['Groq', 'tryGroqAPI', $GROQ_API_KEY],
    ['Together AI', 'tryTogetherAI', $TOGETHER_API_KEY]
];

foreach ($apis as $api) {
    list($apiName, $apiFunc, $apiKey) = $api;
    try {
        $result = $apiFunc($prompt, $apiKey);
        if ($result && strlen(trim($result)) > 10) {
            // Limpiar el resultado
            $result = preg_replace('/\n\s*\n\s*\n+/', "\n\n", $result);
            $result = preg_replace('/ +/', ' ', $result);
            $result = trim($result);
            
            echo json_encode(['text' => $result]);
            exit;
        }
    } catch (Exception $e) {
        // Continuar con la siguiente API
        continue;
    }
}

// Si todas las APIs fallan, usar respuesta de fallback
$fallbackResponse = generateFallbackResponse($prompt);
echo json_encode(['text' => $fallbackResponse]);
?>
